"""Retained, permission-scoped historical forecast evaluations."""
from collections import Counter
from datetime import date
import json

import frappe

from led_planning.adapters import historical_demand
from led_planning.engine.forecast_evaluation import compatible_uom_metrics, evaluate, metrics
from led_planning.engine.historical_dataset import END, START, canonical, digest
from led_planning.engine.operational_forecast import ALGORITHM, MAX_COVERAGE, METHODS, month_bounds
from led_planning.services.feature01_access import EVALUATION, deny, require_read, role
from led_planning.services.historical_dataset import insert

FIXED_HORIZONS = (28, 31, 90)


def settings_for(value):
    value = frappe.parse_json(value) if value else {}
    if not isinstance(value, dict) or set(value) - {"delta", "review_days", "lead_days"}:
        frappe.throw("INVALID_SETTINGS")
    result = {"delta": 0.05, "review_days": 7, "lead_days": 7, **value}
    width = result["delta"]
    review, lead = result["review_days"], result["lead_days"]
    if (type(width) not in (int, float) or width not in (0, .025, .05, .10)
            or type(review) is not int or type(lead) is not int
            or min(review, lead) < 0 or not 1 <= review + lead <= 28):
        frappe.throw("INVALID_SETTINGS")
    result["delta"] = float(width)
    return result


def selection(values, maximum):
    values = frappe.parse_json(values)
    if (not isinstance(values, list) or not 1 <= len(values) <= maximum
            or any(not isinstance(v, str) or not v or len(v) > 140 for v in values)
            or len(set(values)) != len(values)):
        frappe.throw("INVALID_SCOPE")
    return sorted(values)


def result_for(doc, page=None):
    require_read(EVALUATION, doc.name)
    stored = json.loads(doc.result_json)
    if page is None:
        return {**stored["summary"], "name": doc.name, "evaluation": doc.name, "status": "Completed"}
    offset = max(0, int(page)) * 200
    return {"name": doc.name, "rows": stored["detail"][offset:offset + 200], "total": len(stored["detail"])}


def series_for(name, item_code, method, origin):
    if any(not isinstance(value, str) or not 1 <= len(value) <= 140
           for value in (name, item_code, method, origin)):
        frappe.throw("INVALID_SCOPE")
    require_read(EVALUATION, name)
    record = json.loads(frappe.get_doc(EVALUATION, name).result_json)
    summary = record["summary"]
    uom = summary["stock_uom_by_item"].get(item_code)
    if (not uom or method not in summary["item_metrics"]
            or not any(period["origin"] == origin for period in summary["periods"])):
        frappe.throw("INVALID_SCOPE")
    rows = [
        {key: row[key] for key in ("forecast_date", "forecast_qty", "actual", "method", "phase")}
        for row in record["detail"]
        if row["item_code"] == item_code and row["requested_method"] == method and row["forecast_origin"] == origin
    ]
    if len(rows) > 90:
        frappe.throw("INVALID_SCOPE")
    return {"rows": rows, "stock_uom": uom}


def evaluation_scope(evaluation_start, evaluation_end, horizon, start_month, end_month, gap_days):
    try:
        if type(gap_days) is int or isinstance(gap_days, str) and gap_days.isascii() and gap_days.isdecimal():
            gap = int(gap_days)
        else:
            raise ValueError
        if start_month is not None or end_month is not None:
            if evaluation_start is not None or evaluation_end is not None or horizon is not None:
                raise ValueError
            start, _ = month_bounds(start_month)
            final_month, end = month_bounds(end_month or start_month)
            if final_month > date.fromisoformat(frappe.utils.nowdate()):
                raise ValueError
            fixed_horizon = None
        else:
            if gap:
                raise ValueError
            start, end = date.fromisoformat(evaluation_start), date.fromisoformat(evaluation_end)
            fixed_horizon = 28 if horizon is None else int(horizon)
            if fixed_horizon not in FIXED_HORIZONS:
                raise ValueError
        if not START <= start <= end <= END or not 0 <= gap <= MAX_COVERAGE - 28:
            raise ValueError
        return start, end, fixed_horizon, gap
    except (TypeError, ValueError, OverflowError):
        frappe.throw(frappe._("Choose valid historical months and a lead gap within forecast coverage.")
                     if start_month is not None or end_month is not None else "INVALID_SCOPE")


def run(company, items, evaluation_start, evaluation_end, horizon, methods, settings, dataset_version,
        *, start_month=None, end_month=None, gap_days=0):
    role("LED Demand Planner", "Manufacturing Manager", "System Manager")
    items, methods = selection(items, 3), selection(methods, 5)
    settings = settings_for(settings)
    if set(methods) - METHODS:
        frappe.throw("INVALID_SCOPE")
    start, end, horizon, gap = evaluation_scope(evaluation_start, evaluation_end, horizon,
                                                start_month, end_month, gap_days)
    if not frappe.has_permission(EVALUATION, "create"):
        deny()
    history = historical_demand.read(company, items, end, dataset_version, "evaluation", lock=True)
    periods, excluded, detail, combined = evaluate(history["rows"], items, start, end, horizon, methods,
                                                    settings, gap_days=gap)
    if not periods:
        return {"status": "NO_VALID_PERIOD", "range_start": str(start), "range_end": str(end),
                "valid_period_count": 0, "excluded_periods": excluded}
    profiles = sorted({(p["first_lead"], p["target_days"]) for p in periods})
    longest = max(first + length - 1 for first, length in profiles)
    provenance = {"company": company, "items": items, "dataset": dataset_version,
                  "manifest_sha256": history["manifest_sha256"], "methods": methods, "settings": settings,
                  "start": str(start), "end": str(end), "horizon": longest, "algorithm": ALGORITHM,
                  "period_mode": "fixed" if horizon else "calendar", "gap_days": gap,
                  "lead_profiles": [list(profile) for profile in profiles],
                  "schema": 1, "observed_through": history["coverage_end"],
                  "history_prefix": history["prefix_sha256"],
                  "periods": [[p["origin"], p["input_hash"], p["target_hash"], p["start"], p["end"]] for p in periods]}
    fingerprint = digest(provenance)
    existing = frappe.db.get_value(EVALUATION, {"fingerprint": fingerprint})
    if existing:
        return {**result_for(frappe.get_doc(EVALUATION, existing)), "reused": True}
    uoms = history["stock_uom_by_item"]
    item_metrics, pooled, composition = {}, {}, {}
    for method in methods:
        item_metrics[method] = {item: {**metrics(combined[method, item]), "uom": uoms[item]} for item in items}
        pooled[method] = compatible_uom_metrics({item: combined[method, item] for item in items}, uoms)
        entries = [row for row in detail if row["requested_method"] == method]
        counts = Counter(row["phase"] for row in entries)
        fallback = [row for row in entries if row["phase"] == "fallback"]
        composition[method] = {"counts": counts, "pure": not (counts["fallback"] or counts["recursive_extension"]),
                               "fallback_item_count": len({r["item_code"] for r in fallback}),
                               "fallback_period_count": len({r["forecast_origin"] for r in fallback})}
    summary = {"range_start": str(start), "range_end": str(end), "valid_period_count": len(periods),
               "warning": "ONE_VALID_PERIOD" if len(periods) == 1 else None,
               "excluded_periods": excluded, "periods": periods, "item_metrics": item_metrics,
               "compatible_uom_metrics": pooled, "method_behavior": composition,
               "chart_summary": detail[:200], "stock_uom_by_item": uoms, "provenance": provenance}
    values = {"company": company, "dataset": dataset_version, "range_start": str(start), "range_end": str(end),
              "horizon": longest, "fingerprint": fingerprint,
              "methods_json": canonical(methods).decode(),
              "result_json": canonical({"scope": history["scope"], "summary": summary, "detail": detail}).decode()}
    doc = insert(EVALUATION, values, "evaluate")
    return {**result_for(doc), "reused": False}
