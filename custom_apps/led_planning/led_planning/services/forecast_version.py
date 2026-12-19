"""Signed review, idempotent Draft insertion and manager approval."""
from base64 import urlsafe_b64decode, urlsafe_b64encode
from contextlib import contextmanager
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
import hashlib
import hmac
import json
import re
import secrets
import time

import frappe
from cryptography.fernet import Fernet, InvalidToken, MultiFernet

from led_planning.adapters import historical_demand
from led_planning.engine.forecast_evaluation import behavior
from led_planning.engine.forecast_recommendation import POLICY as RECOMMENDATION_POLICY
from led_planning.engine.historical_dataset import END, VERSION as DATASET_ID, canonical, digest
from led_planning.engine.operational_forecast import (
    ALGORITHM, MAX_COVERAGE, METHODS, MIN_HISTORY, RECONCILED, ForecastFailure, generate_projection, month_bounds,
)
from led_planning.services.feature01_access import EVALUATION, VERSION, deny, intent, require_read, role
from led_planning.services import forecast_evaluation
from led_planning.services.forecast_evaluation import FIXED_HORIZONS, selection, settings_for

CORE = ("company", "forecast_origin", "planning_horizon", "method", "variant", "data_source",
        "model_config_reference", "forecast_json", "reconciliation_json", "calibration_json",
        "verification_status", "requested_from", "requested_to", "dataset", "related_evaluation",
        "preview_id")
AUDIT = ("approved_by", "approved_at", "fallback_ack_by", "fallback_ack_at")
LEGACY_REFERENCE_BYTES = 560
DECISION_BYTES = 4096
DECISION_FORMAT = 2
RETAINED_DECISION_POLICIES = frozenset(("forecast-recommendation-v1",))
PREVIEW_TOKEN_LIMIT = 8192
# Fernet protects and encodes the fixed payload with one block of padding.
MAX_DECISION_CIPHERTEXT = 5560
SELECTION_FIELDS = ("mode", "evaluation", "policy", "recommendation_digest")
SUMMARY_FIELDS = ("winner", "metric", "score", "rmse", "bias", "common_periods", "pairs", "tie_break")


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
            decode_decision(data)
            return data
    except (InvalidToken, ValueError, KeyError, TypeError):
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
    if len(encoded) > LEGACY_REFERENCE_BYTES or b"\0" in encoded:
        frappe.throw("INVALID_EVALUATION_REFERENCE")
    return evaluation_cipher().encrypt(encoded.ljust(LEGACY_REFERENCE_BYTES, b"\0")).decode()


def selection_claim(decision):
    return {field: decision[field] for field in SELECTION_FIELDS}


def valid_reference(name):
    if name is None:
        return True
    if not isinstance(name, str) or not name or "\0" in name:
        return False
    try:
        return len(name.encode()) <= LEGACY_REFERENCE_BYTES
    except UnicodeEncodeError:
        return False


def valid_selection_claim(claim):
    if not isinstance(claim, dict) or set(claim) != set(SELECTION_FIELDS):
        return False
    if not valid_reference(claim["evaluation"]):
        return False
    if claim["mode"] == "manual":
        return claim["policy"] is None and claim["recommendation_digest"] is None
    if claim["mode"] == "recommended":
        value = claim["recommendation_digest"]
        return (bool(claim["evaluation"]) and isinstance(claim["policy"], str)
                and claim["policy"] in RETAINED_DECISION_POLICIES
                and isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value) is not None)
    return False


def valid_summary_row(row, method):
    if not isinstance(row, dict) or set(row) != set(SUMMARY_FIELDS):
        return False
    if (row["winner"] != method or not isinstance(method, str) or method not in METHODS
            or row["metric"] not in ("wape", "mae")
            or row["tie_break"] not in (None, "rmse", "absolute_bias", "method_id")
            or type(row["common_periods"]) is not int or type(row["pairs"]) is not int
            or not 2 <= row["common_periods"] <= row["pairs"]):
        return False
    try:
        values = [row[key] for key in ("score", "rmse", "bias")]
        if any(not isinstance(value, str) for value in values):
            return False
        score, rmse, bias = map(Decimal, values)
        return all(value.is_finite() for value in (score, rmse, bias)) and score >= 0 and rmse >= 0
    except InvalidOperation:
        return False


def validate_decision(decision, scope):
    if not isinstance(decision, dict) or set(decision) != {*SELECTION_FIELDS, "summary"}:
        raise ValueError("Invalid decision")
    if not valid_selection_claim(selection_claim(decision)):
        raise ValueError("Invalid decision claim")
    summary = decision["summary"]
    if decision["mode"] == "manual":
        if summary is not None:
            raise ValueError("Unexpected recommendation summary")
    elif (not isinstance(summary, dict) or set(summary) != set(scope["items"])
          or not all(valid_summary_row(row, scope["method"]) for row in summary.values())):
        raise ValueError("Invalid recommendation summary")


def decision_bytes(decision, scope):
    validate_decision(decision, scope)
    payload = canonical({"format": DECISION_FORMAT, "selection": decision})
    if len(payload) > DECISION_BYTES:
        raise ValueError("Decision exceeds storage bound")
    return payload.ljust(DECISION_BYTES, b"\0")


def decode_decision(provenance):
    encrypted = provenance.get("evaluation_reference")
    if encrypted is None:
        return None, None
    # Both formats encrypt a fixed-length payload. Bound before decoding.
    if not isinstance(encrypted, str) or not 1 <= len(encrypted) <= MAX_DECISION_CIPHERTEXT:
        raise ValueError("Invalid decision ciphertext")
    raw = evaluation_cipher().decrypt(encrypted.encode("ascii"))
    if len(raw) == LEGACY_REFERENCE_BYTES:
        name = raw.rstrip(b"\0").decode() or None
        if not valid_reference(name):
            raise ValueError("Invalid historical reference")
        return name, None
    if len(raw) != DECISION_BYTES:
        raise ValueError("Invalid decision size")
    envelope = json.loads(raw.rstrip(b"\0"))
    if not isinstance(envelope, dict) or set(envelope) != {"format", "selection"} or envelope["format"] != DECISION_FORMAT:
        raise ValueError("Invalid decision format")
    decision = envelope["selection"]
    if decision_bytes(decision, provenance) != raw:
        raise ValueError("Noncanonical decision envelope")
    return decision["evaluation"], decision


def private_evaluation(provenance):
    return decode_decision(provenance)[0]


@contextmanager
def quiet_validation_messages():
    # A caught Frappe permission/validation error can still emit a Desk message.
    previous = frappe.flags.mute_messages
    frappe.flags.mute_messages = True
    try:
        yield
    finally:
        frappe.flags.mute_messages = previous


def evaluation_readable(name):
    if not name:
        return False
    with quiet_validation_messages():
        try:
            return bool(frappe.has_permission(EVALUATION, "read", doc=name, ignore_share_permissions=True))
        except (frappe.DoesNotExistError, frappe.PermissionError):
            return False


def visible_evaluation(doc):
    require_read(VERSION, doc.name)
    if not doc.provenance_json:
        return None
    name = private_evaluation(verified_provenance(doc))
    return name if evaluation_readable(name) else None


def decision_view(decision):
    return {field: decision[field] for field in ("mode", "evaluation", "summary")}


def visible_decision(doc):
    data = check_existing_source(doc)
    unavailable = {"status": "unavailable", "method": doc.method}
    if not data:
        return unavailable
    name, decision = decode_decision(data)
    if decision is None or not evaluation_readable(name):
        return unavailable
    return {"status": "available", "method": doc.method, **decision_view(decision)}


def selection_for(mode, scope):
    name = scope["evaluation"]
    if mode not in ("manual", "recommended") or not valid_reference(name):
        frappe.throw("INVALID_SELECTION")
    decision = {"mode": mode, "evaluation": name, "policy": None, "recommendation_digest": None, "summary": None}
    if mode == "recommended":
        if not name:
            frappe.throw("NO_APPLICABLE_RECOMMENDATION")
        record = forecast_evaluation.recommendation_for(frappe.get_doc(EVALUATION, name))
        results = record["items"]
        if (record["policy"] != RECOMMENDATION_POLICY or set(results) != set(scope["items"])
                or any(row["status"] != "recommended" or row["winner"] != scope["method"]
                       for row in results.values())):
            frappe.throw("NO_APPLICABLE_RECOMMENDATION")
        decision.update(policy=record["policy"], recommendation_digest=record["digest"],
                        summary={item: {field: row[field] for field in SUMMARY_FIELDS}
                                 for item, row in results.items()})
    try:
        decision_bytes(decision, scope)
    except (ValueError, TypeError, KeyError):
        frappe.throw("INVALID_SELECTION")
    return decision


def compatible(name, scope, history, *, include_label=False):
    require_read(EVALUATION, name)
    doc = frappe.get_doc(EVALUATION, name)
    try:
        data = json.loads(doc.result_json)["summary"]["provenance"]
        observed = data["observed_through"]
        if scope["algorithm"] == ALGORITHM:
            first, last, origin = (date.fromisoformat(scope[key]) for key in ("from", "to", "origin"))
            match = data.get("lead_profiles") == [[(first - origin).days, (last - first).days + 1]]
        else:
            match = scope["horizon"] in FIXED_HORIZONS and data["horizon"] == scope["horizon"]
        prefix = history["prefixes"].get(observed)
        match = (match and all(data[k] == scope[k] for k in ("company", "items", "dataset", "settings", "algorithm"))
                 and scope["method"] in data["methods"] and bool(observed)
                 and observed <= scope["origin"] and prefix is not None and prefix == data["history_prefix"])
        if match:
            if include_label:
                return {"name": name, "start": data["start"], "end": data["end"],
                        "horizon": data["horizon"], "method": scope["method"]}
            return name
    except (AttributeError, KeyError, TypeError, ValueError):
        # Incomplete historical evidence cannot support a new generation.
        pass
    frappe.throw("INCOMPATIBLE_EVALUATION")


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
        first, last = date.fromisoformat(from_date), date.fromisoformat(to_date)
        if str(first) != from_date or str(last) != to_date:
            raise ValueError
        return str(first), str(last)
    except (TypeError, ValueError):
        frappe.throw(frappe._("INVALID_SCOPE: Enter valid From Date and To Date values."))


def check_operational_dates(origin, first, last, forecast_month=None):
    business_date = date.fromisoformat(frappe.utils.nowdate())
    if forecast_month is not None and (first, last) != month_bounds(forecast_month):
        frappe.throw("INVALID_SCOPE")
    if origin > business_date:
        frappe.throw(frappe._("INVALID_SCOPE: The verified forecast origin is after the current business date."))
    if first > last:
        frappe.throw(frappe._("INVALID_SCOPE: From Date must be on or before To Date."))
    if first <= origin:
        frappe.throw(frappe._("The forecast month overlaps verified history. Choose a later month.") if forecast_month
                     else frappe._("INVALID_SCOPE: Choose a From Date after verified history."))
    if first <= business_date:
        frappe.throw(frappe._("Choose a month that starts after the current business date.") if forecast_month
                     else frappe._("INVALID_SCOPE: Choose a From Date after the current business date."))
    if (last - origin).days > MAX_COVERAGE:
        frappe.throw(frappe._("The month ends more than 366 days after the verified cutoff. Choose an earlier month.")
                     if forecast_month else frappe._("INVALID_SCOPE: To Date is more than 366 days after the verified cutoff."))


def projection_for(company, items, requested_from, requested_to, method, settings, evaluation,
                   lock=False, *, forecast_month=None):
    if not isinstance(method, str) or method not in METHODS:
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
    check_operational_dates(origin, first, last, forecast_month)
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
    # Rejected menu candidates are expected. Frappe retains messages even
    # when the related validation or permission exception is caught.
    with quiet_validation_messages():
        names = frappe.get_list(EVALUATION, filters={"company": scope["company"], "dataset": scope["dataset"]},
                                order_by="creation desc", pluck="name", limit_page_length=0)
        matches = []
        for name in names:
            try:
                matches.append(compatible(name, scope, history, include_label=include_labels))
            except (frappe.ValidationError, frappe.PermissionError, frappe.DoesNotExistError):
                continue
            if len(matches) == 20:
                break
        return matches


def preview(company, items, from_date, to_date, method, settings=None, optional_evaluation=None, *,
            forecast_month=None, selection_mode="manual"):
    role("LED Demand Planner", "Manufacturing Manager", "System Manager")
    if not frappe.has_permission(VERSION, "create"):
        deny()
    if optional_evaluation == "":
        optional_evaluation = None
    if selection_mode not in ("manual", "recommended") or not valid_reference(optional_evaluation):
        frappe.throw("INVALID_SELECTION")
    first, last = preview_dates(from_date, to_date, forecast_month)
    scope, history, projection = projection_for(company, selection(items, 3), first, last, method,
                                                settings_for(settings), optional_evaluation,
                                                forecast_month=forecast_month)
    decision = selection_for(selection_mode, scope)
    claims = {"selection": selection_claim(decision), "site": frappe.local.site, "actor": frappe.session.user, "intent": secrets.token_hex(16),
              "expires": int(time.time()) + 900, "review": scope}
    token = urlsafe_b64encode(canonical(claims)).decode() + "." + mac("preview", claims, keys("preview")[0])
    if len(token) > PREVIEW_TOKEN_LIMIT:
        frappe.throw("INVALID_SELECTION")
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
            "requested_days": target_days, "decision": decision_view(decision),
            "coverage_start": str(date.fromisoformat(scope["origin"]) + timedelta(days=1)),
            "history_start": history.get("coverage_start"), "summaries": summaries,
            "calibration_dates": calibration.get("origins", []),
            "stock_uom_by_item": history["stock_uom_by_item"],
            "compatible_evaluations": [row["name"] for row in evaluations],
            "evaluation_choices": evaluations}


def token_claims(token):
    try:
        if not isinstance(token, str) or len(token) > PREVIEW_TOKEN_LIMIT:
            raise ValueError
        payload, signature = token.split(".", 1)
        data = json.loads(urlsafe_b64decode(payload))
        if (not verify("preview", data, signature) or data["site"] != frappe.local.site
                or data["actor"] != frappe.session.user):
            raise ValueError
        if "selection" in data and (not valid_selection_claim(data["selection"])
                                    or data["selection"]["evaluation"] != data["review"]["evaluation"]):
            raise ValueError
        return data
    except (ValueError, TypeError, KeyError):
        frappe.throw("INVALID_PREVIEW")


def save(preview_token):
    role("LED Demand Planner", "Manufacturing Manager", "System Manager")
    claims = token_claims(preview_token)
    review = claims["review"]
    selected = claims.get("selection")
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
        name, decision = decode_decision(data)
        if (any(data.get(key) != value for key, value in review.items() if key != "evaluation")
                or name != review["evaluation"]
                or (selection_claim(decision) if decision else None) != selected):
            frappe.throw("INVALID_PREVIEW")
        if name:
            require_read(EVALUATION, name)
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
    name = provenance.pop("evaluation")
    if selected is None:
        provenance["evaluation_reference"] = seal_evaluation(name)
    else:
        decision = selection_for(selected["mode"], scope)
        if selection_claim(decision) != selected:
            frappe.throw("STALE_PREVIEW")
        provenance["evaluation_reference"] = evaluation_cipher().encrypt(decision_bytes(decision, scope)).decode()
    check_operational_dates(*(date.fromisoformat(scope[key]) for key in ("origin", "from", "to")),
                            forecast_month=scope.get("forecast_month"))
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
