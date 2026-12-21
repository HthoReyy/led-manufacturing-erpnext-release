"""Sales Orders as demand history. Nothing else in the plan reads sales."""
from datetime import timedelta

import frappe
from frappe.utils import flt, getdate


def daily_history(company, until, items=None):
    """Daily ordered quantity by delivery day, for orders known on `until`. Missing days count as zero.

    Returns {item: [quantity, ...]}, the first day and the last day. All series cover the same days.
    """
    condition = "and soi.item_code in %(items)s" if items else ""
    rows = frappe.db.sql(f"""
        select soi.item_code, soi.delivery_date as day, sum(soi.stock_qty) as qty
        from `tabSales Order Item` soi join `tabSales Order` so on so.name = soi.parent
        where so.docstatus = 1 and so.company = %(company)s and so.transaction_date <= %(until)s
            and soi.delivery_date <= %(until)s {condition}
        group by soi.item_code, soi.delivery_date""", {"company": company, "until": until, "items": items}, as_dict=True)
    if not rows:
        return {}, None, None
    first, last = min(getdate(r.day) for r in rows), max(getdate(r.day) for r in rows)
    history = {item: [0.0] * ((last - first).days + 1) for item in {r.item_code for r in rows}}
    for row in rows:
        history[row.item_code][(getdate(row.day) - first).days] = flt(row.qty)
    return history, first, last


def sellable_items(company, until):
    """Products with sales in the last year and an active default BOM."""
    history, _, last = daily_history(company, until)
    if not last:
        return []
    return [item for item, series in sorted(history.items()) if sum(series[-365:])
            and frappe.db.get_value("BOM", {"item": item, "is_default": 1, "is_active": 1, "docstatus": 1, "company": company})]


def recent(company, items, until, days):
    """The last days of history for a chart."""
    history, first, last = daily_history(company, until, items)
    if not last:
        return []
    size = min(days, (last - first).days + 1)
    return [{"date": str(last - timedelta(days=size - 1 - i)), **{item: history.get(item, [0.0] * size)[-size:][i] for item in items}}
            for i in range(size)]
