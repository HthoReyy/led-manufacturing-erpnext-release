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
MAX_RECEIPTS = 50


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
    return {"order": order, "entries": entries, "cards": cards, "ledger": ledger, "operations": operations, "cancelled": gone, "repost": _reposts(ledger, ids),
            "others": _others(order, ledger)}


def _others(order, ledger):
    """How many other Work Orders moved the same materials through the production store of this order."""
    items = sorted({r.item for r in ledger if r.warehouse == order.wip_warehouse})
    return frappe.db.sql("""SELECT COUNT(DISTINCT e.work_order) FROM `tabStock Ledger Entry` l JOIN `tabStock Entry` e ON e.name = l.voucher_no
        WHERE l.voucher_type = 'Stock Entry' AND l.is_cancelled = 0 AND l.warehouse = %s AND l.item_code IN %s AND e.work_order != %s""",
        (order.wip_warehouse, items, order.name))[0][0] if items else 0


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


def work_inside(facts, items):
    """{item: {unit, orders}}: the operation cost inside one unit of each sub-assembly that this order used.

    An item is None when the stock ledger does not prove which Work Orders made it, or when the user may not read them.
    """
    found, used = {}, {r.detail for e in facts["entries"] if e.purpose in ("Manufacture", "Material Consumption for Manufacture") for r in e.rows if not r.is_finished}
    for item in items:
        rows, orders = [r for r in facts["ledger"] if r.item == item and r.detail in used and flt(r.qty) < 0], set()
        stores, unit = {r.warehouse for r in rows}, None
        if len(stores) == 1:
            first, until = frappe.db.sql("SELECT MIN(posting_datetime), MAX(posting_datetime) FROM `tabStock Ledger Entry` WHERE voucher_type = 'Stock Entry' AND voucher_no IN %s", (sorted({r.voucher for r in rows}),))[0]
            unit = _unit_work(facts["order"].company, item, stores.pop(), first, until, -sum(flt(r.qty) for r in rows), orders)
        found[item] = None if unit is None else {"unit": unit, "orders": sorted(orders)}
    return found


def _unit_work(company, item, warehouse, first, until, taken, orders, path=()):
    """Work in one unit that left this store between two times, following every receipt back to the Manufacture entry that made it."""
    if (item, warehouse) in path or not may_read("Warehouse", warehouse):
        return None
    # Stock that came in before the store was last empty cannot be in this use.
    empty = frappe.db.sql("""SELECT MAX(posting_datetime) FROM `tabStock Ledger Entry` WHERE item_code = %s AND warehouse = %s AND is_cancelled = 0
        AND qty_after_transaction = 0 AND posting_datetime < %s""", (item, warehouse, first))[0][0]
    receipts = frappe.get_all("Stock Ledger Entry", filters=[["item_code", "=", item], ["warehouse", "=", warehouse], ["is_cancelled", "=", 0], ["actual_qty", ">", 0],
        ["posting_datetime", "<=", until], *([["posting_datetime", ">", empty]] if empty else [])], fields=["voucher_type", "voucher_no", "voucher_detail_no as detail", "actual_qty as qty", "posting_datetime as at"],
        limit_page_length=MAX_RECEIPTS + 1)
    layers = []
    for row in receipts if len(receipts) <= MAX_RECEIPTS else []:
        unit = _receipt_work(company, item, row, orders, (*path, (item, warehouse))) if row.voucher_type == "Stock Entry" else None
        if unit is None:
            return None
        layers.append((flt(row.qty), unit))
    if not layers:
        return None
    total = sum(qty for qty, _ in layers)
    # Different costs in one store can be assigned only when everything that came in also went to this use.
    if max(unit for _, unit in layers) - min(unit for _, unit in layers) > 1e-6 and abs(total - taken) > 1e-6:
        return None
    return sum(qty * unit for qty, unit in layers) / total


def _receipt_work(company, item, row, orders, path):
    entry = frappe.db.get_value("Stock Entry", row.voucher_no, ["purpose", "work_order"], as_dict=True)
    lines = frappe.get_all("Stock Entry Detail", filters={"parent": row.voucher_no}, fields=["name", "item_code as item", "s_warehouse", "t_warehouse", "transfer_qty as qty",
        "is_finished_item as finished"])
    line = next((x for x in lines if x.name == row.detail), None)
    if not line or not may_read("Stock Entry", row.voucher_no):
        return None
    if line.s_warehouse:
        return _unit_work(company, item, line.s_warehouse, row.at, row.at, flt(line.qty), orders, path)
    if entry.purpose != "Manufacture" or not line.finished or not may_read("Work Order", entry.work_order) or any(x.t_warehouse and x.name != line.name for x in lines):
        return None
    work = flt(frappe.db.sql("""SELECT SUM(base_amount) FROM `tabLanded Cost Taxes and Charges` WHERE parenttype = 'Stock Entry' AND parent = %s AND has_operating_cost = 1
        AND IFNULL(has_corrective_cost, 0) = 0""", row.voucher_no)[0][0])
    if not work and frappe.db.exists("Work Order Operation", {"parent": entry.work_order}):
        return None  # ERPNext added no cost for work that was planned: unknown, not zero
    orders.add(entry.work_order)
    for used in lines:  # A sub-assembly inside this sub-assembly brings its own work.
        if used.s_warehouse and frappe.db.exists("BOM", {"item": used.item, "company": company, "docstatus": 1}):
            unit = _unit_work(company, used.item, used.s_warehouse, row.at, row.at, flt(used.qty), orders, path)
            if unit is None:
                return None
            work += unit * flt(used.qty)
    return work / flt(line.qty)
