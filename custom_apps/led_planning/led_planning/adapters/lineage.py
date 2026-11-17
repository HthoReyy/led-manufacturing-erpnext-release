"""Read-only source lineage inspection; does not calculate linked-demand MRP."""
import frappe
from led_planning.adapters.bom import snapshot_boms
from led_planning.engine.explosion import PlanningError


@frappe.whitelist()
def capture_plan(plan_name):
    """Capture exact child-row links and lifecycle data; never mutate ERPNext.

    This is an audit input, not permission to assume related records are demand.
    """
    frappe.only_for("System Manager")
    plan = frappe.get_doc("Production Plan", plan_name)
    plan.check_permission("read")
    if plan.docstatus != 1:
        frappe.throw("Only a submitted Production Plan can be captured.")
    work_orders = []
    wo_names = frappe.get_all("Work Order", filters={"production_plan": plan.name}, pluck="name", order_by="name")
    for name in wo_names:
        wo = frappe.get_doc("Work Order", name)
        work_orders.append({"name": wo.name, "docstatus": wo.docstatus, "status": wo.status,
                            "production_item": wo.production_item, "qty": wo.qty, "produced_qty": wo.produced_qty,
                            "process_loss_qty": wo.process_loss_qty, "skip_transfer": wo.skip_transfer,
                            "production_plan_item": wo.production_plan_item,
                            "production_plan_sub_assembly_item": wo.production_plan_sub_assembly_item,
                            "sales_order": wo.sales_order, "material_request": wo.material_request,
                            "bom_no": wo.bom_no, "wip_warehouse": wo.wip_warehouse,
                            "fg_warehouse": wo.fg_warehouse, "planned_start_date": wo.planned_start_date,
                            "planned_end_date": wo.planned_end_date,
                            "required_items": [r.as_dict() for r in wo.required_items]})
    reservations = frappe.get_all("Stock Reservation Entry", filters={"voucher_type": "Production Plan", "voucher_no": plan.name},
                                   fields=["name", "docstatus", "status", "item_code", "warehouse", "voucher_type", "voucher_no", "voucher_detail_no", "reserved_qty", "delivered_qty", "transferred_qty", "consumed_qty", "from_voucher_type", "from_voucher_no", "from_voucher_detail_no"], order_by="name")
    if wo_names:
        reservations += frappe.get_all("Stock Reservation Entry", filters={"voucher_type": "Work Order", "voucher_no": ["in", wo_names]},
                                        fields=["name", "docstatus", "status", "item_code", "warehouse", "voucher_type", "voucher_no", "voucher_detail_no", "reserved_qty", "delivered_qty", "transferred_qty", "consumed_qty", "from_voucher_type", "from_voucher_no", "from_voucher_detail_no"], order_by="name")
    mr_items = frappe.get_all("Material Request Item", filters={"production_plan": plan.name},
                              fields=["name", "parent", "item_code", "qty", "ordered_qty", "stock_uom", "conversion_factor", "warehouse", "schedule_date", "material_request_plan_item"], order_by="parent, idx")
    mr_names = sorted({r.parent for r in mr_items})
    requests = frappe.get_all("Material Request", filters={"name": ["in", mr_names]},
                              fields=["name", "docstatus", "status", "material_request_type", "company", "amended_from"], order_by="name") if mr_names else []
    mr_row_names = [r.name for r in mr_items]
    po_items = frappe.get_all("Purchase Order Item", filters={"material_request_item": ["in", mr_row_names]},
                              fields=["name", "parent", "item_code", "qty", "received_qty", "conversion_factor", "warehouse", "schedule_date", "material_request", "material_request_item", "production_plan"], order_by="parent, idx") if mr_row_names else []
    direct_po = frappe.get_all("Purchase Order Item", filters={"production_plan": plan.name},
                                fields=["name", "parent", "item_code", "qty", "received_qty", "conversion_factor", "warehouse", "schedule_date", "material_request", "material_request_item", "production_plan"], order_by="parent, idx")
    po_items = list({row.name: row for row in po_items + direct_po}.values())
    po_items.sort(key=lambda row: (row.parent, row.name))
    po_names = sorted({r.parent for r in po_items})
    purchase_orders = frappe.get_all("Purchase Order", filters={"name": ["in", po_names]},
                                      fields=["name", "docstatus", "status", "company", "amended_from"], order_by="name") if po_names else []
    po_row_names = [r.name for r in po_items]
    pr_items = frappe.get_all("Purchase Receipt Item", filters={"purchase_order_item": ["in", po_row_names]},
                              fields=["name", "parent", "item_code", "qty", "received_qty", "stock_qty", "warehouse", "purchase_order", "purchase_order_item", "material_request", "material_request_item"], order_by="parent, idx") if po_row_names else []
    direct_pr = frappe.get_all("Purchase Receipt Item", filters={"material_request_item": ["in", mr_row_names]},
                                fields=["name", "parent", "item_code", "qty", "received_qty", "stock_qty", "warehouse", "purchase_order", "purchase_order_item", "material_request", "material_request_item"], order_by="parent, idx") if mr_row_names else []
    pr_items = list({row.name: row for row in pr_items + direct_pr}.values())
    pr_items.sort(key=lambda row: (row.parent, row.name))
    pr_names = sorted({r.parent for r in pr_items})
    receipts = frappe.get_all("Purchase Receipt", filters={"name": ["in", pr_names]},
                               fields=["name", "docstatus", "status", "company", "posting_date", "amended_from"], order_by="name") if pr_names else []
    entries = []
    entry_names = frappe.get_all("Stock Entry", filters={"work_order": ["in", wo_names]}, pluck="name", order_by="name") if wo_names else []
    for name in entry_names:
        entry = frappe.get_doc("Stock Entry", name)
        entries.append({"name": name, "docstatus": entry.docstatus, "purpose": entry.purpose,
                        "work_order": entry.work_order, "posting_date": entry.posting_date,
                        "fg_completed_qty": entry.fg_completed_qty, "amended_from": entry.amended_from,
                        "items": [{"name": r.name, "item_code": r.item_code, "s_warehouse": r.s_warehouse,
                                   "t_warehouse": r.t_warehouse, "transfer_qty": r.transfer_qty,
                                   "is_finished_item": r.is_finished_item} for r in entry.items]})
    ledger = frappe.get_all("Stock Ledger Entry", filters={"voucher_type": "Stock Entry", "voucher_no": ["in", entry_names], "is_cancelled": 0},
                            fields=["name", "voucher_no", "voucher_detail_no", "item_code", "warehouse", "actual_qty", "is_cancelled"], order_by="voucher_no, name") if entry_names else []
    return {"plan": {"name": plan.name, "company": plan.company, "status": plan.status,
                     "docstatus": plan.docstatus, "amended_from": plan.amended_from},
            "demand_rows": [r.as_dict() for r in plan.po_items],
            "subassemblies": [r.as_dict() for r in plan.sub_assembly_items],
            "material_plan_rows": [r.as_dict() for r in plan.mr_items],
            "work_orders": work_orders, "reservations": reservations,
            "material_requests": requests, "material_request_rows": mr_items,
            "purchase_orders": purchase_orders, "purchase_order_rows": po_items,
            "purchase_receipts": receipts, "purchase_receipt_rows": pr_items,
            "stock_entries": entries, "stock_ledger_entries": ledger}


def planning_snapshot(company, as_of_date, horizon_days, inputs):
    """Capture a single linked plan plus all stock claims in selected warehouses."""
    frappe.only_for("System Manager")
    if not isinstance(inputs, dict) or not inputs.get("production_plan"):
        raise PlanningError("Select a submitted Production Plan")
    warehouses = inputs.get("warehouses")
    if not isinstance(warehouses, list) or not warehouses or len(warehouses) != len(set(warehouses)):
        raise PlanningError("Provide a nonempty unique list of leaf warehouses")
    if str(as_of_date) != frappe.utils.nowdate():
        raise PlanningError("Linked planning requires today's stock snapshot; historical stock is not reconstructed")
    graph = capture_plan(inputs["production_plan"])
    if graph["plan"]["company"] != company:
        raise PlanningError("Production Plan belongs to another company")
    for name in warehouses:
        wh = frappe.db.get_value("Warehouse", name, ["company", "is_group", "disabled"], as_dict=True)
        if not wh or wh.company != company or wh.is_group or wh.disabled:
            raise PlanningError(f"Warehouse {name} must be an enabled leaf in {company}")
    if len(graph["demand_rows"]) != 1:
        raise PlanningError("Linked planning currently requires exactly one finished-good plan row")
    root = graph["demand_rows"][0]
    boms = snapshot_boms([root["item_code"]], {root["item_code"]: root["bom_no"]}, company)
    items = list(boms)
    bins = frappe.get_all("Bin", filters={"warehouse": ["in", warehouses], "item_code": ["in", items]},
                           fields=["item_code", "warehouse", "actual_qty", "reserved_stock", "reserved_qty",
                                   "reserved_qty_for_production", "reserved_qty_for_production_plan", "reserved_qty_for_sub_contract"],
                           order_by="item_code, warehouse")
    all_sre = frappe.get_all("Stock Reservation Entry", filters={"docstatus": 1, "warehouse": ["in", warehouses],
                                "item_code": ["in", items], "status": ["not in", ["Closed", "Delivered", "Cancelled"]]},
                             fields=["name", "docstatus", "status", "item_code", "warehouse", "voucher_type", "voucher_no",
                                     "voucher_detail_no", "reserved_qty", "delivered_qty", "transferred_qty", "consumed_qty",
                                     "from_voucher_type", "from_voucher_no", "from_voucher_detail_no"], order_by="name")
    item_settings = frappe.get_all("Item", filters={"name": ["in", items]}, fields=["name", "safety_stock", "lead_time_days"], order_by="name")
    return {"as_of_date": str(as_of_date), "horizon_days": horizon_days, "company": company,
            "warehouses": warehouses, "graph": graph, "boms": boms, "bins": bins,
            "active_reservations": all_sre, "item_settings": item_settings}


@frappe.whitelist()
def inspect_plan(plan_name):
    frappe.only_for("System Manager")
    plan = frappe.get_doc("Production Plan", plan_name)
    plan.check_permission("read")
    if plan.docstatus != 1:
        frappe.throw("Only a submitted Production Plan can be inspected.")
    items = frappe.get_all("Production Plan Item", filters={"parent": plan.name},
                           fields=["name", "item_code", "planned_qty", "produced_qty", "ordered_qty", "sales_order", "material_request", "bom_no", "planned_start_date"])
    work_orders = frappe.get_all("Work Order", filters={"production_plan": plan.name},
                                 fields=["name", "docstatus", "status", "production_item", "qty", "produced_qty", "production_plan_item", "production_plan_sub_assembly_item", "sales_order", "material_request"])
    reservations = frappe.get_all("Stock Reservation Entry", filters={"voucher_type": "Production Plan", "voucher_no": plan.name, "docstatus": 1},
                                   fields=["name", "item_code", "warehouse", "reserved_qty", "delivered_qty", "transferred_qty", "consumed_qty", "voucher_detail_no", "status"])
    material_rows = frappe.get_all("Material Request Item", filters={"production_plan": plan.name},
                                    fields=["name", "parent", "item_code", "qty", "ordered_qty", "material_request_plan_item"])
    return {"plan": plan.name, "company": plan.company, "status": plan.status, "demand_rows": items,
            "work_orders": work_orders, "plan_reservations": reservations, "material_request_rows": material_rows,
            "planning_supported": False,
            "reason": "Linked demand, owned reservations and work-order material obligations are not yet reconciled; do not add this plan as an independent demand."}
