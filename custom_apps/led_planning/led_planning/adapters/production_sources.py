"""One set-based read of the native facts behind production readiness. Nothing is written.

The snapshot holds every open Work Order of the Company, so that the allocation is right. It is
internal: a caller checks the Company first and returns only records that its user may read.
"""
from collections import defaultdict
import json

import frappe
from frappe.utils import add_days, getdate, nowdate

from led_planning.engine import production_readiness as engine

CLOSED = ("Completed", "Closed", "Cancelled")
MAX_ORDERS = 500
REPLAN = "LED Production Replan"


def require_company(company):
    if not isinstance(company, str) or not company:
        frappe.throw("Select a Company.")
    frappe.has_permission("Company", ptype="read", doc=company, throw=True)


def _by(rows, key):
    found = defaultdict(list)
    for row in rows:
        found[row[key]].append(row)
    return found


def _children(doctype, names, fields, parent="parent", **filters):
    return _by(frappe.get_all(doctype, filters={parent: ["in", names], **filters}, fields=[parent, *fields],
                              order_by="idx" if parent == "parent" else "name", limit_page_length=0), parent) if names else {}


def active_replan(company):
    """The one approved priority of a Company, or None before Feature 007 is installed."""
    if not frappe.db.table_exists(REPLAN):
        return None
    rows = frappe.get_all(REPLAN, filters={"company": company, "state": "Approved"}, fields=["name", "workstation", "sequence_json"],
                          order_by="decided_at desc, name desc", limit_page_length=1)
    return rows[0] if rows else None


def _entries(names):
    entries = frappe.get_all("Stock Entry", filters={"work_order": ["in", names], "docstatus": 1},
                             fields=["name", "work_order", "purpose", "is_return"], order_by="name", limit_page_length=0) if names else []
    ids = [e.name for e in entries]
    rows = _children("Stock Entry Detail", ids, ["name", "item_code as item", "transfer_qty as qty", "s_warehouse as source",
                                                "t_warehouse as target", "is_finished_item"])
    ledger = _by(frappe.get_all("Stock Ledger Entry", filters={"voucher_type": "Stock Entry", "voucher_no": ["in", ids], "is_cancelled": 0},
                 fields=["voucher_no", "voucher_detail_no", "warehouse", "actual_qty"], limit_page_length=0), "voucher_no") if ids else {}
    found = defaultdict(lambda: ([], []))
    for entry in entries:
        found[entry.work_order][0].append({**entry, "rows": rows.get(entry.name, [])})
        found[entry.work_order][1].extend(ledger.get(entry.name, []))
    return found


def _receipts(company, items):
    """Open rows of submitted Purchase Orders in stock units."""
    return frappe.db.sql("""SELECT po.name, poi.name AS `row`, poi.item_code AS item, poi.warehouse, poi.schedule_date AS date,
            (poi.qty - poi.received_qty) * IFNULL(NULLIF(poi.conversion_factor, 0), 1) AS qty,
            COALESCE(NULLIF(poi.production_plan, ''), NULLIF(mri.production_plan, '')) AS plan
        FROM `tabPurchase Order Item` poi JOIN `tabPurchase Order` po ON po.name = poi.parent
        LEFT JOIN `tabMaterial Request Item` mri ON mri.name = poi.material_request_item
        WHERE po.company = %s AND po.docstatus = 1 AND po.status NOT IN ('Closed', 'On Hold', 'Completed', 'Delivered', 'Cancelled')
          AND IFNULL(po.is_subcontracted, 0) = 0 AND IFNULL(poi.delivered_by_supplier, 0) = 0
          AND poi.qty > poi.received_qty AND poi.item_code IN %s
        ORDER BY poi.schedule_date, po.name, poi.idx""", (company, items), as_dict=True) if items else []


def _customer_dates(orders):
    """Delivery date of the Sales Order row behind each Work Order."""
    sales = {o.sales_order for o in orders if o.sales_order}
    if not sales:
        return {}
    rows = frappe.get_all("Sales Order Item", filters={"parent": ["in", sales], "docstatus": 1},
                          fields=["name", "parent", "item_code", "delivery_date"], limit_page_length=0)
    head = dict(frappe.get_all("Sales Order", filters={"name": ["in", sales], "docstatus": 1},
                               fields=["name", "delivery_date"], as_list=True, limit_page_length=0))
    exact, found = {r.name: r for r in rows}, {}
    for order in orders:
        if not order.sales_order:
            continue
        row = exact.get(order.sales_order_item)
        dates = [row.delivery_date] if row and row.delivery_date else [
            r.delivery_date for r in rows if r.parent == order.sales_order and r.item_code == order.item and r.delivery_date]
        found[order.name] = min(dates) if dates else head.get(order.sales_order)
    return found


def snapshot(company, as_of=None):
    """Everything that the allocation, the replan and the exception rules read."""
    orders = frappe.get_all("Work Order", filters={"company": company, "docstatus": ["<", 2], "status": ["not in", CLOSED]},
        fields=["name", "docstatus", "status", "production_item as item", "item_name", "qty", "produced_qty as produced",
                "process_loss_qty as process_loss", "disassembled_qty as disassembled", "stock_uom as uom", "production_plan as plan",
                "sales_order", "sales_order_item", "planned_start_date as planned_start", "planned_end_date as planned_end",
                "wip_warehouse", "fg_warehouse as finished_warehouse", "bom_no"],
        order_by="name", limit_page_length=MAX_ORDERS + 1)
    if len(orders) > MAX_ORDERS:
        frappe.throw(f"This Company has more than {MAX_ORDERS} open Work Orders. Close finished orders before you continue.")
    names = [o.name for o in orders]
    materials = _children("Work Order Item", names, ["name as row", "item_code as item", "source_warehouse as warehouse",
        "required_qty as required", "transferred_qty as transferred", "consumed_qty as consumed", "returned_qty as returned", "stock_uom as uom"])
    operations = _children("Work Order Operation", names, ["name", "operation", "workstation", "status", "time_in_mins as minutes",
        "completed_qty as completed", "planned_start_time as start", "planned_end_time as end"])
    cards = _children("Job Card", names, ["name", "operation", "operation_id", "workstation", "status", "docstatus", "for_quantity as qty",
        "total_completed_qty as completed", "expected_start_date as expected_start", "time_required as minutes",
        "total_time_in_mins as recorded"], parent="work_order", docstatus=["<", 2])
    moves, dates = _entries(names), _customer_dates(orders)
    for order in orders:
        order.update(materials=materials.get(order.name, []), operations=operations.get(order.name, []), cards=cards.get(order.name, []),
                     entries=moves[order.name][0], ledger=moves[order.name][1], customer_date=dates.get(order.name))
    pairs = {(m["item"], m["warehouse"]) for o in orders for m in o.materials if m["warehouse"]}
    items, warehouses = sorted({p[0] for p in pairs}), sorted({p[1] for p in pairs})
    stock, reservations = {}, []
    if pairs:
        for row in frappe.get_all("Bin", filters={"item_code": ["in", items], "warehouse": ["in", warehouses]}, fields=["item_code",
                "warehouse", "actual_qty", "reserved_qty", "reserved_qty_for_sub_contract"], limit_page_length=0):
            stock[row.item_code, row.warehouse] = {"actual": row.actual_qty, "sales": row.reserved_qty, "subcontract": row.reserved_qty_for_sub_contract}
        for row in frappe.get_all("Stock Reservation Entry", filters={"docstatus": 1, "item_code": ["in", items], "warehouse": ["in", warehouses],
                "status": ["not in", ["Closed", "Delivered", "Cancelled"]]}, fields=["item_code", "warehouse", "voucher_type", "voucher_no",
                "voucher_detail_no", "reserved_qty", "delivered_qty", "transferred_qty", "consumed_qty"], limit_page_length=0):
            reservations.append({"item": row.item_code, "warehouse": row.warehouse, "voucher_type": row.voucher_type,
                "voucher_no": row.voucher_no, "voucher_row": row.voucher_detail_no, "qty": engine.number(row.reserved_qty)
                - engine.number(row.delivered_qty) - engine.number(row.transferred_qty) - engine.number(row.consumed_qty)})
    replan = active_replan(company)
    return {"company": company, "as_of": str(getdate(as_of or nowdate())), "orders": orders, "stock": stock, "reservations": reservations,
            "receipts": _receipts(company, items), "replan": replan.name if replan else None,
            "priority": json.loads(replan.sequence_json) if replan else []}


def station_hours(name):
    """(hours per day, capacity) of a Workstation, or None when its calendar is not supported."""
    row = frappe.db.get_value("Workstation", name, ["total_working_hours", "production_capacity", "holiday_list", "disabled"], as_dict=True)
    if not row or row.disabled or row.holiday_list or not row.total_working_hours or not row.production_capacity:
        return None
    return engine.number(row.total_working_hours), engine.number(row.production_capacity)


# What a user may see ---------------------------------------------------------

class Visible:
    """Per-request answers to "may this user read this record?"; a hidden name is never returned."""

    def __init__(self, company):
        self.company, self.known, self._orders = company, {}, None

    @property
    def orders(self):
        if self._orders is None:
            allowed = frappe.has_permission("Work Order", "read")
            self._orders = set(frappe.get_list("Work Order", filters={"company": self.company, "docstatus": ["<", 2]}, pluck="name",
                                               limit_page_length=0)) if allowed else set()
        return self._orders

    def reads(self, doctype, name):
        if not name:
            return False
        if doctype == "Work Order":
            return name in self.orders
        if (doctype, name) not in self.known:
            try:
                self.known[doctype, name] = bool(frappe.has_permission(doctype, "read", doc=name))
            except frappe.DoesNotExistError:
                frappe.clear_last_message()
                self.known[doctype, name] = False
        return self.known[doctype, name]

    def order(self, order):
        """A Work Order is listed only when all its warehouses are readable."""
        places = {m["warehouse"] for m in order["materials"]} | {order.get("wip_warehouse"), order.get("finished_warehouse")}
        return self.reads("Work Order", order["name"]) and all(self.reads("Warehouse", w) for w in places if w)


def next_day(value):
    return str(add_days(getdate(value), 1))
