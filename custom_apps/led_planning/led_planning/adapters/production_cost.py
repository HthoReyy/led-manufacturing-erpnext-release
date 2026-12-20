"""Endpoints of the Production Cost page and of the cost baseline. The page only reads; every rule lives on the server."""
from datetime import date, datetime, timedelta
from decimal import Decimal

import frappe
from frappe.utils import cint, getdate, now_datetime, nowdate

from led_planning.adapters import cost_sources as sources
from led_planning.engine import cost_standard, production_cost as engine
from led_planning.engine.production_readiness import number, text
from led_planning.services import cost_baseline as service

PAGE = 20


def show(value):
    """Figures leave the server as text with at most six decimals; a missing figure stays null."""
    if isinstance(value, dict):
        return {k: show(v) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [show(v) for v in value]
    if isinstance(value, Decimal | float):
        return text(round(number(value), 6))
    return str(value) if isinstance(value, date | datetime | timedelta) else value


def _scope(company, item):
    frappe.only_for(sources.VIEWERS)
    if not all(isinstance(v, str) for v in (company, item)) or not sources.may_read("Company", company) or not sources.may_read("Item", item):
        sources.refuse()


def _standard(company, item, versions, bom, start, wanted):
    """The chosen approved baseline, or a provisional calculation from the BOM of today that is never compared."""
    row, why = service.choose(versions, bom, start, wanted)
    if row:
        doc = frappe.get_doc(service.DOCTYPE, row.name)
        if not sources.may_read(service.DOCTYPE, doc.name):
            sources.refuse()
        return service.load(doc), {**row, "why": why, "approved": True}
    bom = bom or service.default_bom(company, item)
    if not bom:
        return None, {"approved": False, "reason": "This product has no default BOM."}
    try:
        tree = sources.bom_tree(bom, company)
        content = cost_standard.build(tree, frappe.db.get_value("BOM", bom, "quantity"), currency=frappe.get_cached_value("Company", company, "default_currency"))
    except cost_standard.Unsupported as error:
        return None, {"approved": False, "reason": str(error)}
    return content, {"approved": False, "bom": bom, "valid_from": nowdate()}


def _known(versions, bom, start):
    return [{"name": v.name, "version": v.version, "bom": v.bom, "valid_from": str(v.valid_from), "has_assumption": bool(v.has_assumption),
             "same_bom": not bom or v.bom == bom, "after_start": bool(start and getdate(v.valid_from) > getdate(start))} for v in versions]


@frappe.whitelist(methods=["GET"])
def get_standard(company, item, baseline=None):
    """What one product should cost, without a Work Order."""
    _scope(company, item)
    versions = service.approved(company, item)
    content, source = _standard(company, item, versions, service.default_bom(company, item) if not baseline else None, nowdate(), baseline)
    return {"company": company, "item": item, "item_name": frappe.db.get_value("Item", item, "item_name"), "read_at": str(now_datetime()),
            "currency": frappe.get_cached_value("Company", company, "default_currency"), "baseline": show(source), "baselines": _known(versions, None, None),
            "standard": show(content)}


@frappe.whitelist(methods=["GET"])
def get_orders(company, item, page=1):
    """Submitted Work Orders of one product that the user may read. Quantities only; a cost needs `get_cost`."""
    _scope(company, item)
    page = max(1, cint(page))
    rows = frappe.get_list("Work Order", filters={"company": company, "production_item": item, "docstatus": 1}, order_by="creation desc",
        fields=["name", "status", "qty", "produced_qty as produced", "stock_uom as uom", "planned_start_date", "actual_end_date"],
        limit_start=(page - 1) * PAGE, limit_page_length=PAGE + 1)
    return {"rows": show(rows[:PAGE]), "more": len(rows) > PAGE}


@frappe.whitelist(methods=["GET"])
def get_cost(work_order, baseline=None):
    """Recorded cost of one Work Order, next to the standard. Refused as a whole when a source is not readable."""
    frappe.only_for(sources.VIEWERS)
    facts = sources.open_order(work_order)
    order = facts["order"]
    start = order.actual_start_date or order.planned_start_date
    versions = service.approved(order.company, order.item)
    content, source = _standard(order.company, order.item, versions, order.bom, start, baseline or None)
    if source["approved"] and not order.multi_level:
        facts["inside"] = sources.work_inside(facts, [row["item"] for row in content["direct"] if row["bom"]])
    result = engine.evaluate(facts, content if source["approved"] else None)
    issues = result["issues"]
    if source["approved"]:
        if source["bom"] != order.bom:
            issues.append({"code": "other_bom", "level": "warning", "bom": order.bom})
        if start and getdate(source["valid_from"]) > getdate(start):
            issues.append({"code": "later_baseline", "level": "warning", "start": getdate(start), "valid_from": source["valid_from"]})
        for warning in content["warnings"]:
            issues.append({**warning, "level": "info"})
    items = [m["item"] for m in result["comparison"]["materials"]] if result["comparison"] else sorted({r.item for r in facts["ledger"]} - {order.item})
    made = frappe.get_all("BOM", filters={"item": ["in", items or [""]], "docstatus": 1, "company": order.company}, pluck="item", distinct=True)
    head = {k: order[k] for k in ("name", "company", "item", "item_name", "uom", "status", "qty", "produced", "process_loss", "bom", "sales_order",
                                  "planned_start_date", "actual_start_date", "actual_end_date")}
    head["sales_order"] = order.sales_order if sources.may_read("Sales Order", order.sales_order) else None
    return show({"order": {**head, "multi_level": bool(order.multi_level)}, "read_at": now_datetime(), "currency": frappe.get_cached_value("Company", order.company, "default_currency"),
        "baseline": source, "baselines": _known(versions, order.bom, start), "standard": content, **result, "documents": _documents(facts),
        "prices": sources.price_references(order.company, [i for i in items if i not in made]), "makers": {item: found["orders"] if found else None for item, found in facts.get("inside", {}).items()}})


def _documents(facts):
    """Which native document proves which figure."""
    order, book = facts["order"], {}
    for row in facts["ledger"]:
        into = book.setdefault(row.voucher, {"in": Decimal(0), "out": Decimal(0)})
        into["in" if number(row.value) > 0 else "out"] += abs(number(row.value))
    rows = [{"doctype": "BOM", "name": order.bom, "proves": "standard", "value": None},
            {"doctype": "Work Order", "name": order.name, "proves": "quantity", "value": None}]
    for entry in facts["entries"]:
        value, kind = book.get(entry.name, {"in": None, "out": None}), {engine.TRANSFER: "returned" if entry.is_return else "issued", engine.MAKE: "made",
                                                                     engine.USE: "used", engine.UNDO: "undone"}.get(entry.purpose, "other")
        rows.append({"doctype": "Stock Entry", "name": entry.name, "proves": kind, "date": entry.posting_date, "qty": entry.fg_completed_qty,
                     "value_in": value["in"], "value_out": value["out"], "added": sum((number(a.amount) for a in entry.additional), Decimal(0))})
    for card in facts["cards"]:
        rows.append({"doctype": "Job Card", "name": card.name, "proves": "time" if card.docstatus == 1 else "draft_time", "operation": card.operation,
                     "qty": card.completed, "minutes": card.minutes, "rate": card.rate, "value": number(card.minutes) * number(card.rate) / 60})
    return rows


# Baseline actions: used by the form of the baseline, never by the page ---------

def _dict(value):
    try:
        value = frappe.parse_json(value) if isinstance(value, str) and value else value
    except ValueError:
        value = False
    if value in (None, "", {}):
        return None
    if not isinstance(value, dict) or len(value) > 20:
        frappe.throw("Enter valid values.")
    return value


@frappe.whitelist(methods=["GET"])
def get_components(company, item, bom=None):
    frappe.only_for(service.PREPARERS)
    sources.require_company(company)
    bom = bom or service.default_bom(company, item)
    if not bom:
        frappe.throw("This product has no default BOM.")
    return {"bom": bom, "lot": text(number(frappe.db.get_value("BOM", bom, "quantity"))), "components": service.hour_components(bom, company)}


@frappe.whitelist(methods=["POST"])
def prepare_baseline(company, item, bom, lot_size, valid_from, split=None, split_source=None, split_note=None, overhead=None, note=None):
    split = _dict(split)
    if split and any(not isinstance(rule, dict) for rule in split.values()):
        frappe.throw("Enter valid values.")
    return service.prepare(company, item, bom, lot_size, valid_from, split, split_source or None, split_note, _dict(overhead), note)


@frappe.whitelist(methods=["GET"])
def get_baseline(name):
    """Readable content of one baseline for its form."""
    frappe.only_for(service.READERS)
    if not isinstance(name, str) or not sources.may_read(service.DOCTYPE, name):
        sources.refuse()
    return show(service.load(frappe.get_doc(service.DOCTYPE, name)))


@frappe.whitelist(methods=["POST"])
def approve_baseline(name, modified, note=None):
    return service.approve(name, modified, note)


@frappe.whitelist(methods=["POST"])
def discard_baseline(name, modified):
    return service.discard(name, modified)
