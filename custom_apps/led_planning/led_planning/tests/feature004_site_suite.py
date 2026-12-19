"""Acceptance driver for the owner-authorized disposable Feature 004 site."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import date, timedelta
from decimal import Decimal
import hashlib
import json
import os
from pathlib import Path
import time
from threading import Barrier

import frappe
import led_planning
import pymysql
import redis

from led_planning.adapters import forecast_evaluation, forecast_generation, forecast_version
from led_planning.adapters import material_planning, mts
from led_planning.engine.explosion import PlanningError
from led_planning.led_planning.page.demand_forecast_explorer import demand_forecast_explorer
from led_planning.services import forecast_version as version_service

SITE = "led-f004-test.localhost"
DATABASE = "led_f004_test_20261217"
OWNER_REFERENCE = "829babbf-91c6-4270-8643-9aa4aaffa8db"
BENCH = Path("/workspace/development/lmd-bench")
APP = BENCH / "feature004-specification/custom_apps/led_planning"
RUNTIME = BENCH / "verification/f004-runtime-20261218"
SITES = RUNTIME / "sites"
COMPANY = "LED Manufacturing Demo"
ITEMS = ["LED-DOWNLIGHT-12W"]
METHODS = ["seasonal_naive", "weekday_mean"]
WAREHOUSES = ["Finished Goods - LMD", "Stores - LMD", "Work In Progress - LMD",
              "Semi Finished Goods - LMD"]

def file_digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def read_json(path):
    return json.loads(path.read_text())


def assert_isolation():
    """Check the exact authorization, source paths and target before Frappe init."""
    attestation = read_json(RUNTIME / "attestation.json")
    cfg = read_json(SITES / SITE / "site_config.json")
    require(attestation["site"] == SITE and attestation["database"] == DATABASE
            and attestation["owner_reference"] == OWNER_REFERENCE
            and attestation["site_absent_before"] and attestation["database_absent_before"]
            and attestation["backup_checksum_verified"], "Missing verified initial isolation evidence")
    require(cfg["db_name"] == cfg["db_user"] == DATABASE and cfg["led_release_enabled"] is False
            and cfg["feature004_owner_authorization"] == OWNER_REFERENCE
            and cfg["pause_scheduler"] == cfg["disable_scheduler"] == cfg["mute_emails"] == 1,
            "Site configuration does not match authorization")
    require(Path(led_planning.__file__).resolve().is_relative_to(APP)
            and (RUNTIME / "apps/led_planning").resolve() == APP,
            "Test source does not resolve to the approved worktree")
    require({p.parent.name: file_digest(p) for p in (BENCH / "sites").glob("*/site_config.json")}
            == attestation["protected_config_sha256"], "Original site configuration changed")
    require(file_digest(BENCH / "sites/common_site_config.json") == attestation["common_config_sha256"]
            and str((BENCH / "apps/led_planning").resolve()) == attestation["main_app_map"],
            "Original bench mapping or common configuration changed")
    for i, key in enumerate(("redis_cache", "redis_queue", "redis_socketio")):
        require(cfg[key] == f"redis://127.0.0.1:16404/{i}"
                and redis.Redis.from_url(cfg[key]).ping(), "Dedicated Redis namespace unavailable")
    require(not (BENCH / "sites" / SITE).exists(), "Test site must not be present on the original bench")
    return attestation, cfg


def protected_rows(attestation, cfg):
    """Hash restored immutable rows, excluding new isolated Forecast records."""
    def row_hash(cursor, table, where="", params=()):
        cursor.execute("SELECT * FROM `" + table + "`" + where, params)
        rows = sorted(json.dumps(list(row), default=str, separators=(",", ":")) for row in cursor.fetchall())
        return {"rows": len(rows), "sha256": hashlib.sha256("\n".join(rows).encode()).hexdigest()}

    result = {}
    with pymysql.connect(host=cfg["db_host"], port=int(cfg["db_port"]), user=cfg["db_user"],
                         password=cfg["db_password"], database=DATABASE) as db, db.cursor() as cursor:
        cursor.execute("SELECT DATABASE(), CURRENT_USER(), VERSION()")
        database, account, version = cursor.fetchone()
        require(database == DATABASE and account.split("@", 1)[0] == DATABASE, "Unexpected SQL target")
        for table in attestation["protected_tables_before_tests"]:
            historical = table in ("tabLED Forecast Version", "tabLED Forecast Evaluation")
            where = " WHERE creation < %s" if historical else ""
            result[table] = row_hash(cursor, table, where, ("2026-12-18",) if historical else ())
    return result, version


class Driver:
    def __init__(self, users, report):
        self.users = users
        self.output = report
        self.results = {"site": SITE, "database": DATABASE, "owner_reference": OWNER_REFERENCE,
                        "roles": {key: user["role"] for key, user in users.items()}, "checks": {}}

    def write(self):
        counts = {kind: sum(row["status"] == kind for row in self.results["checks"].values())
                  for kind in ("passed", "failed", "skipped")}
        self.results["counts"] = counts
        self.output.write_text(json.dumps(self.results, indent=2, default=str) + "\n")

    @contextmanager
    def actor(self, user):
        frappe.set_user(self.users[user]["email"])
        try:
            yield
        finally:
            frappe.set_user("Administrator")

    def check(self, name, fn):
        start = time.monotonic()
        try:
            detail = fn()
        except BaseException as exc:
            frappe.db.rollback()
            self.results["checks"][name] = {"status": "failed", "error": type(exc).__name__, "reason": str(exc)}
            self.write()
            raise
        self.results["checks"][name] = {"status": "passed", "seconds": round(time.monotonic()-start, 3),
                                        "evidence": detail}
        self.write()
        return detail

    @staticmethod
    def deny(fn, expected):
        try:
            fn()
        except (frappe.ValidationError, frappe.PermissionError, PlanningError) as exc:
            require(expected in str(exc), f"Expected {expected!r}; received {type(exc).__name__}: {exc}")
            return type(exc).__name__
        raise AssertionError("Unexpected success for " + expected)

    def setup_evaluation(self):
        with self.actor("demand"):
            availability = forecast_generation.history_summary(COMPANY, ITEMS)
            self.business_date = date.fromisoformat(availability["business_date"])
            self.origin = date.fromisoformat(availability["coverage_end"])
            self.first = self.business_date + timedelta(days=1)
            self.last = self.first + timedelta(days=32)
            self.gap = (self.first-self.origin).days-1
            result = forecast_evaluation.run(COMPANY, ITEMS, evaluation_start="2026-07-01",
                    evaluation_end="2026-10-31", methods=METHODS, period_mode="profile",
                    target_days=33, gap_days=self.gap)
            recommendation = result["recommendation"]["items"][ITEMS[0]]
            require(recommendation["status"] == "recommended" and recommendation["common_periods"] >= 2,
                    "No compatible recommendation on the verified test evidence")
            self.evaluation, self.method = result["name"], recommendation["winner"]
            frappe.db.commit()
            return {"name": self.evaluation, "item": ITEMS[0], "method": self.method,
                    "scope": [self.gap+1, 33], "periods": recommendation["common_periods"],
                    "pairs": recommendation["pairs"], "measure": recommendation["metric"],
                    "scores": recommendation["scores"], "origin": self.origin, "business_date": self.business_date}

    def preview(self, first=None, last=None, evidence=None, mode="manual", method=None):
        return forecast_generation.preview(COMPANY, ITEMS, str(first or self.first), str(last or self.last),
             method=method or self.method, optional_evaluation=evidence, selection_mode=mode)

    def concurrent_save(self, token):
        users = self.users
        rendezvous = Barrier(2)

        def worker():
            frappe.init(SITE, sites_path=str(SITES))
            frappe.connect()
            try:
                require(frappe.db.sql("SELECT DATABASE()")[0][0] == DATABASE,
                        "Concurrent Frappe connection target mismatch")
                frappe.set_user(users["demand"]["email"])
                rendezvous.wait(timeout=30)
                try:
                    output = forecast_generation.save(token)
                    frappe.db.commit()
                    return output
                except frappe.ValidationError as exc:
                    if "RETRYABLE_CONFLICT" not in str(exc):
                        raise
                    frappe.db.rollback()
                    return {"retryable_conflict": True}
            finally:
                frappe.db.rollback()
                frappe.destroy()

        with ThreadPoolExecutor(max_workers=2) as workers:
            calls = [workers.submit(worker) for _ in range(2)]
            replies = [call.result(timeout=180) for call in calls]
        require(sum("version" in row and not row["reused"] for row in replies) == 1,
                "Concurrent first Save did not produce exactly one winning creation")
        winner = next(row["version"] for row in replies if "version" in row and not row["reused"])
        require(all(row.get("version", winner) == winner for row in replies), "Concurrent Save created duplicate Versions")
        return winner, replies

    def create_draft(self):
        with self.actor("demand"):
            preview = self.preview(evidence=self.evaluation, mode="recommended")
            require(preview["decision"]["mode"] == "recommended" and preview["decision"]["evaluation"] == self.evaluation,
                    "Explicit recommendation did not carry authorized evidence")
            rows = preview["rows"]
            expected_days = (self.last-self.origin).days
            require(len(rows) == expected_days and preview["requested_days"] == 33,
                    "Requested period and full stored horizon differ from expected")
            require([str(self.origin+timedelta(days=n)) for n in range(1, expected_days+1)]
                    == [row["forecast_date"] for row in rows], "Bridge or target rows are not complete")
            requested = sum(Decimal(row["forecast_qty"]) for row in rows if row["forecast_date"] >= str(self.first))
            require(abs(requested-Decimal(preview["summaries"][ITEMS[0]]["total"])) < Decimal("1e-20"),
                    "Requested total included bridge days")
            self.preview_token = preview["preview_token"]
            intent = version_service.token_claims(self.preview_token)["intent"]
            frappe.db.commit()
            self.version, responses = self.concurrent_save(self.preview_token)
            require(frappe.db.count("LED Forecast Version", {"preview_id": intent}) == 1,
                    "Concurrent Save produced more than one record for the same preview")
            doc = frappe.get_doc("LED Forecast Version", self.version)
            require(doc.status == "Draft" and json.loads(doc.forecast_json) == rows, "Draft content drifted from preview")
            self.rows = rows
            return {"version": self.version, "requested_from": self.first, "requested_to": self.last,
                    "requested_days": 33, "full_coverage_days": len(rows), "requested_total": requested,
                    "preview_matches_draft": True, "status": doc.status, "concurrent_responses": responses}

    def retry_and_controls(self):
        with self.actor("demand"):
            doc = frappe.get_doc("LED Forecast Version", self.version)
            result = forecast_generation.save(self.preview_token)
            require(result["reused"] and result["version"] == self.version, "Repeat Save created another Version")
            prefix, signature = self.preview_token.split(".")
            replacement = "0" if signature[0] != "0" else "1"
            invalid = self.deny(lambda: forecast_generation.save(prefix+"."+replacement+signature[1:]), "INVALID_PREVIEW")
            approval = self.deny(lambda: version_service.approve(doc.name, str(doc.modified)), "permission denied")
            frappe.db.rollback()
            return {"reused": result["reused"], "tampered_signature_rejected": invalid,
                    "requester_approval_denied": approval}

    def approve(self, name):
        with self.actor("manager"):
            doc = frappe.get_doc("LED Forecast Version", name)
            result = version_service.approve(name, str(doc.modified))
            frappe.db.commit()
            require(result["status"] == "Approved", "Manager approval did not complete")
            return result

    def manual_equivalence(self):
        with self.actor("demand"):
            preview = self.preview()
            require(preview["rows"] == self.rows and preview["decision"]["mode"] == "manual"
                    and preview["decision"]["evaluation"] is None, "Manual and recommended quantities disagree")
            result = forecast_generation.save(preview["preview_token"])
            self.manual_version = result["version"]
            frappe.db.commit()
            require(forecast_version.decision(self.manual_version)["status"] == "unavailable",
                    "Manual/no-evidence version revealed decision lineage")
        self.approve(self.manual_version)
        return {"version": self.manual_version, "identical_daily_rows": True, "status": "Approved"}

    def compatibility(self):
        with self.actor("demand"):
            mismatch = self.deny(lambda: self.preview(last=self.last+timedelta(days=1),
                                                      evidence=self.evaluation, mode="recommended"),
                                 "INCOMPATIBLE_EVALUATION")
            frappe.db.rollback()
            subset = self.deny(lambda: forecast_generation.preview(COMPANY, ITEMS+["LED-DOWNLIGHT-9W"],
                     str(self.first), str(self.last), method=self.method, optional_evaluation=self.evaluation),
                     "INCOMPATIBLE_EVALUATION")
            frappe.db.rollback()
            return {"lead_profile_mismatch": mismatch, "complete_item_scope_mismatch": subset}

    def confidentiality(self):
        with self.actor("demand"):
            projected = forecast_version.get(self.version)
            view = forecast_version.decision(self.version)
            require(view["evaluation"] == self.evaluation and view["mode"] == "recommended",
                    "Authorized decision projection did not resolve")
            encoded = json.dumps(projected, default=str)
            require(self.evaluation not in encoded.replace(json.dumps(self.evaluation), '"AUTHORIZED_LINK"', 1)
                    and "evaluation_reference" not in json.loads(projected["provenance_json"]),
                    "Protected evidence leaked outside the authorized link")
        with self.actor("auditor"):
            require(frappe.has_permission("LED Forecast Version", "read", doc=self.version)
                    and not frappe.has_permission("LED Forecast Evaluation", "read", doc=self.evaluation),
                    "Auditor fixture does not exercise separate Version/Evaluation permissions")
            hidden = forecast_version.decision(self.version)
            require(hidden == forecast_version.decision(self.manual_version)
                    and hidden == {"status": "unavailable", "method": self.method},
                    "Private or absent Evaluation was distinguishable to the Auditor")
            raw = forecast_version.get(self.version)
            require("related_evaluation" not in raw and self.evaluation not in json.dumps(raw, default=str)
                    and forecast_version.evaluation_reference(self.version) is None,
                    "Auditor API disclosed protected evaluation")
            denied = self.deny(lambda: forecast_generation.save(self.preview_token), "permission denied")
        original = frappe.get_doc("LED Forecast Version", self.version)
        manual = frappe.get_doc("LED Forecast Version", self.manual_version)
        recommended_slot = json.loads(original.provenance_json)["evaluation_reference"]
        manual_slot = json.loads(manual.provenance_json)["evaluation_reference"]
        require(len(recommended_slot) == len(manual_slot) and self.evaluation not in recommended_slot,
                "Native serialized records exposed selection presence or name")
        capacity = frappe.db.sql("""SELECT DATA_TYPE, CHARACTER_MAXIMUM_LENGTH FROM information_schema.COLUMNS
            WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='tabLED Forecast Version' AND COLUMN_NAME='provenance_json'""")[0]
        require(capacity[0] == "longtext" and capacity[1] >= len(original.provenance_json),
                "Physical provenance column cannot hold encrypted envelope")
        return {"ciphertext_chars": len(recommended_slot), "column": capacity[0], "capacity": capacity[1],
                "recommended_and_manual_equal_padded_length": True, "auditor_hidden_reference": True,
                "unauthorized_auditor_retry_rejected": denied,
                "provenance_json_utf8_bytes": len(original.provenance_json.encode())}

    def downstream(self):
        dates = {"from_date": str(self.first), "to_date": str(self.last), "items": ITEMS}
        today = str(self.business_date)

        def calculate(version):
            explorer = demand_forecast_explorer.report(COMPANY, version, granularity="Daily", **dates)
            material_input = {"forecast_version": version, "warehouses": WAREHOUSES,
                "material_planning": {**dates, "purchase_warehouse": "Stores - LMD", "due_soon_days": 7}}
            mm = material_planning.preview(COMPANY, today, material_input)
            mts_input = {"warehouses": WAREHOUSES, "mts": {"forecast_version": version, "items": ITEMS,
                     "fg_warehouse": "Finished Goods - LMD", "stale_policy": "drop_past_targets"}}
            inventory = mts.preview(COMPANY, today, 33, mts_input)
            return explorer, mm, inventory, material_input, mts_input

        with self.actor("production"):
            recommended, manual = calculate(self.version), calculate(self.manual_version)
            report, mm, inventory, material_input, mts_input = recommended
            require(report["rows"] == manual[0]["rows"], "Explorer quantities differ for equivalent rows")
            # Compare quantities, dates, allocations and BOM pegging. Forecast
            # identity deliberately changes hashed demand IDs and source labels.
            def normalize(value, source, *, material_rows=False):
                result = json.loads(json.dumps(value, default=str).replace(source, "EQUIVALENT_FORECAST"))
                if material_rows:
                    for row in result:
                        for requirement in row["requirements"]:
                            if row["demand_source"] == "Forecast:EQUIVALENT_FORECAST":
                                requirement.pop("demand_id")
                return result

            require(normalize(mm["rows"], self.version, material_rows=True)
                    == normalize(manual[1]["rows"], self.manual_version, material_rows=True)
                    and mm["summary"] == manual[1]["summary"],
                    "MM quantities, dates or requirements differ for equivalent rows")

            require(normalize(inventory["mts"], self.version) == normalize(manual[2]["mts"], self.manual_version)
                    and inventory["recommendation_count"] == manual[2]["recommendation_count"],
                    "MTS quantities differ for equivalent rows")
            saved_mm = material_planning.save(COMPANY, today, material_input, mm["snapshot_digest"])
            require(any(row["status"] != "Needs Review" and
                        Decimal(row["total_replenishment_obligation"]) > 0 for row in inventory["mts"]["items"]),
                    "MTS fixture must exercise requirements calculation, not existing allocation reconciliation")
            saved_mts = mts.create_mrp(COMPANY, today, 33, mts_input, inventory["snapshot_digest"])
            for saved in (saved_mm, saved_mts):
                doc = frappe.get_doc("LED MRP Run", saved["run"])
                require(doc.status == "Calculated", "MRP run did not stay in planning calculation")
            frappe.db.commit()
            return {"explorer_daily_rows": len(report["rows"]), "MM_rows": len(mm["rows"]),
                    "MM_calculation_start": mm["filters"]["forecast_start"], "MTS_items": len(inventory["mts"]["items"]),
                    "MM_run": saved_mm["run"], "MTS_run": saved_mts["run"],
                    "equivalent_rows_and_planning_quantities": True, "release_enabled": bool(frappe.conf.led_release_enabled)}


def resume_approved(driver, source):
    """Re-use previously checked disposable fixtures after a harness-only correction."""
    earlier = read_json(source)
    require((earlier["site"], earlier["database"], earlier["owner_reference"])
            == (SITE, DATABASE, OWNER_REFERENCE), "Resume report target mismatch")
    completed = ("exact_profile_recommendation", "explicit_recommended_preview_and_draft",
                 "exact_retry_tampering_and_self_approval", "independent_manager_approval",
                 "manual_without_evidence", "incompatible_item_set_and_profile")
    checks = earlier["checks"]
    require(all(checks[name]["status"] == "passed" for name in completed),
            "Resume requires confirmed approved and equivalent fixtures")
    summary = checks[completed[0]]["evidence"]
    draft = checks[completed[1]]["evidence"]
    driver.evaluation, driver.method = summary["name"], summary["method"]
    driver.business_date, driver.origin = (date.fromisoformat(summary[field])
                                            for field in ("business_date", "origin"))
    driver.first, driver.last = (date.fromisoformat(draft[field])
                                  for field in ("requested_from", "requested_to"))
    driver.gap = (driver.first - driver.origin).days - 1
    driver.version = draft["version"]
    driver.manual_version = checks[completed[4]]["evidence"]["version"]
    require(driver.business_date.isoformat() == frappe.utils.nowdate(),
            "Resume fixtures were calculated on another business date")
    with driver.actor("demand"):
        recommended = frappe.get_doc("LED Forecast Version", driver.version)
        manual = frappe.get_doc("LED Forecast Version", driver.manual_version)
        require(recommended.status == manual.status == "Approved"
                and json.loads(recommended.forecast_json) == json.loads(manual.forecast_json),
                "Resume Versions lost approval or equivalent daily forecasts")
        # A valid planner-signed intent verifies the auditor cannot save on this route.
        driver.preview_token = driver.preview(evidence=driver.evaluation, mode="recommended")["preview_token"]
        frappe.db.rollback()
    driver.results["checks"].update({name: checks[name] for name in completed})
    driver.results["resumed_from"] = source.name
    driver.write()


def run(report, resume_report=None):
    attestation, cfg = assert_isolation()
    protected, db_version = protected_rows(attestation, cfg)
    require(protected == attestation["protected_tables_before_tests"], "Restored historical/native baseline drift")
    os.chdir(SITES)
    frappe.init(SITE, sites_path=str(SITES))
    frappe.connect()
    try:
        require(frappe.db.sql("SELECT DATABASE()")[0][0] == DATABASE, "Frappe connection target mismatch")
        frappe.set_user("Administrator")
        users = read_json(RUNTIME / "personas.json")
        email = "led.f004.auditor@example.invalid"
        if not frappe.db.exists("User", email):
            require(frappe.db.exists("Role", "LED Auditor"), "Existing Auditor role is unavailable")
            frappe.get_doc({"doctype": "User", "email": email, "first_name": "Feature 004 Auditor",
                            "enabled": 1, "send_welcome_email": 0, "user_type": "System User",
                            "roles": [{"role": "LED Auditor"}]}).insert()
            frappe.db.commit()
        require("LED Auditor" in frappe.get_roles(email), "Auditor fixture role changed")
        users["auditor"] = {"email": email, "role": "LED Auditor"}
        manager_roles = set(frappe.get_roles(users["manager"]["email"]))
        require({"Manufacturing Manager", "LED Auditor"} <= manager_roles,
                "Use a separate manager with the existing source-read role on this disposable site")
        users["manager"]["role"] = "Manufacturing Manager + LED Auditor"
        driver = Driver(users, report)
        driver.results.update({"apps": frappe.get_installed_apps(), "database_version": db_version,
                               "source_file": str(Path(led_planning.__file__).resolve())})
        if resume_report:
            resume_approved(driver, resume_report)
        else:
            driver.check("exact_profile_recommendation", driver.setup_evaluation)
            driver.check("explicit_recommended_preview_and_draft", driver.create_draft)
            driver.check("exact_retry_tampering_and_self_approval", driver.retry_and_controls)
            driver.check("independent_manager_approval", lambda: driver.approve(driver.version))
            driver.check("manual_without_evidence", driver.manual_equivalence)
            driver.check("incompatible_item_set_and_profile", driver.compatibility)
        driver.check("confidential_decision_physical_storage", driver.confidentiality)
        driver.check("equivalent_explorer_mm_mts_and_saved_mrp", driver.downstream)
        def preserve():
            after, _ = protected_rows(attestation, cfg)
            require(after == protected, "Protected native/certified/old Forecast records changed")
            assert_isolation()
            return {"hashes_preserved": after}
        driver.check("protected_inputs_and_no_native_posting", preserve)
        return driver.results["counts"]
    finally:
        frappe.db.rollback()
        frappe.destroy()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", required=True, choices=[SITE])
    parser.add_argument("--require-operational-disabled", required=True, action="store_true")
    parser.add_argument("--report", required=True, type=Path)
    parser.add_argument("--resume-report", type=Path)
    args = parser.parse_args()
    resume = args.resume_report.resolve() if args.resume_report else None
    print(json.dumps(run(args.report.resolve(), resume), indent=2))


if __name__ == "__main__":
    main()
