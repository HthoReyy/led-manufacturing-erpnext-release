"""Set-based native reads behind the production cost view. Nothing is written and nothing is locked.

One request is one REPEATABLE READ transaction, so every figure belongs to the same moment. A caller may
see a total only when its user may read every record behind it: `open_order` refuses otherwise.
"""
import frappe
from frappe.utils import flt, getdate, nowdate

from led_planning.adapters.production_sources import _by, _children, require_company

VIEWERS = ("System Manager", "Manufacturing Manager", "LED Production Manager", "LED Auditor")
HIDDEN = "This production cost is not available to you."
MAX_ENTRIES = 200


def may_read(doctype, name):
    try:
        return bool(name) and bool(frappe.has_permission(doctype, "read", doc=name))
    except frappe.DoesNotExistError:
        frappe.clear_last_message()
        return False


def refuse(*_):
    """A missing and a forbidden record look the same, and no figure is returned."""
    frappe.throw(HIDDEN, frappe.PermissionError)


# Standard --------------------------------------------------------------------

def _price(item, price_list, currency, uom, rate):
    """Where the rate of the BOM comes from: the general price of the list today, else the supplier price that equals it, else the newest one."""
    rows = frappe.get_all("Item Price", filters={"item_code": item, "price_list": price_list, "buying": 1, "currency": currency, "valid_from": ["<=", nowdate()]},
                          fields=["name", "price_list_rate as rate", "valid_from", "valid_upto", "modified", "supplier", "uom"], order_by="valid_from desc, modified desc, name")
    today = getdate(nowdate())
    rows = [row for row in rows if row.uom in (None, "", uom) and not (row.valid_upto and getdate(row.valid_upto) < today)]
    row = next((r for r in rows if not r.supplier), None) or next((r for r in rows if flt(r.rate, 6) == flt(rate, 6)), None) or (rows[0] if rows else None)
    return {"name": row.name, "rate": row.rate, "valid_from": str(row.valid_from), "modified": str(row.modified), "list": price_list, "supplier": row.supplier} if row else None


def components(workstation):
    return [{"name": r.operating_component, "rate": r.operating_cost} for r in frappe.get_all("Workstation Cost", filters={"parent": workstation,
            "parenttype": "Workstation"}, fields=["operating_component", "operating_cost"], order_by="idx") if flt(r.operating_cost)] if workstation else []


def bom_tree(name, company, depth=0):
    """The BOM with every sub-assembly BOM, in stock units and Company currency. A BOM that cannot be read stops the request."""
    if depth > 15 or not may_read("BOM", name):
        refuse()
    bom = frappe.get_doc("BOM", name)
    if bom.company != company or bom.docstatus != 1:
        frappe.throw(f"BOM {name} is not a submitted BOM of this Company.")
    currency = frappe.get_cached_value("Company", company, "default_currency")
    unsupported = []
    if bom.get("secondary_items"):
        unsupported.append("it has by-products or scrap; their share of the cost is not supported.")
    if bom.get("track_semi_finished_goods") or bom.get("fg_based_operating_cost"):
        unsupported.append("its operating cost is not based on operation time.")
    if any(row.set_cost_based_on_bom_qty for row in bom.operations):
        unsupported.append("an operation is costed by BOM quantity instead of time.")
    if any(row.get("is_phantom_item") or not row.is_stock_item for row in bom.items):
        unsupported.append("it has a phantom or non-stock item.")
    by_batch = set(frappe.get_all("Operation", filters={"name": ["in", [row.operation for row in bom.operations] or [""]],
                                                        "create_job_card_based_on_batch_size": 1}, pluck="name"))
    lines = []
    for row in bom.items:
        listed = bom.rm_cost_as_per == "Price List" and not row.bom_no
        rate = flt(row.base_amount) / flt(row.stock_qty) if flt(row.stock_qty) else 0
        lines.append({"item": row.item_code, "item_name": row.item_name, "qty": row.stock_qty, "uom": row.stock_uom,
            "rate": rate, "price": _price(row.item_code, bom.buying_price_list, currency, row.stock_uom, rate) if listed else None,
            "child": bom_tree(row.bom_no, company, depth + 1) if row.bom_no and not row.do_not_explode else None})
    return {"bom": bom.name, "item": bom.item, "item_name": bom.item_name, "uom": bom.uom, "quantity": bom.quantity, "modified": bom.modified,
        "loss_pct": bom.process_loss_percentage, "price_rule": bom.rm_cost_as_per, "price_list": bom.buying_price_list, "unsupported": unsupported, "lines": lines,
        "operations": [{"row": row.name, "operation": row.operation, "workstation": row.workstation, "minutes": row.time_in_mins, "rate": row.base_hour_rate,
                        "fixed": row.fixed_time, "batch": row.batch_size if row.operation in by_batch else 0, "components": components(row.workstation)}
                       for row in bom.operations] if bom.with_operations else []}


# Work Order ------------------------------------------------------------------

ORDER = ["name", "company", "docstatus", "status", "production_item as item", "item_name", "stock_uom as uom", "qty", "produced_qty as produced",
         "process_loss_qty as process_loss", "disassembled_qty as disassembled", "bom_no as bom", "use_multi_level_bom as multi_level", "wip_warehouse",
         "fg_warehouse", "source_warehouse", "sales_order", "planned_start_date", "actual_start_date", "actual_end_date", "planned_operating_cost",
         "actual_operating_cost", "track_semi_finished_goods"]


def open_order(name):
    """The facts of one submitted Work Order, when the user may read every record that they come from."""
    order = frappe.db.get_value("Work Order", name, ORDER, as_dict=True) if isinstance(name, str) and name else None
    if not order or not may_read("Work Order", order.name):
        refuse()
    require_company(order.company)
    if order.docstatus != 1:
        frappe.throw("Only a submitted Work Order has a production cost.")
    if order.track_semi_finished_goods:
        frappe.throw("Orders that track semi-finished goods by operation are not supported yet.")
    entries = frappe.get_all("Stock Entry", filters={"work_order": order.name, "docstatus": 1}, order_by="posting_date, posting_time, name",
        fields=["name", "purpose", "is_return", "posting_date", "posting_time", "fg_completed_qty", "total_additional_costs"], limit_page_length=MAX_ENTRIES + 1)
    if len(entries) > MAX_ENTRIES:
        frappe.throw(f"This Work Order has more than {MAX_ENTRIES} stock entries. Its cost cannot be explained on one page.")
    cards = frappe.get_all("Job Card", filters={"work_order": order.name, "docstatus": ["<", 2]}, order_by="sequence_id, name", limit_page_length=0,
        fields=["name", "operation", "operation_id", "workstation", "docstatus", "status", "total_time_in_mins as minutes", "hour_rate as rate",
                "total_completed_qty as completed", "is_corrective_job_card as corrective"])
    ids = [e.name for e in entries]
    rows = _children("Stock Entry Detail", ids, ["name as detail", "item_code as item", "item_name", "stock_uom as uom", "transfer_qty as qty", "s_warehouse",
        "t_warehouse", "is_finished_item as is_finished", "secondary_item_type as secondary", "landed_cost_voucher_amount as landed"])
    places = {order.wip_warehouse, order.fg_warehouse, order.source_warehouse, *(w for e in ids for r in rows.get(e, []) for w in (r.s_warehouse, r.t_warehouse))}
    required = frappe.get_all("Work Order Item", filters={"parent": order.name}, fields=["item_code", "source_warehouse"], limit_page_length=0)
    places |= {r.source_warehouse for r in required}
    needed = [("BOM", order.bom), *(("Warehouse", w) for w in places if w), *(("Stock Entry", e) for e in ids), *(("Job Card", c.name) for c in cards)]
    if not all(may_read(doctype, record) for doctype, record in needed):
        refuse()
    extra = _by(frappe.get_all("Landed Cost Taxes and Charges", filters={"parenttype": "Stock Entry", "parent": ["in", ids]}, order_by="parent, idx", limit_page_length=0,
        fields=["parent", "base_amount as amount", "operation_id as operation", "operating_component as component", "has_operating_cost as operating",
                "has_corrective_cost as corrective", "description"]), "parent") if ids else {}
    ledger = frappe.get_all("Stock Ledger Entry", filters={"voucher_type": "Stock Entry", "voucher_no": ["in", ids], "is_cancelled": 0}, limit_page_length=0,
        fields=["voucher_no as voucher", "voucher_detail_no as detail", "item_code as item", "warehouse", "actual_qty as qty", "stock_value_difference as value"]) if ids else []
    for entry in entries:
        entry.update(rows=rows.get(entry.name, []), additional=extra.get(entry.name, []))
    operations = frappe.get_all("Work Order Operation", filters={"parent": order.name}, order_by="idx", limit_page_length=0, fields=["name", "operation", "workstation",
        "bom", "time_in_mins as planned_minutes", "hour_rate as rate", "completed_qty as completed", "output_qty as output"])
    makers = dict(frappe.get_all("BOM", filters={"name": ["in", [o.bom for o in operations if o.bom] or [""]]}, fields=["name", "item"], as_list=True))
    for op in operations:
        op.item = makers.get(op.bom) or order.item
    gone = sum(frappe.db.count(d, {"work_order": order.name, "docstatus": 2}) for d in ("Stock Entry", "Job Card"))
    return {"order": order, "entries": entries, "cards": cards, "ledger": ledger, "operations": operations, "cancelled": gone, "repost": _reposts(ledger, ids)}


def _reposts(ledger, ids):
    """Waiting revaluations that can still change a figure of this order."""
    pairs = sorted({(r.item, r.warehouse) for r in ledger})
    if not pairs:
        return 0
    last = frappe.db.sql("SELECT MAX(posting_date) FROM `tabStock Entry` WHERE name IN %s", (ids,))[0][0]
    return frappe.db.sql("""SELECT COUNT(*) FROM `tabRepost Item Valuation` r WHERE r.docstatus = 1 AND r.status IN ('Queued', 'In Progress') AND r.posting_date <= %(last)s
        AND ((r.item_code, r.warehouse) IN %(pairs)s OR EXISTS (SELECT 1 FROM `tabStock Ledger Entry` s
             WHERE s.voucher_type = r.voucher_type AND s.voucher_no = r.voucher_no AND (s.item_code, s.warehouse) IN %(pairs)s))""", {"last": last, "pairs": pairs})[0][0]


# References ------------------------------------------------------------------

def price_references(company, items):
    """Last order price and last receipt value of each material. They do not prove which receipt an order used."""
    found = {item: {} for item in items}
    if not items:
        return found
    for key, parent, child, field in (("ordered", "Purchase Order", "Purchase Order Item", "c.base_net_rate / IFNULL(NULLIF(c.conversion_factor, 0), 1)"),
                                      ("received", "Purchase Receipt", "Purchase Receipt Item", "c.valuation_rate")):
        if not frappe.has_permission(parent, "read"):
            continue
        date = "p.transaction_date" if key == "ordered" else "p.posting_date"
        rows = frappe.db.sql(f"""SELECT item, name, rate, date FROM (SELECT c.item_code AS item, p.name, {field} AS rate, {date} AS date,
                ROW_NUMBER() OVER (PARTITION BY c.item_code ORDER BY {date} DESC, p.creation DESC, c.idx) AS place
            FROM `tab{child}` c JOIN `tab{parent}` p ON p.name = c.parent WHERE p.docstatus = 1 AND p.company = %s AND c.item_code IN %s {'AND p.is_return = 0' if key == 'received' else ''}) x
            WHERE place = 1""", (company, items), as_dict=True)
        for row in rows:
            if may_read(parent, row.name):
                found[row.item][key] = {"doctype": parent, "name": row.name, "rate": row.rate, "date": str(row.date)}
    return found


def maker_references(company, items):
    """The last orders that made each sub-assembly. Their material is inside the stock value of the sub-assembly."""
    found = {}
    for item in items:
        rows = frappe.db.sql("""SELECT e.work_order, e.name AS entry, s.actual_qty AS qty, s.stock_value_difference AS value FROM `tabStock Entry` e
            JOIN `tabStock Entry Detail` d ON d.parent = e.name AND d.is_finished_item = 1 JOIN `tabStock Ledger Entry` s ON s.voucher_no = e.name
             AND s.voucher_detail_no = d.name AND s.is_cancelled = 0 AND s.actual_qty > 0
            WHERE e.docstatus = 1 AND e.purpose = 'Manufacture' AND e.company = %s AND d.item_code = %s ORDER BY e.posting_date DESC, e.posting_time DESC LIMIT 3""",
            (company, item), as_dict=True)
        found[item] = [{"work_order": r.work_order, "entry": r.entry, "qty": r.qty, "rate": flt(r.value) / flt(r.qty)} for r in rows
                       if r.work_order and may_read("Work Order", r.work_order) and may_read("Stock Entry", r.entry)]
    return found
