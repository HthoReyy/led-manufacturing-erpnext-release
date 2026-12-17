"""Read current ERPNext data for a constrained, explicit-demand planning run."""
from decimal import Decimal

import frappe

from led_planning.adapters.bom import snapshot_boms
from led_planning.engine.explosion import PlanningError, number
from led_planning.services.mts_access import (
    authorize_erpnext_snapshot, is_limited_planner, require_source_read,
)


def snapshot(company, as_of_date, horizon_days, inputs):
    # This initial aggregate adapter uses unrestricted queries. Limit it to a role
    # with full system visibility until row-level filtered completeness is designed.
    authorize_erpnext_snapshot(company, inputs)
    if not isinstance(inputs, dict):
        raise PlanningError("Provide explicit demands or an approved forecast version")
    inputs = dict(inputs)
    forecast_meta = None
    if inputs.get("forecast_version"):
        from led_planning.adapters.forecast import demands_from_version
        inputs["demands"], forecast_meta = demands_from_version(inputs["forecast_version"], company, as_of_date, inputs.get("confirmed_demands"), inputs.get("stale_forecast_policy"))
    if not isinstance(inputs.get("demands"), list) or not inputs["demands"]:
        raise PlanningError("Provide an explicit nonempty demands array or forecast version with residual demand")
    warehouses = inputs.get("warehouses")
    if not isinstance(warehouses, list) or not warehouses or len(warehouses) != len(set(warehouses)):
        raise PlanningError("Provide a nonempty unique list of leaf warehouses")
    if not company or not frappe.db.exists("Company", company):
        raise PlanningError("Valid company is required")
    for name in warehouses:
        wh = frappe.db.get_value("Warehouse", name, ["company", "is_group", "disabled"], as_dict=True)
        if not wh or wh.company != company or wh.is_group or wh.disabled:
            raise PlanningError(f"Warehouse {name} must be an enabled leaf in {company}")
    root_items = [d.get("item") for d in inputs["demands"] if isinstance(d, dict)]
    boms = snapshot_boms(root_items, inputs.get("bom_overrides"), company)
    local = getattr(frappe, 'local', None)
    bounded = (is_limited_planner() or getattr(local, '_led_material_erpnext_scope', None)
               or getattr(local, '_led_mts_erpnext_scope', None))
    if bounded:
        for payload in boms.values():
            if payload:
                require_source_read('BOM', payload['name'])
    items = list(boms)
    overrides = inputs.get("policy_overrides", {})
    if not isinstance(overrides, dict) or any(k not in boms or v not in ("Purchase", "Manufacture") for k, v in overrides.items()):
        raise PlanningError("Policy overrides must map planned items to Purchase or Manufacture")
    records = frappe.get_all("Item", filters={"name": ["in", items]}, fields=["name", "stock_uom", "default_material_request_type", "lead_time_days", "safety_stock", "min_order_qty"])
    policies = {}
    exceptions = []
    for item in records:
        require_source_read('Item', item.name)
        lead = item.lead_time_days or 0
        if lead < 0 or int(lead) != lead:
            raise PlanningError(f"Lead time for {item.name} must be a whole number of days")
        action = overrides.get(item.name, item.default_material_request_type)
        policies[item.name] = {"action": action, "lead_days": int(lead), "stock_uom": item.stock_uom,
                               "safety_stock": str(item.safety_stock or 0), "min_order_qty": str(item.min_order_qty or 0),
                               "policy_source": "explicit override" if item.name in overrides else "Item"}
        if item.min_order_qty:
            exceptions.append({"item": item.name, "reason": "Minimum order quantity is not applied by lot-for-lot planning"})
    if len(policies) != len(items):
        raise PlanningError("A BOM component item no longer exists")
    reservations = frappe.get_all("Stock Reservation Entry", filters={"docstatus": 1, "warehouse": ["in", warehouses], "item_code": ["in", items], "status": ["not in", ["Closed", "Delivered", "Cancelled"]]},
                                  fields=["name", "item_code", "warehouse", "reserved_qty", "delivered_qty", "transferred_qty", "consumed_qty", "voucher_type", "voucher_no", "voucher_detail_no", "from_voucher_type", "from_voucher_no"])
    if bounded:
        for reservation in reservations:
            for kind, name in ((reservation.voucher_type, reservation.voucher_no),
                               (reservation.from_voucher_type, reservation.from_voucher_no)):
                if kind and name:
                    if kind not in {'Sales Order', 'Work Order', 'Production Plan', 'Material Request', 'Stock Entry'}:
                        frappe.throw('Unsupported reservation owner requires review.', frappe.PermissionError)
                    require_source_read(kind, name)
                elif kind or name:
                    frappe.throw('Incomplete reservation owner requires review.', frappe.PermissionError)
    reserved = {}
    wo_reserved = {}
    for s in reservations:
        remaining = max(Decimal(0), Decimal(str(s.reserved_qty or 0)) - Decimal(str(s.delivered_qty or 0)) - Decimal(str(s.transferred_qty or 0)) - Decimal(str(s.consumed_qty or 0)))
        key = (s.item_code, s.warehouse)
        reserved[key] = reserved.get(key, Decimal(0)) + remaining
        if s.from_voucher_type == "Work Order" and s.from_voucher_no:
            wo_reserved[s.from_voucher_no] = wo_reserved.get(s.from_voucher_no, Decimal(0)) + remaining
    bins = frappe.get_all("Bin", filters={"warehouse": ["in", warehouses], "item_code": ["in", items]}, fields=["item_code", "warehouse", "actual_qty", "reserved_stock"])
    stock = {item: Decimal(0) for item in items}
    bin_rows = []
    for b in bins:
        actual = Decimal(str(b.actual_qty or 0))
        reservation = reserved.get((b.item_code, b.warehouse), Decimal(0))
        if actual < 0 or reservation > actual:
            exceptions.append({"item": b.item_code, "reason": f"Negative or over-reserved stock in {b.warehouse}; available set to zero"})
        free = max(Decimal(0), actual - reservation)
        stock[b.item_code] += free
        bin_rows.append({"item": b.item_code, "warehouse": b.warehouse, "actual": str(actual), "sre_reserved": str(reservation), "bin_reserved_stock": str(b.reserved_stock or 0), "free": str(free)})
    for item in items:
        safety = number(policies[item]["safety_stock"], "safety stock")
        stock[item] = max(Decimal(0), stock[item] - safety)
    supplies = []
    order_rows = frappe.get_all("Purchase Order Item", filters={"warehouse": ["in", warehouses], "item_code": ["in", items]},
                                fields=["name", "parent", "item_code", "qty", "received_qty", "conversion_factor", "schedule_date", "delivered_by_supplier", "material_request", "sales_order", "production_plan", "project"])
    for row in order_rows:
        require_source_read('Purchase Order', row.parent)
        po = frappe.db.get_value("Purchase Order", row.parent, ["company", "docstatus", "status", "is_subcontracted"], as_dict=True)
        if not po or po.company != company or po.docstatus != 1 or po.status in ("Closed", "Cancelled", "On Hold", "Completed") or po.is_subcontracted or row.delivered_by_supplier:
            continue
        pending = max(Decimal(0), Decimal(str(row.qty or 0)) - Decimal(str(row.received_qty or 0))) * Decimal(str(row.conversion_factor or 1))
        if not pending:
            continue
        if row.material_request or row.sales_order or row.production_plan or row.project:
            exceptions.append({"item": row.item_code, "reason": f"Linked Purchase Order {row.parent} excluded as potentially committed supply",
                               "supply_source": f"Purchase Order:{row.parent}:{row.name}"})
            continue
        if pending and row.schedule_date:
            supplies.append({"item": row.item_code, "qty": str(pending), "date": str(row.schedule_date), "source": f"Purchase Order:{row.parent}:{row.name}"})
        elif pending:
            exceptions.append({"item": row.item_code, "reason": f"Purchase Order {row.parent} has no receipt date"})
    orders = frappe.get_all("Work Order", filters={"company": company, "docstatus": 1, "production_item": ["in", items], "fg_warehouse": ["in", warehouses], "status": ["not in", ["Closed", "Cancelled", "Completed", "Stopped"]]}, fields=["name", "production_item", "qty", "produced_qty", "planned_end_date", "production_plan", "sales_order", "material_request", "project"])
    for wo in orders:
        require_source_read('Work Order', wo.name)
        pending = max(Decimal(0), Decimal(str(wo.qty or 0)) - Decimal(str(wo.produced_qty or 0)) - wo_reserved.get(wo.name, Decimal(0)))
        if not pending:
            continue
        if wo.production_plan or wo.sales_order or wo.material_request or wo.project:
            exceptions.append({"item": wo.production_item, "reason": f"Linked Work Order {wo.name} excluded as potentially committed supply"})
            continue
        if pending and wo.planned_end_date:
            supplies.append({"item": wo.production_item, "qty": str(pending), "date": str(wo.planned_end_date)[:10], "source": f"Work Order:{wo.name}"})
        elif pending:
            exceptions.append({"item": wo.production_item, "reason": f"Work Order {wo.name} has no completion date"})
    today = frappe.utils.nowdate()
    if str(as_of_date) != today:
        exceptions.append({"item": "", "reason": f"Stock is current at extraction ({today}), not reconstructed for the chosen as-of date"})
    exceptions.append({"item": "", "reason": "Explicit demand must not duplicate open ERPNext documents; demand is not imported or deduplicated automatically"})
    return {"as_of_date": str(as_of_date), "horizon_days": horizon_days, "company": company, "warehouses": warehouses,
            "demands": inputs["demands"], "boms": boms, "policies": policies,
            "available_stock": {k: str(v) for k, v in stock.items()}, "bin_snapshot": bin_rows,
            "reservation_snapshot": reservations, "supplies": supplies, "exceptions": exceptions, "forecast_version": forecast_meta}
