"""Signed review, idempotent Draft insertion and manager approval."""
from base64 import urlsafe_b64decode, urlsafe_b64encode
from datetime import date, timedelta
from decimal import Decimal
import hashlib
import hmac
import json
import secrets
import time

import frappe
from cryptography.fernet import Fernet, InvalidToken, MultiFernet

from led_planning.adapters import historical_demand
from led_planning.engine.forecast_evaluation import behavior
from led_planning.engine.historical_dataset import END, VERSION as DATASET_ID, canonical, digest
from led_planning.engine.operational_forecast import (
    ALGORITHM, MAX_COVERAGE, METHODS, MIN_HISTORY, RECONCILED, ForecastFailure, generate_projection, month_bounds,
)
from led_planning.services.feature01_access import EVALUATION, VERSION, deny, intent, require_read, role
from led_planning.services.forecast_evaluation import FIXED_HORIZONS, selection, settings_for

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


METHOD_LABELS = {"weekday_mean": "Weekday Mean", "seasonal_naive": "Seasonal Naive",
                 "ols": "OLS", "wls": "WLS", "ppc_wls": "PPC-WLS"}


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


def compatible(name, scope, history, *, include_label=False):
    require_read(EVALUATION, name)
    doc = frappe.get_doc(EVALUATION, name)
    data = json.loads(doc.result_json)["summary"]["provenance"]
    observed = data["observed_through"]
    if scope["algorithm"] == ALGORITHM:
        first, last, origin = (date.fromisoformat(scope[key]) for key in ("from", "to", "origin"))
        match = data.get("lead_profiles") == [[(first - origin).days, (last - first).days + 1]]
    else:
        match = scope["horizon"] in FIXED_HORIZONS and data["horizon"] == scope["horizon"]
    if (not match or any(data[k] != scope[k] for k in ("company", "items", "dataset", "settings", "algorithm"))
            or scope["method"] not in data["methods"] or not observed
            or observed > scope["origin"] or history["prefixes"].get(observed) != data["history_prefix"]):
        frappe.throw("INCOMPATIBLE_EVALUATION")
    if include_label:
        return {"name": name, "start": data["start"], "end": data["end"],
                "horizon": data["horizon"], "method": scope["method"]}
    return name


def preview_dates(from_date, to_date, forecast_month):
    if forecast_month is not None:
        try:
            if from_date is not None or to_date is not None:
                raise ValueError
            first, last = month_bounds(forecast_month)
            return str(first), str(last)
        except ValueError:
            frappe.throw(frappe._("Select a forecast month and year."))
    try:
        return str(date.fromisoformat(from_date)), str(date.fromisoformat(to_date))
    except (TypeError, ValueError):
        frappe.throw("INVALID_SCOPE")


def projection_for(company, items, requested_from, requested_to, method, settings, evaluation,
                   lock=False, *, forecast_month=None):
    if method not in METHODS:
        frappe.throw("INVALID_METHOD")
    first, last = date.fromisoformat(requested_from), date.fromisoformat(requested_to)
    try:
        history = historical_demand.read(company, items, END, DATASET_ID, "generation", lock=lock)
    except frappe.ValidationError as exc:
        if str(exc) == "INCOMPLETE_HISTORY":
            frappe.throw(frappe._("Some daily demand records are missing from the verified history."))
        if str(exc) == "DRIFT_DETECTED":
            frappe.throw(frappe._("Historical demand has changed since certification. Ask a manager to review the dataset."))
        raise
    if not history["coverage_end"] or len(history["rows"]) < MIN_HISTORY * len(items):
        frappe.throw(frappe._("Verified daily demand is unavailable or insufficient for the selected items."))
    origin = date.fromisoformat(history["coverage_end"])
    if forecast_month is not None:
        if (first, last) != month_bounds(forecast_month):
            frappe.throw("INVALID_SCOPE")
        if first <= origin:
            frappe.throw(frappe._("The forecast month overlaps verified history. Choose a later month."))
        if first <= date.fromisoformat(frappe.utils.nowdate()):
            frappe.throw(frappe._("Choose a month that starts after the current business date."))
        if (last - origin).days > MAX_COVERAGE:
            frappe.throw(frappe._("The month ends more than 366 days after the verified cutoff. Choose an earlier month."))
    elif not origin < first <= last <= origin + timedelta(days=MAX_COVERAGE):
        frappe.throw("INVALID_SCOPE")
    try:
        projection = generate_projection(history["rows"], origin, last, method, **settings)
    except ForecastFailure as exc:
        if exc.reason != "METHOD_FAILED":
            frappe.throw(frappe._("Verified daily demand is incomplete or insufficient for the selected method."))
        frappe.throw(frappe._("{0} could not produce a valid forecast for this period. Review the settings or choose another method.")
                     .format(frappe._(METHOD_LABELS[method])))
    for row in projection["rows"]:
        row["phase"], row["fallback_reason"] = behavior(row, method, projection["metadata"])
    rows = projection["rows"]
    scope = {"schema": 1, "algorithm": ALGORITHM, "company": company, "items": items, "origin": str(origin),
             "from": str(first), "to": str(last), "settings": settings, "method": method,
             "dataset": DATASET_ID, "horizon": (last - origin).days, "prefix": history["prefix_sha256"],
             "manifest_sha256": history["manifest_sha256"], "output_digest": digest(rows),
             "evaluation": evaluation}
    if forecast_month is not None:
        scope["forecast_month"] = forecast_month
    if evaluation:
        compatible(evaluation, scope, history)
    return scope, history, projection


def history_summary(company, items):
    role("LED Demand Planner", "Manufacturing Manager", "System Manager")
    if not frappe.has_permission(VERSION, "create"):
        deny()
    return historical_demand.forecast_availability(company, selection(items, 3), END, DATASET_ID)


def choices(scope, history, *, include_labels=False):
    names = frappe.get_list(EVALUATION, filters={"company": scope["company"], "dataset": scope["dataset"]},
                            order_by="creation desc", pluck="name", limit_page_length=0)
    matches = []
    for name in names:
        try:
            matches.append(compatible(name, scope, history, include_label=include_labels))
        except (frappe.ValidationError, frappe.PermissionError):
            continue
        if len(matches) == 20:
            break
    return matches


def preview(company, items, from_date, to_date, method, settings=None, optional_evaluation=None, *, forecast_month=None):
    role("LED Demand Planner", "Manufacturing Manager", "System Manager")
    if not frappe.has_permission(VERSION, "create"):
        deny()
    first, last = preview_dates(from_date, to_date, forecast_month)
    scope, history, projection = projection_for(company, selection(items, 3), first, last, method,
                                                settings_for(settings), optional_evaluation,
                                                forecast_month=forecast_month)
    claims = {"site": frappe.local.site, "actor": frappe.session.user, "intent": secrets.token_hex(16),
              "expires": int(time.time()) + 900, "review": scope}
    token = urlsafe_b64encode(canonical(claims)).decode() + "." + mac("preview", claims, keys("preview")[0])
    evaluations = choices(scope, history, include_labels=True)
    totals = {item: Decimal(0) for item in scope["items"]}
    for row in projection["rows"]:
        if scope["from"] <= row["forecast_date"] <= scope["to"]:
            totals[row["item_code"]] += Decimal(row["forecast_qty"])
    target_days = (date.fromisoformat(scope["to"]) - date.fromisoformat(scope["from"])).days + 1
    summaries = {item: {"total": str(total), "average": str(total / target_days)}
                 for item, total in totals.items()}
    calibration = next(iter(projection["metadata"]["calibration"].values()), {})
    return {"preview_token": token, "provenance": scope, "rows": projection["rows"],
            "coverage_start": str(date.fromisoformat(scope["origin"]) + timedelta(days=1)),
            "history_start": history.get("coverage_start"), "summaries": summaries,
            "calibration_dates": calibration.get("origins", []),
            "stock_uom_by_item": history["stock_uom_by_item"],
            "compatible_evaluations": [row["name"] for row in evaluations],
            "evaluation_choices": evaluations}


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
    if claims["expires"] <= time.time() or review.get("algorithm") != ALGORITHM:
        frappe.throw("STALE_PREVIEW")
    if not frappe.has_permission(VERSION, "create"):
        deny()
    scope, history, projection = projection_for(review["company"], review["items"], review["from"], review["to"],
                                                review["method"], review["settings"], review["evaluation"], lock=True,
                                                forecast_month=review.get("forecast_month"))
    if scope != review:
        frappe.throw("STALE_PREVIEW")
    provenance = {**scope, "scope": history["scope"], "fallback": False,
                  "authorized_cutoff_at_save": history["authorized_cutoff"],
                  "stock_uom_by_item": history["stock_uom_by_item"]}
    provenance["evaluation_reference"] = seal_evaluation(provenance.pop("evaluation"))
    title = frappe._("{0} forecast · {1}").format(frappe._(METHOD_LABELS[scope["method"]]),
                                                 scope.get("forecast_month", scope["from"]))
    fields = {"title": title, "company": scope["company"],
              "forecast_origin": scope["origin"], "planning_horizon": scope["horizon"], "method": scope["method"],
              "variant": "Reconciled" if scope["method"] in RECONCILED else "Raw",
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
