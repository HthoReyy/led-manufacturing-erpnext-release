"""Signed review, idempotent Draft insertion and manager approval."""
from base64 import urlsafe_b64decode, urlsafe_b64encode
from datetime import date, timedelta
import hashlib
import hmac
import json
import secrets
import time

import frappe
from cryptography.fernet import Fernet, InvalidToken, MultiFernet

from led_planning.adapters import historical_demand
from led_planning.engine.forecast_evaluation import METHODS, behavior
from led_planning.engine.historical_dataset import END, VERSION as DATASET_ID, canonical, digest
from led_planning.engine.operational_forecast import generate_projection
from led_planning.services.feature01_access import EVALUATION, VERSION, deny, intent, require_read, role
from led_planning.services.forecast_evaluation import ALGORITHM, selection, settings_for

CORE = ("company", "forecast_origin", "planning_horizon", "method", "variant", "data_source",
        "model_config_reference", "forecast_json", "reconciliation_json", "calibration_json",
        "verification_status", "requested_from", "requested_to", "dataset", "related_evaluation",
        "preview_id")
AUDIT = ("approved_by", "approved_at", "fallback_ack_by", "fallback_ack_at")


def field_value(doc, name):
    value = doc.get(name)
    if name == "planning_horizon":
        return int(value or 0)
    return str(value) if value not in (None, "") else None


def core_digest(doc):
    return digest({field: field_value(doc, field) for field in CORE})


def mac(domain, value, key):
    return hmac.new(key.encode(), domain.encode() + b"\0" + canonical(value), hashlib.sha256).hexdigest()


def keys(domain):
    current = frappe.conf.get("encryption_key")
    if not current:
        frappe.throw("FEATURE01_SITE_KEY_REQUIRED")
    return [current, *frappe.conf.get("feature01_previous_seal_keys", [])] if domain != "preview" else [current]


def verify(domain, value, signature):
    return isinstance(signature, str) and any(hmac.compare_digest(mac(domain, value, key), signature)
                                               for key in keys(domain))


def legacy_claim(doc):
    return [frappe.local.site, "feature01-cutover-v1", doc.name, core_digest(doc)]


def valid_legacy(doc):
    return bool(doc.legacy_seal and not doc.provenance_json and not doc.preview_id
                and verify("legacy", legacy_claim(doc), doc.legacy_seal))


def seal_claim(doc, provenance):
    return [frappe.local.site, doc.name, core_digest(doc), provenance]


def seal_draft(doc):
    provenance = json.loads(doc.provenance_json)
    provenance["seal"] = mac("version", seal_claim(doc, provenance), keys("version")[0])
    doc.provenance_json = canonical(provenance).decode()


def verified_provenance(doc):
    try:
        data = json.loads(doc.provenance_json)
        signature = data.pop("seal")
        if (data["schema"] == 1 and not doc.legacy_seal and doc.preview_id
                and verify("version", seal_claim(doc, data), signature)
                and data["output_digest"] == digest(json.loads(doc.forecast_json))):
            return data
    except (ValueError, KeyError, TypeError):
        pass
    frappe.throw("INVALID_PROVENANCE")


def check_existing_source(doc, lock=False):
    require_read(VERSION, doc.name)
    if valid_legacy(doc):
        return
    data = verified_provenance(doc)
    current = historical_demand.read(doc.company, data["items"], doc.forecast_origin,
                                     doc.dataset, "generation", lock=lock)
    if current["prefix_sha256"] != data["prefix"] or current["coverage_end"] != str(doc.forecast_origin):
        frappe.throw("DRIFT_DETECTED")
    return data


EVALUATION_HORIZONS = frozenset((28, 31, 90))


def evaluation_cipher():
    return MultiFernet([Fernet(key.encode()) for key in keys("version")])


def seal_evaluation(name):
    # Use a fixed-size encrypted slot even for no selection. Native JSON contains
    # neither a readable reference nor a marker that a reference was selected.
    encoded = (name or "").encode()
    if len(encoded) > 560 or b"\0" in encoded:
        frappe.throw("INVALID_EVALUATION_REFERENCE")
    return evaluation_cipher().encrypt(encoded.ljust(560, b"\0")).decode()


def private_evaluation(provenance):
    encrypted = provenance.get("evaluation_reference")
    if not encrypted:
        return None
    try:
        return evaluation_cipher().decrypt(encrypted.encode()).rstrip(b"\0").decode() or None
    except (InvalidToken, ValueError):
        return None


def visible_evaluation(doc):
    require_read(VERSION, doc.name)
    if not doc.provenance_json:
        return None
    name = private_evaluation(verified_provenance(doc))
    try:
        if name and frappe.has_permission(EVALUATION, "read", doc=name, ignore_share_permissions=True):
            return name
    except frappe.DoesNotExistError:
        pass
    return None


def compatible(name, scope, history):
    if scope["horizon"] not in EVALUATION_HORIZONS:
        frappe.throw("INCOMPATIBLE_EVALUATION")
    require_read(EVALUATION, name)
    doc = frappe.get_doc(EVALUATION, name)
    data = json.loads(doc.result_json)["summary"]["provenance"]
    observed = data["observed_through"]
    if (any(data[k] != scope[k] for k in ("company", "items", "dataset", "settings", "algorithm"))
            or data["horizon"] != scope["horizon"]
            or scope["method"] not in data["methods"] or not observed
            or observed > scope["origin"] or history["prefixes"].get(observed) != data["history_prefix"]):
        frappe.throw("INCOMPATIBLE_EVALUATION")
    return name


def projection_for(company, items, requested_from, requested_to, method, settings, evaluation, lock=False):
    if method not in METHODS:
        frappe.throw("INVALID_METHOD")
    history = historical_demand.read(company, items, END, DATASET_ID, "generation", lock=lock)
    if not history["coverage_end"] or len(history["rows"]) < 7 * len(items):
        frappe.throw("INCOMPLETE_HISTORY")
    origin = date.fromisoformat(history["coverage_end"])
    first, last = date.fromisoformat(requested_from), date.fromisoformat(requested_to)
    if not origin < first <= last <= origin + timedelta(days=366):
        frappe.throw("INVALID_SCOPE")
    projection = generate_projection(history["rows"], origin, last, method, **settings)
    for row in projection["rows"]:
        row["phase"], row["fallback_reason"] = behavior(row, method, projection["metadata"])
    rows = projection["rows"]
    scope = {"schema": 1, "algorithm": ALGORITHM, "company": company, "items": items, "origin": str(origin),
             "from": str(first), "to": str(last), "settings": settings, "method": method,
             "dataset": DATASET_ID, "horizon": (last - origin).days, "prefix": history["prefix_sha256"],
             "manifest_sha256": history["manifest_sha256"], "output_digest": digest(rows),
             "evaluation": evaluation}
    if evaluation:
        compatible(evaluation, scope, history)
    return scope, history, projection


def choices(scope, history):
    if scope["horizon"] not in EVALUATION_HORIZONS:
        return []
    names = frappe.get_list(EVALUATION, filters={"company": scope["company"], "dataset": scope["dataset"]},
                            order_by="creation desc", pluck="name", limit_page_length=0)
    matches = []
    for name in names:
        try:
            matches.append(compatible(name, scope, history))
        except (frappe.ValidationError, frappe.PermissionError):
            continue
        if len(matches) == 20:
            break
    return matches


def preview(company, items, from_date, to_date, method, settings=None, optional_evaluation=None):
    role("LED Demand Planner", "Manufacturing Manager", "System Manager")
    if not frappe.has_permission(VERSION, "create"):
        deny()
    scope, history, projection = projection_for(company, selection(items, 3), from_date, to_date, method,
                                                settings_for(settings), optional_evaluation)
    claims = {"site": frappe.local.site, "actor": frappe.session.user, "intent": secrets.token_hex(16),
              "expires": int(time.time()) + 900, "review": scope}
    token = urlsafe_b64encode(canonical(claims)).decode() + "." + mac("preview", claims, keys("preview")[0])
    return {"preview_token": token, "provenance": scope, "rows": projection["rows"],
            "stock_uom_by_item": history["stock_uom_by_item"],
            "compatible_evaluations": choices(scope, history)}


def token_claims(token):
    try:
        if len(token) > 8192:
            raise ValueError
        payload, signature = token.split(".", 1)
        data = json.loads(urlsafe_b64decode(payload))
        if (not verify("preview", data, signature) or data["site"] != frappe.local.site
                or data["actor"] != frappe.session.user):
            raise ValueError
        return data
    except (ValueError, TypeError, KeyError):
        frappe.throw("INVALID_PREVIEW")


def save(preview_token):
    role("LED Demand Planner", "Manufacturing Manager", "System Manager")
    claims = token_claims(preview_token)
    review = claims["review"]
    # Both Save and approval lock the dataset before any Version row.
    frappe.get_doc("LED Historical Demand Dataset", review["dataset"], for_update=True)
    existing = frappe.db.get_value(VERSION, {"preview_id": claims["intent"]}, for_update=True)
    if existing:
        doc = frappe.get_doc(VERSION, existing, for_update=True)
        try:
            data = check_existing_source(doc)
        except frappe.PermissionError:
            # A concurrent request can lock the winner's newly committed row
            # while its earlier REPEATABLE READ snapshot still cannot see it.
            # Preserve denial for a visible but unauthorized Version. A new
            # request gets a fresh snapshot and must recheck all source rights.
            visible_in_snapshot = frappe.db.sql(
                "SELECT name FROM `tabLED Forecast Version` WHERE name=%s", existing
            )
            if not visible_in_snapshot:
                frappe.throw("RETRYABLE_CONFLICT")
            raise
        if (any(data.get(key) != value for key, value in review.items() if key != "evaluation")
                or private_evaluation(data) != review["evaluation"]):
            frappe.throw("INVALID_PREVIEW")
        return {"version": doc.name, "status": doc.status, "reused": True}
    if claims["expires"] <= time.time():
        frappe.throw("STALE_PREVIEW")
    if not frappe.has_permission(VERSION, "create"):
        deny()
    scope, history, projection = projection_for(review["company"], review["items"], review["from"], review["to"],
                                                review["method"], review["settings"], review["evaluation"], lock=True)
    if scope != review:
        frappe.throw("STALE_PREVIEW")
    fallback = any(row["phase"] == "fallback" for row in projection["rows"])
    provenance = {**scope, "scope": history["scope"], "fallback": fallback,
                  "authorized_cutoff_at_save": history["authorized_cutoff"],
                  "stock_uom_by_item": history["stock_uom_by_item"]}
    provenance["evaluation_reference"] = seal_evaluation(provenance.pop("evaluation"))
    fields = {"title": f"{scope['method']} forecast from {scope['origin']}", "company": scope["company"],
              "forecast_origin": scope["origin"], "planning_horizon": scope["horizon"], "method": scope["method"],
              "variant": "Reconciled" if any(r["phase"] == "native_reconciliation" for r in projection["rows"]) else "Raw",
              "data_source": "Synthetic ordered demand from certified ERPNext Sales Orders",
              "model_config_reference": digest(scope["settings"]), "verification_status": "Not verified",
              "forecast_json": canonical(projection["rows"]).decode(),
              "reconciliation_json": canonical(projection["metadata"]).decode(),
              "calibration_json": canonical(projection["metadata"]["calibration"]).decode(),
              "status": "Draft", "requested_from": scope["from"], "requested_to": scope["to"],
              "dataset": scope["dataset"], "preview_id": claims["intent"],
              "provenance_json": canonical(provenance).decode()}
    doc = frappe.get_doc({"doctype": VERSION, **fields})
    with intent("save_forecast", doc, fields):
        doc.insert()
    return {"version": doc.name, "status": "Draft", "reused": False}


def approve(version_name, expected_modified, fallback_acknowledged=False):
    role("Manufacturing Manager", "System Manager")
    require_read(VERSION, version_name)
    dataset = frappe.db.get_value(VERSION, version_name, "dataset")
    if not dataset:
        frappe.throw("INVALID_PROVENANCE")
    frappe.get_doc("LED Historical Demand Dataset", dataset, for_update=True)
    doc = frappe.get_doc(VERSION, version_name, for_update=True)
    doc.check_permission("write")
    data = check_existing_source(doc, lock=True)
    if doc.status == "Approved":
        return {"version": doc.name, "status": doc.status, "approved_by": doc.approved_by}
    if doc.status != "Draft" or str(doc.modified) != str(expected_modified):
        frappe.throw("STALE_VERSION")
    if data["fallback"] and frappe.parse_json(fallback_acknowledged) is not True:
        frappe.throw("FALLBACK_ACK_REQUIRED")
    now = frappe.utils.now_datetime()
    changes = {"status": "Approved", "approved_by": frappe.session.user, "approved_at": now,
               "fallback_ack_by": frappe.session.user if data["fallback"] else None,
               "fallback_ack_at": now if data["fallback"] else None}
    doc.update(changes)
    with intent("approve_forecast", doc, changes):
        doc.save()
    return {"version": doc.name, "status": doc.status, "approved_by": doc.approved_by}
