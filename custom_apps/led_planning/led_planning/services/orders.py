"""Draft Purchase Orders and Work Orders from an approved plan. People review and submit them in ERPNext."""
import frappe
from frappe import _
from frappe.utils import flt, get_datetime, getdate

from led_planning.services import links


def _locked(name):
    """The approved plan, held so that two people cannot create the same document twice.

    The rows are read with the lock too. A plain read shows them as they were at the first read of this request, which may be
    before another person created the orders. MariaDB from 11.6 refuses that lock instead (error 1020) and asks for a new
    transaction. Nothing is written before this point, so beginning again loses nothing.
    """
    for _attempt in range(3):
        try:
            plan = frappe.get_doc("LED Plan", name, for_update=True)
            break
        except frappe.QueryDeadlockError:
            frappe.db.rollback()
    else:
        frappe.throw(_("Somebody else has just changed this plan or created its orders. Refresh the page."))
    plan.check_permission("read")
    plan.check_running()
    return plan


def _live(doctype, name):
    """The order still exists and is not cancelled, also when it was created a moment ago by another person."""
    return bool(name) and frappe.db.get_value(doctype, name, "docstatus", for_update=True) in (0, 1)


def create_purchase_orders(name):
    """One draft per supplier and order date, for the rows without a live Purchase Order."""
    plan = _locked(name)
    groups = {}
    for row in plan.materials:
        if not row.supplier or not flt(row.order_qty) or _live("Purchase Order", row.purchase_order):
            continue
        groups.setdefault((str(row.order_date), row.supplier), []).append(row)
    created = []
    for (order_date, supplier), rows in sorted(groups.items()):
        order = frappe.new_doc("Purchase Order")
        order.update({"company": plan.company, "supplier": supplier, "transaction_date": order_date, "schedule_date": min(r.receipt_date for r in rows),
                      "set_warehouse": plan.material_warehouse, "ignore_pricing_rule": 1})
        lines = [order.append("items", {"item_code": r.item_code, "qty": r.order_qty, "uom": r.uom, "conversion_factor": 1, "rate": r.rate,
                                        "schedule_date": r.receipt_date, "warehouse": plan.material_warehouse}) for r in rows]
        order.set_missing_values()
        for line, row in zip(lines, rows):
            # The list price and the price break of the plan. ERPNext keeps ignore_pricing_rule only for buyers with the permission for it;
            # for the others it applies the Pricing Rule of the break again, which arrives at the same rate.
            listed, rate = max(flt(row.list_rate), flt(row.rate)), flt(row.rate)
            line.update({"price_list_rate": listed, "rate": rate, "discount_percentage": (1 - rate / listed) * 100 if listed else 0,
                         "discount_amount": listed - rate})
        order.insert()
        for line, row in zip(lines, rows):
            row.db_set({"purchase_order": order.name, "purchase_order_item": line.name, "replaced_orders": links.replaced(row, row.purchase_order)}, update_modified=False)
        created.append(order.name)
    return created


def create_work_orders(name, until=None):
    """One draft per lot, up to a production start date when given."""
    plan = _locked(name)
    boms = {row.item_code: row.bom_no for row in plan.items}
    created = []
    for lot in plan.lots:
        if (until and getdate(lot.start_date) > getdate(until)) or _live("Work Order", lot.work_order):
            continue
        order = frappe.new_doc("Work Order")
        order.update({"company": plan.company, "production_item": lot.item_code, "bom_no": boms[lot.item_code], "qty": lot.qty, "use_multi_level_bom": 1,
            "skip_transfer": 1, "source_warehouse": plan.material_warehouse, "wip_warehouse": plan.wip_warehouse, "fg_warehouse": plan.fg_warehouse,
            "planned_start_date": get_datetime(f"{lot.start_date} 08:00:00"), "planned_end_date": get_datetime(f"{lot.expected_finish or lot.end_date} 17:00:00"),
            "expected_delivery_date": lot.sale_date, "additional_operating_cost": flt(lot.overtime_cost), "description": f"{plan.plan_name} · {lot.lot}"})
        order.set_work_order_operations()
        order.insert()
        lot.db_set({"work_order": order.name, "replaced_orders": links.replaced(lot, lot.work_order)}, update_modified=False)
        created.append(order.name)
    return created
