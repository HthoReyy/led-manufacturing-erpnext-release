"""Offline manifest preparation. Nothing is written unless an output is requested."""
import argparse
import json
import os
from datetime import date, timedelta
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from pathlib import Path

from led_planning.engine.historical_dataset import (
    START, END, SEED, VERSION, canonical, date_leaf, days, digest, merkle_levels, proof_for,
)
from led_planning.engine.synthetic_demand import DEFAULTS, generate


def prepare(config):
    scope = config["scope"]
    if set(scope) != set(DEFAULTS):
        raise ValueError("Expected the three approved LED Items")
    identity = {
        "dataset_version": VERSION, "company": config["company"],
        "synthetic_customer": config["synthetic_customer"], "start_date": str(START),
        "end_date": str(END), "seed": SEED, "generator_version": config["generator_version"],
        "scope": scope, "config_sha256": digest(config),
    }
    generated = generate(str(START), 42, SEED, config.get("patterns"))
    vectors = {str(day): {} for day in days(START, END)}
    for row in generated["rows"]:
        vectors[row["demand_date"]][row["item_code"]] = row["quantity"]
    payloads = []
    for day, vector in vectors.items():
        lines = [
            {"item_code": item, "qty": value, "uom": scope[item]["uom"],
             "warehouse": scope[item]["warehouse"], "rate": scope[item]["rate"],
             "delivery_date": day}
            for item, value in sorted(vector.items()) if value != "0"
        ]
        payloads.append({"date": day, "totals": vector, "order": {
            "order_type": "Sales", "currency": config["currency"],
            "selling_price_list": config["selling_price_list"], "items": lines,
        } if lines else None})
    levels = merkle_levels([date_leaf(identity, payload) for payload in payloads])
    manifest = {"identity": identity, "days": payloads, "manifest_merkle_root": levels[-1][0].hex()}
    return manifest, levels


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def request(base_url, operation, values, auth):
    route = f"{base_url.rstrip('/')}/api/method/led_planning.adapters.historical_import.{operation}"
    message = Request(route, data=canonical(values),
                      headers={"Content-Type": "application/json", "Authorization": auth})
    try:
        with build_opener(NoRedirect()).open(message, timeout=120) as reply:
            return json.load(reply)["message"]
    except HTTPError as exc:
        raise SystemExit(f"{operation} stopped with HTTP {exc.code}. Check authorized site evidence.") from None


def import_prefix(args):
    endpoint = urlsplit(args.site_url)
    if (not endpoint.hostname or endpoint.username or endpoint.password or endpoint.query or endpoint.fragment
            or endpoint.path not in ("", "/")
            or (endpoint.scheme != "https" and not (
                endpoint.scheme == "http" and endpoint.hostname in ("localhost", "127.0.0.1", "::1")
            ))):
        raise SystemExit("Provide an HTTPS site URL or a loopback-only HTTP URL.")
    token = os.environ.get("LED_FEATURE01_IMPORT_TOKEN")
    if not token or ":" not in token:
        raise SystemExit("Set LED_FEATURE01_IMPORT_TOKEN for the named maintainer.")
    cutoff = date.fromisoformat(args.cutoff)
    if not START <= cutoff <= END:
        raise SystemExit("Invalid cutoff")
    auth = "token " + token
    scope = {"dataset_version": VERSION, "authorization_reference": args.authorization_reference}
    state = request(args.site_url, "preflight", {**scope, "requested_cutoff": str(cutoff), "dry_run": True}, auth)
    if args.dry_run:
        print(json.dumps(state))
        return
    if not args.execute:
        raise SystemExit("Specify --execute or use --dry-run.")
    manifest = json.loads(args.manifest.read_text())
    levels = merkle_levels([date_leaf(manifest["identity"], p) for p in manifest["days"]])
    checksum = digest(manifest)
    if checksum != args.manifest_sha256 or levels[-1][0].hex() != manifest["manifest_merkle_root"]:
        raise SystemExit("Manifest identity differs from the approved input.")
    begin = date.fromisoformat(state["verified_through"]) + timedelta(days=1) if state["verified_through"] else START
    limit = min(cutoff, begin + timedelta(days=args.batch_size - 1))
    for day in days(begin, limit):
        index = (day - START).days
        result = request(args.site_url, "import_day", {**scope, "demand_date": str(day), "manifest_sha256": checksum,
                         "canonical_day_payload": manifest["days"][index],
                         "merkle_proof": proof_for(levels, index)}, auth)
        if result.get("state") != "certified":
            raise SystemExit("Import returned an unexpected certification result.")
        print(json.dumps({"date": str(day), "verified_through": result["verified_through"],
                          "import_generation": result["import_generation"]}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    prepare_cmd = actions.add_parser("prepare")
    prepare_cmd.add_argument("config", type=Path)
    prepare_cmd.add_argument("output", type=Path)
    day_cmd = actions.add_parser("day")
    day_cmd.add_argument("manifest", type=Path)
    day_cmd.add_argument("date")
    day_cmd.add_argument("--cutoff", required=True)
    day_cmd.add_argument("--authorization-reference", required=True)
    client = actions.add_parser("import-prefix")
    client.add_argument("manifest", type=Path)
    client.add_argument("--site-url", required=True)
    client.add_argument("--manifest-sha256", required=True)
    client.add_argument("--cutoff", required=True)
    client.add_argument("--authorization-reference", required=True)
    client.add_argument("--batch-size", type=int, choices=range(1, 101), default=20)
    execution = client.add_mutually_exclusive_group(required=True)
    execution.add_argument("--dry-run", action="store_true")
    execution.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    if args.action == "import-prefix":
        return import_prefix(args)
    if args.action == "prepare":
        manifest, _ = prepare(json.loads(args.config.read_text()))
        descriptor = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "wb") as out:
            out.write(canonical(manifest))
        print(json.dumps({"manifest_sha256": digest(manifest),
                          "manifest_merkle_root": manifest["manifest_merkle_root"]}))
        return
    day = date.fromisoformat(args.date)
    if not START <= day <= min(END, date.fromisoformat(args.cutoff)):
        parser.error("Date is outside the permitted range")
    manifest = json.loads(args.manifest.read_text())
    levels = merkle_levels([date_leaf(manifest["identity"], p) for p in manifest["days"]])
    index = (day - START).days
    print(json.dumps({"dataset_version": VERSION, "demand_date": str(day),
                      "manifest_sha256": digest(manifest),
                      "authorization_reference": args.authorization_reference,
                      "canonical_day_payload": manifest["days"][index],
                      "merkle_proof": proof_for(levels, index)}))


if __name__ == "__main__":
    main()
