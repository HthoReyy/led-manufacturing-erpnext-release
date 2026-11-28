"""Revalidate the approved quantities just before drafting native purchases."""

import json
from decimal import Decimal

import frappe

from led_planning.engine.explosion import PlanningError
from led_planning.engine.material_planning import purchase_rows
from led_planning.services.material_procurement import _read_mm_request, current_purchase_read, scoped_purchase_requests


def _rec_key(rec):
    return rec["item"], rec["action"], rec["date"], rec["release_date"], rec["demand_id"]


def check_material_selection(run, snapshot, result, reviews, indexes, warehouse):
    from led_planning.adapters import material_planning as mm

    original = {r["index"]: r for r in purchase_rows(snapshot, result) if r["actionable"]}
    for index in indexes:
        if result["recommendations"][index]["action"] != "Purchase" or index not in original:
            frappe.throw("Choose an actionable Purchase recommendation from this plan.")
        if reviews.get(str(index), {}).get("status") != "Approved":
            frappe.throw("Approve all selected recommendations before creating drafts.")

    existing = {}
    with current_purchase_read(run.company):
        for index in indexes:
            name = reviews[str(index)].get("draft")
            if name:
                frappe.has_permission("Material Request", ptype="read", doc=name, throw=True)
                try:
                    trace = _read_mm_request(name, run.company, snapshot)
                except (PlanningError, frappe.DoesNotExistError):
                    frappe.throw("A linked purchase request changed. Calculate a new plan.")
                rec = result["recommendations"][index]
                if (trace["demand_id"], trace["item"], trace["date"], trace["warehouse"]) != (
                        rec["demand_id"], rec["item"], rec["date"], warehouse):
                    frappe.throw("The linked purchase request no longer matches this recommendation.")
                existing[index] = {"doctype": "Material Request", "name": name, "existing": True}
        if len(existing) < len(indexes):
            frappe.has_permission("Material Request", ptype="create", throw=True)
            fresh = mm.snapshot(run.company, str(run.as_of_date), run.input_json)
            planned = mm.calculate(fresh)
            current = {_rec_key(planned["recommendations"][r["index"]]): r
                       for r in purchase_rows(fresh, planned) if r["actionable"]}
    quantities = {}
    for index in indexes:
        if index in existing:
            continue
        row = current.get(_rec_key(result["recommendations"][index]))
        before = original[index]
        if (not row or row["uom"] != before["uom"] or Decimal(row["net_qty"]) != Decimal(before["net_qty"])
                or Decimal(row["outstanding_qty"]) != Decimal(before["outstanding_qty"])):
            frappe.throw("Supply or purchase coverage changed. Calculate and approve the current plan.")
        quantities[index] = Decimal(row["outstanding_qty"])
    return existing, quantities


def check_mts_purchase(run, snapshot, result, index, review):
    """Apply current MM overlap controls while preserving unrelated MTS drafts."""
    from led_planning.adapters import mts

    rec = result["recommendations"][index]
    with current_purchase_read(run.company):
        rows = scoped_purchase_requests(run.company, snapshot)
        relevant_mm = any(row.mm_purchase and row.item_code == rec["item"] for row in rows)
        previous_mm = rec["item"] in snapshot.get("mm_purchase_items", ())
        if not (relevant_mm or previous_mm):
            return None
        coverage = result.get("purchase_coverage", {}).get(str(index), {})
        available = Decimal(coverage.get("outstanding_qty", rec["qty"]))
        if review.get("draft"):
            return available
        current = mts.snapshot(run.company, str(run.as_of_date), run.horizon_days, json.loads(run.input_json))
        planned = mts.plan_snapshot(current)
        for current_index, row in enumerate(planned["recommendations"]):
            if _rec_key(row) == _rec_key(rec):
                remaining = Decimal(planned.get("purchase_coverage", {}).get(str(current_index), {}).get(
                    "outstanding_qty", row["qty"]))
                if remaining == available and Decimal(row["qty"]) == Decimal(rec["qty"]):
                    if available <= 0:
                        frappe.throw("An existing purchase request covers this material shortage.")
                    return available
    frappe.throw("MM supply or request coverage changed. Recalculate MTS before requesting more material.")
