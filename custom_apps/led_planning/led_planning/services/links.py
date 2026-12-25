"""Keep the plan's links right while people delete, cancel or amend its Purchase Orders and Work Orders in ERPNext."""
import frappe
from frappe import _

ROWS = {"Purchase Order": ("LED Plan Material", "purchase_order"), "Work Order": ("LED Plan Lot", "work_order")}


def on_trash(doc, method=None):
    """A deleted draft leaves the plan, so the plan can create it again."""
    table, field = ROWS[doc.doctype]
    empty = {field: None, **({"purchase_order_item": None} if field == "purchase_order" else {})}
    frappe.db.set_value(table, {field: doc.name}, empty, update_modified=False)


def on_cancel(doc, method=None):
    """An approved plan does not stop the cancellation of an order."""
    doc.ignore_linked_doctypes = (*(doc.get("ignore_linked_doctypes") or ()), "LED Plan")


def replaced(row, name):
    """The cancelled orders a plan row had before, one per line, with this one added."""
    names = [*(row.replaced_orders or "").split("\n"), name or ""]
    return "\n".join(dict.fromkeys(filter(None, names)))


def after_insert(doc, method=None):
    """An amended order takes the place of the cancelled one, unless the plan already has another live order for the same need (FR-008)."""
    old = doc.get("amended_from")
    if not old:
        return
    table, field = ROWS[doc.doctype]
    fields = ["name", "parent", "docstatus", "replaced_orders", field, *(("item_code", "receipt_date") if field == "purchase_order" else ())]
    rows = [row for row in frappe.get_all(table, or_filters={field: old, "replaced_orders": ["like", f"%{old}%"]}, fields=fields)
            if old in (row[field], *(row.replaced_orders or "").split("\n"))]
    for row in rows:
        if row.docstatus == 2:
            frappe.throw(_("Plan {0} is cancelled, so {1} cannot be amended. Create the order from the amended plan.").format(row.parent, old))
        if row[field] != old and frappe.db.get_value(doc.doctype, row[field], "docstatus") in (0, 1):
            frappe.throw(_("Plan {0} already has {1} in place of {2}. Delete {1} first, or keep it and do not amend {2}.").format(row.parent, row[field], old))
    for row in rows:
        values = {field: doc.name, "replaced_orders": replaced(row, old)}
        if field == "purchase_order":
            same = [line for line in doc.items if line.item_code == row.item_code]
            line = next((x for x in same if str(x.schedule_date) == str(row.receipt_date)), same[0] if same else None)
            values["purchase_order_item"] = line.name if line else None
        frappe.db.set_value(table, row.name, values, update_modified=False)
