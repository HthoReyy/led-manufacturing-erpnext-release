"""Desk preview and immutable ERPNext MRP Run for Forecast Material Planning."""

import json
from datetime import timedelta

import frappe
from frappe.model.meta import get_field_precision

from led_planning.adapters.erpnext import snapshot as erp_snapshot
from led_planning.adapters.mts import _digest, _sales_commitments
from led_planning.engine.explosion import PlanningError
from led_planning.engine.forecast_explorer import iso_date, read_daily
from led_planning.engine.material_planning import (
    PURPOSE, allocate_request_coverage, dated_demands, purchase_rows, purchase_summary,
)
from led_planning.engine.timed import plan
from led_planning.services.material_procurement import (
    add_purchase_supplies, read_purchases, request_balances, scoped_purchase_requests,
)
from led_planning.services.planning_reads import planning_reads
from led_planning.services.mts_access import authorize_material_plan, material_erpnext_scope, require_source_read


def _strings(values, label, maximum, allow_empty=False):
    if (not isinstance(values, list) or len(values) > maximum or (not values and not allow_empty)
            or any(not isinstance(value, str) or not value for value in values)
            or len(set(values)) != len(values)):
        raise PlanningError(f"Select valid, distinct {label}.")
    return sorted(values)


@planning_reads()
def snapshot(company, planning_date, inputs):
    if isinstance(inputs, str):
        inputs = json.loads(inputs)
    if not isinstance(inputs, dict):
        raise PlanningError("Select Material Planning filters.")
    version = inputs.get("forecast_version")
    config = inputs.get("material_planning")
    if not isinstance(company, str) or not company or not isinstance(version, str) or not version or not isinstance(config, dict):
        raise PlanningError("Select a company and approved forecast version.")
    warehouses = _strings(inputs.get("warehouses"), "planning warehouses", 100)
    recipient = config.get("purchase_warehouse")
    if recipient not in warehouses:
        raise PlanningError("Choose a purchase warehouse from the planning warehouses.")
    within = config.get("due_soon_days", 7)
    if type(within) is not int or not 0 <= within <= 365:
        raise PlanningError("Due Soon Within must be a whole number from 0 to 365.")
    today = iso_date(planning_date)
    if today.isoformat() != frappe.utils.nowdate():
        raise PlanningError("Planning Date must be today because stock and open supply are current.")
    first, last = iso_date(config.get("from_date")), iso_date(config.get("to_date"))
    if first > last or last < today or (last - today).days > 3660:
        raise PlanningError("Use a valid forecast date range ending today or later within the supported horizon.")
    authorize_material_plan(company, warehouses, version)
    doc = frappe.get_doc("LED Forecast Version", version)
    if doc.company != company or doc.status != "Approved":
        raise PlanningError("The forecast must be Approved and belong to the selected company.")
    if hasattr(doc, "legacy_seal"):
        from led_planning.services.forecast_version import check_existing_source

        check_existing_source(doc)
    origin = iso_date(doc.forecast_origin)
    if origin > today or first <= origin or last > origin + timedelta(days=doc.planning_horizon):
        raise PlanningError("Select a forecast with an origin no later than Planning Date and dates within its coverage.")
    daily = read_daily(doc.forecast_json, origin, doc.planning_horizon)
    items = _strings(config.get("items") or list(daily), "forecast items", 50)
    start = max(today, origin + timedelta(days=1))
    days = [start + timedelta(days=offset) for offset in range((last - start).days + 1)]
    for item in items:
        if item not in daily or first < min(daily[item]) or any(day not in daily[item] for day in days):
            raise PlanningError(f"{item}: forecast coverage is incomplete for the selected dates.")

    placeholders = [{"id": f"material-check:{item}", "item": item, "date": str(today), "qty": "1"} for item in items]
    horizon = max(1, (last - today).days)
    with material_erpnext_scope(company, warehouses):
        base = erp_snapshot(company, str(today), horizon, {"demands": placeholders, "warehouses": warehouses})
        precision = get_field_precision(frappe.get_meta("Material Request Item").get_field("qty"))
        whole_uoms = set(frappe.get_all("UOM", filters={"must_be_whole_number": 1}, pluck="name"))
        for item, policy in base["policies"].items():
            expected_action = "Manufacture" if base["boms"][item] else "Purchase"
            if policy["action"] != expected_action:
                raise PlanningError(f"{item}: Item replenishment type conflicts with the selected BOM.")
            policy["quantity_precision"] = 0 if policy["stock_uom"] in whole_uoms else precision

        # Use the same owner-attributed reservations and verified deliveries as MTS.
        commitments = {}
        cutoff = doc.creation if str(doc.creation) == str(doc.modified) else None
        for item in items:
            for row in base["bin_snapshot"]:
                if row["item"] == item and abs(float(row["bin_reserved_stock"]) - float(row["sre_reserved"])) > 0.000001:
                    raise PlanningError(f"{item}: stock reservations require review before planning.")
            commitments[item] = [line for wh in warehouses
                for line in _sales_commitments(company, item, wh, today, cutoff, base["reservation_snapshot"])]
        demands, consumption = dated_demands({item: daily[item] for item in items}, commitments,
            {item: base["policies"][item]["quantity_precision"] for item in items}, version, start, last)
        requests = scoped_purchase_requests(company, base)
        traces, blockers = read_purchases(company, base, requests, flag_unmanaged=True)
        add_purchase_supplies(base, traces)

    # The generic snapshot prompts users to import commitments manually.
    base["exceptions"] = [issue for issue in base["exceptions"]
        if not issue["reason"].startswith("Explicit demand must not duplicate")]
    for issue in base["exceptions"]:
        if issue.get("supply_source") or any(word in issue["reason"] for word in ("has no receipt date", "over-reserved", "Negative")):
            if issue["item"] and base["boms"].get(issue["item"]) is None:
                blockers.setdefault(issue["item"], []).append(issue["reason"])
    known = {(issue["item"], issue["reason"]) for issue in base["exceptions"]}
    base["exceptions"].extend({"item": item, "reason": warning} for item, warnings in blockers.items()
                              for warning in warnings if (item, warning) not in known)
    base["supplies"].sort(key=lambda supply: supply["source"])
    base["bin_snapshot"].sort(key=lambda row: (row["item"], row["warehouse"]))
    base["reservation_snapshot"].sort(key=lambda row: row["name"])
    base["exceptions"].sort(key=lambda row: (row["item"], row["reason"]))
    source_documents = {("Item", item) for item in base["boms"]}
    source_documents.update(("BOM", bom["name"]) for bom in base["boms"].values() if bom)
    source_documents.update((parts[0], parts[1]) for supply in base["supplies"]
                            if len(parts := supply["source"].split(":")) > 1)
    source_documents.update(("Material Request", row.name) for row in requests)
    source_documents.update(("LED Replenishment Claim", trace["claim"]) for trace in traces)
    source_documents.update(("Purchase Receipt", receipt["receipt"]) for trace in traces
        for order in trace["orders"] for receipt in order["receipts"])
    source_documents.update(("Sales Order", row["source"].split(":")[1]) for rows in commitments.values() for row in rows)
    source_documents.update(("Delivery Note", line["delivery_note"]) for rows in commitments.values()
                            for row in rows for line in row.get("deliveries", []))
    for row in base["reservation_snapshot"]:
        for kind, name in ((row.voucher_type, row.voucher_no), (row.from_voucher_type, row.from_voucher_no)):
            if kind and name:
                source_documents.add((kind, name))
    base.update({
        "purpose": PURPOSE, "demands": demands, "purchase_blockers": blockers, "purchase_requests": request_balances(traces),
        "forecast_version": {"name": version, "origin": str(origin), "method": doc.method, "coverage_end": str(last)},
        "material_planning": {"items": items, "from_date": str(first), "to_date": str(last),
            "forecast_start": str(start), "purchase_warehouse": recipient, "due_soon_days": within},
        "forecast_consumption": consumption, "source_documents": sorted(source_documents),
    })
    return base


def calculate(snapshot):
    result = plan(snapshot) if snapshot["demands"] else {
        "requirements": [], "recommendations": [], "shortages": [], "exceptions": list(snapshot["exceptions"]),
        "assumptions": [],
    }
    result["assumptions"].extend([
        "Forecast consumed by Sales Orders for the same item and delivery date. Earlier outstanding demand is included before filtering the display.",
        "Residual forecast is rounded cumulatively per stock UOM over the calculated date range.",
        "Eligible stock and firm receipts are pooled across the selected warehouses. Requests are separate planning coverage.",
        "Manufacture recommendations are retained for BOM pegging. This plan releases purchases only.",
    ])
    result["purchase_coverage"] = allocate_request_coverage(result["recommendations"], snapshot["purchase_requests"])
    return result


def _snapshot_for_desk(company, planning_date, inputs):
    try:
        return snapshot(company, planning_date, inputs)
    except (ValueError, PlanningError) as exc:
        frappe.throw(str(exc))


@frappe.whitelist(methods=["POST"])
def preview(company, planning_date, inputs):
    snap = _snapshot_for_desk(company, planning_date, inputs)
    result = calculate(snap)
    rows = purchase_rows(snap, result)
    return {
        "snapshot_digest": _digest(snap), "rows": rows, "summary": purchase_summary(rows, result["exceptions"]),
        "exceptions": result["exceptions"], "assumptions": result["assumptions"], "filters": snap["material_planning"],
        "can_save": frappe.has_permission("LED MRP Run", ptype="create"),
    }


@frappe.whitelist(methods=["POST"])
def save(company, planning_date, inputs, snapshot_digest):
    frappe.has_permission("LED MRP Run", ptype="create", throw=True)
    snap = _snapshot_for_desk(company, planning_date, inputs)
    if _digest(snap) != snapshot_digest:
        frappe.throw("Stock, supply or planning inputs changed. Calculate the plan again.")
    result = calculate(snap)
    result["material_actions"] = {str(row["index"]): {"outstanding_qty": row["outstanding_qty"], "warnings": row["warnings"]}
                                  for row in purchase_rows(snap, result) if row["actionable"]}
    run = frappe.get_doc({
        "doctype": "LED MRP Run", "title": f"{PURPOSE} · {snap['forecast_version']['name']}",
        "mode": "ERPNext", "company": company, "as_of_date": planning_date, "horizon_days": snap["horizon_days"],
        "input_json": json.dumps({"forecast_version": snap["forecast_version"]["name"], "warehouses": snap["warehouses"],
            "material_planning": snap["material_planning"]}),
    })
    run.insert()
    run.snapshot_json = frappe.as_json(snap, indent=2)
    run.result_json = json.dumps(result, indent=2)
    run.status = "Calculated"
    run._save_internal()
    return {"run": run.name}


@frappe.whitelist(methods=["GET"])
@planning_reads()
def saved_rows(name):
    run = frappe.get_doc("LED MRP Run", name)
    run.check_permission("read")
    snap = json.loads(run.snapshot_json or "{}")
    if snap.get("purpose") != PURPOSE or run.is_invalid:
        frappe.throw("Select a valid Forecast Material Planning run.")
    result = json.loads(run.result_json)
    reviews = json.loads(run.review_json or "{}")
    rows = purchase_rows(snap, result)
    for row in rows:
        review = reviews.get(str(row["index"]), {})
        row["review"] = review.get("status", "Pending")
        row["draft"] = review.get("draft")
        if str(run.as_of_date) != frappe.utils.nowdate():
            row["actionable"] = False
    return {"rows": rows, "can_review": bool(
        frappe.has_permission("LED MRP Run", "write", doc=run)
        and set(frappe.get_roles()).intersection(["System Manager", "Manufacturing Manager", "LED Production Manager"])),
        "can_create": bool(frappe.has_permission("LED MRP Run", "write", doc=run)
        and frappe.has_permission("Material Request", "create")
        and set(frappe.get_roles()).intersection(["System Manager", "Manufacturing Manager",
            "LED Production Manager", "LED Production Planner"]))}
