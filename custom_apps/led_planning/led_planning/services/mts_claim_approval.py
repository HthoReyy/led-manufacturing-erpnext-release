"""Verify a settled Claim's approval inside Planner MTS without opening its run."""
import re
from decimal import Decimal

import frappe

from led_planning.engine.explosion import PlanningError
from led_planning.services.mts_access import (
    authorize_mts_request, is_limited_planner, require_source_read,
)
from led_planning.services.replenishment import _hash, base_identity


def _verify_settled_approval(snapshot, request, claim):
    """Return a proof digest for one persisted Claim/MR pair, never run data."""
    if not is_limited_planner():
        from led_planning.services.release_control import planner_projection
        if not planner_projection():
            raise frappe.PermissionError("Planner MTS approval verification is restricted")
        # Reproduce the saved Planner projection for the actual reviewer only
        # inside the fenced reader; retain that actor's historical source rights.
        require_source_read("LED MRP Run", claim.source_run)
    company = snapshot["company"]
    authorize_mts_request(company, {})
    if (request.company != company or request.docstatus != 1 or len(request.items) != 1
            or request.status in ("Stopped", "Cancelled") or getattr(request, "amended_from", None)
            or claim.company != company or claim.state != "Active"
            or claim.native_doctype != "Material Request" or claim.native_name != request.name
            or claim.action not in ("Purchase", "Manufacture")
            or claim.action != request.material_request_type):
        raise PlanningError("Claim and Material Request lifecycle do not match")

    line = request.items[0]
    if (not line.schedule_date or not claim.demand_id or not claim.source_run
            or claim.item_code not in snapshot["boms"] or claim.warehouse not in snapshot["warehouses"]
            or line.warehouse != claim.warehouse or line.item_code != claim.item_code
            or str(line.schedule_date) != str(claim.requirement_date)):
        raise PlanningError("Claim does not match the authorized item and warehouse scope")

    for doctype, name in (("Material Request", request.name), ("LED Replenishment Claim", claim.name),
                          ("Item", line.item_code), ("Warehouse", line.warehouse)):
        require_source_read(doctype, name)
    warehouse = frappe.db.get_value("Warehouse", line.warehouse, ("company", "disabled", "is_group"), as_dict=True)
    if not warehouse or warehouse.company != company or warehouse.disabled or warehouse.is_group:
        raise frappe.PermissionError("Claim warehouse is outside the authorized planning scope")

    covered = Decimal(str(claim.covered_qty))
    index = claim.recommendation_index
    obligation = {"item": line.item_code, "action": claim.action, "date": str(line.schedule_date),
                  "demand_id": claim.demand_id}
    if (not covered.is_finite() or covered <= 0 or covered != Decimal(str(line.stock_qty))
            or not re.fullmatch(r"[0-9a-f]{64}", claim.identity_key or "")
            or claim.base_key != base_identity(company, obligation, line.warehouse)
            or type(index) is not int or index < 0):
        raise PlanningError("Claim identity or quantity is invalid")

    recommendation_path = f"$.recommendations[{index}]"
    review_path = f'$."{index}"'
    # The stored Claim owns the join. Project only the matching recommendation
    # and approval scalars. Never load a historical MRP document or its evidence.
    rows = frappe.db.sql("""
        SELECT
            JSON_VALUE(r.result_json, CONCAT(%(recommendation)s, '.item')) AS item_code,
            JSON_VALUE(r.result_json, CONCAT(%(recommendation)s, '.action')) AS action,
            JSON_VALUE(r.result_json, CONCAT(%(recommendation)s, '.date')) AS required_date,
            JSON_VALUE(r.result_json, CONCAT(%(recommendation)s, '.demand_id')) AS demand_id,
            JSON_VALUE(r.result_json, CONCAT(%(recommendation)s, '.qty')) AS quantity,
            JSON_VALUE(r.review_json, CONCAT(%(review)s, '.status')) AS approval_status,
            JSON_VALUE(r.review_json, CONCAT(%(review)s, '.draft')) AS approved_request
        FROM `tabLED Replenishment Claim` c
        JOIN `tabLED MRP Run` r ON r.name = c.source_run AND r.company = c.company
        WHERE c.name = %(claim)s AND c.state = 'Active' AND c.company = %(company)s
            AND c.identity_key = %(identity)s AND c.base_key = %(base)s
            AND c.item_code = %(item)s AND c.warehouse = %(warehouse)s AND c.action = %(action)s
            AND c.requirement_date = %(date)s AND c.demand_id = %(demand)s
            AND c.covered_qty = %(covered)s
            AND c.native_doctype = 'Material Request' AND c.native_name = %(request)s
            AND c.source_run = %(source)s AND c.recommendation_index = %(index)s
            AND r.mode = 'ERPNext' AND r.status = 'Calculated' AND COALESCE(r.is_invalid, 0) = 0
            AND JSON_VALUE(r.snapshot_json, '$.company') = c.company
            AND JSON_CONTAINS(JSON_EXTRACT(r.snapshot_json, '$.warehouses'), JSON_QUOTE(c.warehouse)) = 1
        """, {"claim": claim.name, "company": company, "identity": claim.identity_key, "base": claim.base_key,
                "request": request.name, "source": claim.source_run, "index": index,
                "item": line.item_code, "warehouse": line.warehouse, "action": claim.action,
                "date": obligation["date"], "demand": claim.demand_id, "covered": covered,
                "recommendation": recommendation_path, "review": review_path}, as_dict=True)
    if len(rows) != 1:
        raise PlanningError("Claim's source run cannot prove approval")
    row = rows[0]
    if (row.item_code != obligation["item"] or row.action != obligation["action"]
            or row.required_date != obligation["date"] or row.demand_id != obligation["demand_id"]
            or row.approval_status != "Approved" or row.approved_request != request.name):
        raise PlanningError("Recommendation ownership or approval does not match")
    approved = Decimal(str(row.quantity))
    if not approved.is_finite() or approved < covered:
        raise PlanningError("Recommendation does not cover the claimed quantity")
    return _hash({"claim": claim.identity_key, "source": claim.source_run, "index": index,
                  "obligation": obligation, "request": request.name, "covered": str(covered),
                  "approval": row.approval_status, "approved": str(approved)})
