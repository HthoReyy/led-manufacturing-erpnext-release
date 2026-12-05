"""Retained, permission-scoped historical forecast evaluations."""
from collections import Counter
from datetime import date
import json

import frappe

from led_planning.adapters import historical_demand
from led_planning.engine.forecast_evaluation import METHODS, compatible_uom_metrics, evaluate, metrics
from led_planning.engine.historical_dataset import END, START, canonical, digest
from led_planning.services.feature01_access import EVALUATION, deny, require_read, role
from led_planning.services.historical_dataset import insert

ALGORITHM = "operational-forecast-v1"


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


def run(company, items, evaluation_start, evaluation_end, horizon, methods, settings, dataset_version):
    role("LED Demand Planner", "Manufacturing Manager", "System Manager")
    items, methods = selection(items, 3), selection(methods, 5)
    settings = settings_for(settings)
    start, end = date.fromisoformat(evaluation_start), date.fromisoformat(evaluation_end)
    horizon = int(horizon)
    if not START <= start <= end <= END or horizon not in (28, 31, 90) or set(methods) - METHODS:
        frappe.throw("INVALID_SCOPE")
    if not frappe.has_permission(EVALUATION, "create"):
        deny()
    history = historical_demand.read(company, items, end, dataset_version, "evaluation", lock=True)
    periods, excluded, detail, combined = evaluate(history["rows"], items, start, end, horizon, methods, settings)
    if not periods:
        return {"status": "NO_VALID_PERIOD", "range_start": str(start), "range_end": str(end),
                "valid_period_count": 0, "excluded_periods": excluded}
    provenance = {"company": company, "items": items, "dataset": dataset_version,
                  "manifest_sha256": history["manifest_sha256"], "methods": methods, "settings": settings,
                  "start": str(start), "end": str(end), "horizon": horizon, "algorithm": ALGORITHM,
                  "schema": 1, "observed_through": history["coverage_end"],
                  "history_prefix": history["prefix_sha256"],
                  "periods": [[p["origin"], p["input_hash"], p["target_hash"]] for p in periods]}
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
              "horizon": horizon, "fingerprint": fingerprint,
              "methods_json": canonical(methods).decode(),
              "result_json": canonical({"scope": history["scope"], "summary": summary, "detail": detail}).decode()}
    doc = insert(EVALUATION, values, "evaluate")
    return {**result_for(doc), "reused": False}
