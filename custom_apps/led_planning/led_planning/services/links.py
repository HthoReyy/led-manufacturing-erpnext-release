"""Keep the plan's links right while people delete, cancel or amend its Purchase Orders and Work Orders in ERPNext."""
import frappe

ROWS = {"Purchase Order": ("LED Plan Material", "purchase_order"), "Work Order": ("LED Plan Lot", "work_order")}


def on_trash(doc, method=None):
    """A deleted draft leaves the plan, so the plan can create it again."""
    table, field = ROWS[doc.doctype]
    empty = {field: None, **({"purchase_order_item": None} if field == "purchase_order" else {})}
    frappe.db.set_value(table, {field: doc.name}, empty, update_modified=False)


def on_cancel(doc, method=None):
    """An approved plan does not stop the cancellation of an order."""
    doc.ignore_linked_doctypes = (*(doc.get("ignore_linked_doctypes") or ()), "LED Plan")


def after_insert(doc, method=None):
    """An amended order takes the place of the cancelled one."""
    if not doc.get("amended_from"):
        return
    table, field = ROWS[doc.doctype]
    if field == "purchase_order":
        for row in frappe.get_all(table, {field: doc.amended_from}, ["name", "item_code", "receipt_date"]):
            same = [line for line in doc.items if line.item_code == row.item_code]
            line = next((x for x in same if str(x.schedule_date) == str(row.receipt_date)), same[0] if same else None)
            frappe.db.set_value(table, row.name, {field: doc.name, "purchase_order_item": line.name if line else None}, update_modified=False)
    else:
        frappe.db.set_value(table, {field: doc.amended_from}, field, doc.name, update_modified=False)
