"""Cost of every lot: frozen standard, projection before production, and ERPNext records after it."""
import json
from collections import defaultdict

import frappe
from frappe.utils import flt

from led_planning.engine import costing
from led_planning.services import control
from led_planning.services import plan as planning

ALERT = 5  # Percent above the standard that needs attention.


def _planned_rates(plan):
    """Average planned purchase price of each material."""
    amount, quantity = defaultdict(float), defaultdict(float)
    for row in plan.materials:
        amount[row.item_code] += flt(row.amount)
        quantity[row.item_code] += flt(row.order_qty)
    return {item: amount[item] / quantity[item] for item in amount if quantity[item]}


def _entries(work_orders):
    """Per Work Order, from its submitted Manufacture entries: lost units, operating cost, and other added costs such as overtime.

    ERPNext adds the operating cost of the Job Cards as a row marked "has operating cost". Every other row of Additional Costs,
    such as the overtime of the Work Order or one a person adds when the order was already submitted, counts as overtime (FR-019).
    """
    result = defaultdict(lambda: {"lost": 0.0, "operation": 0.0, "extra": 0.0})
    if work_orders:
        for row in frappe.db.sql("""select work_order, sum(process_loss_qty) as lost from `tabStock Entry`
                where docstatus = 1 and purpose = 'Manufacture' and work_order in %(orders)s group by work_order""", {"orders": work_orders}, as_dict=True):
            result[row.work_order]["lost"] = flt(row.lost)
        for row in frappe.db.sql("""select se.work_order, c.has_operating_cost, sum(c.amount) as amount
                from `tabLanded Cost Taxes and Charges` c join `tabStock Entry` se on se.name = c.parent and c.parenttype = 'Stock Entry'
                where se.docstatus = 1 and se.purpose = 'Manufacture' and se.work_order in %(orders)s
                group by se.work_order, c.has_operating_cost""", {"orders": work_orders}, as_dict=True):
            result[row.work_order]["operation" if row.has_operating_cost else "extra"] += flt(row.amount)
    return result


def _consumed(work_orders):
    """Quantity and value of the materials in submitted Manufacture entries, per Work Order."""
    result = defaultdict(lambda: defaultdict(lambda: [0.0, 0.0]))
    if work_orders:
        for row in frappe.db.sql("""
                select se.work_order, d.item_code, sum(d.transfer_qty) as qty, sum(d.basic_amount) as amount
                from `tabStock Entry Detail` d join `tabStock Entry` se on se.name = d.parent
                where se.docstatus = 1 and se.purpose = 'Manufacture' and d.is_finished_item = 0 and ifnull(d.s_warehouse, '') != ''
                    and se.work_order in %(orders)s group by se.work_order, d.item_code""", {"orders": work_orders}, as_dict=True):
            entry = result[row.work_order][row.item_code]
            entry[0] += flt(row.qty)
            entry[1] += flt(row.amount)
    return result


def lots(plan):
    """Every lot against its standard. A lot counts as recorded once ERPNext holds finished units."""
    details = {row.item_code: (json.loads(row.standard_detail), flt(row.std_operation)) for row in plan.items}
    planned = _planned_rates(plan)
    names = [lot.work_order for lot in plan.lots if lot.work_order]
    orders = {o.name: o for o in frappe.get_all("Work Order", {"name": ["in", names], "docstatus": 1},
        ["name", "qty", "produced_qty", "status"])} if names else {}
    recorded = [name for name, order in orders.items() if flt(order.produced_qty)]
    consumed, entries = _consumed(recorded), _entries(recorded)
    overtime = {row["lot"].split("/")[-1]: row["overtime_cost"] for row in control.Shop(plan).run()[0]["lots"]} if plan.docstatus == 1 else {}
    result = []
    for lot in plan.lots:
        detail, operation = details[lot.item_code]
        base = {item: tuple(pair) for item, pair in detail["materials"].items()}
        order = orders.get(lot.work_order)
        made = flt(order.produced_qty) if order else 0
        missing = 0.0
        if made:
            used = {item: (qty, amount / qty if qty else 0) for item, (qty, amount) in consumed[order.name].items()}
            entry = entries[order.name]
            found = costing.explain(made, base, used, operation, entry["operation"], entry["extra"], entry["lost"])
            if order.status in planning.FINISHED:
                missing = max(0.0, flt(lot.overtime_cost) - entry["extra"])
        else:
            used = {item: (qty * flt(lot.qty), planned.get(item, rate)) for item, (qty, rate) in base.items()}
            found = costing.explain(flt(lot.qty), base, used, operation, operation * flt(lot.qty), overtime.get(lot.lot, 0))
        quantity = made or flt(lot.qty)
        main = max(found["causes"], key=lambda k: abs(found["causes"][k]))
        result.append({"lot": lot.lot, "item_code": lot.item_code, "work_order": lot.work_order, "end_date": lot.end_date, "recorded": bool(made), "complete": bool(made and (made >= flt(order.qty) or order.status in planning.FINISHED)),
            "qty": quantity, "unit_standard": found["standard"] / quantity, "unit_actual": found["actual"] / quantity, "alert": (found["percent"] or 0) >= ALERT,
            "main_cause": main if abs(found["causes"][main]) >= 1 else None, "overtime_missing": round(missing) if missing >= 1 else 0, **found})
    return result
