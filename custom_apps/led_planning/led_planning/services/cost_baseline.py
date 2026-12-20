"""Authority and history of the analytical standard cost (Feature 009).

A baseline is a frozen copy of BOM quantities, prices, times, hour rates and allocation rules, each with its source.
It belongs to this app only: it never changes the valuation method, the stock ledger or the general ledger of ERPNext.
"""
from contextlib import contextmanager
from contextvars import ContextVar
import hashlib
import json

import frappe
from frappe.utils import flt, getdate, now_datetime, nowdate

from led_planning.adapters import cost_sources as sources
from led_planning.engine import cost_standard as engine
from led_planning.engine.production_readiness import text
from led_planning.services.procurement_proposal import _named_lock

DOCTYPE = "LED Standard Cost Baseline"
PREPARERS = ("LED Master Data Manager", "Manufacturing Manager")
APPROVERS = ("LED Production Manager", "Manufacturing Manager")
READERS = (*sources.VIEWERS, "LED Master Data Manager")
DECISION = {"state", "approved_by", "approved_at", "decision_note"}
NOTE = 500
_intent = ContextVar("led_cost_baseline_write", default=None)


def plain(value):
    """JSON without loss: a Decimal is written as text."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=lambda v: text(v) if hasattr(v, "as_tuple") else str(v))


def digest(content):
    return hashlib.sha256(content.encode()).hexdigest()


@contextmanager
def _write(doc):
    token = _intent.set((doc, frappe.session.user))
    try:
        yield
    finally:
        _intent.reset(token)


def validate_record(doc):
    if _intent.get() != (doc, frappe.session.user):
        frappe.throw("A cost baseline changes only through its own actions.", frappe.PermissionError)
    if doc.is_new():
        if doc.state != "Draft":
            frappe.throw("A new baseline starts as a Draft.")
        return
    before = doc.get_doc_before_save()
    if before.state != "Draft" or doc.state not in ("Approved", "Discarded"):
        frappe.throw("This baseline is already decided. Prepare a new version.")
    if any(doc.has_value_changed(f.fieldname) for f in doc.meta.fields if f.fieldname not in DECISION and f.fieldtype not in ("Section Break", "Column Break")):
        frappe.throw("The content of a baseline cannot be edited. Prepare a new version.")


def has_permission(doc, ptype="read", user=None, **kwargs):
    if ptype not in ("read", "select", "print", "report"):
        return False
    user = user or frappe.session.user
    return bool(not doc.get("company") or frappe.has_permission("Company", "read", doc=doc.company, user=user)
                and frappe.has_permission("BOM", "read", doc=doc.bom, user=user))


def _note(value, required=None):
    value = str(value or "").strip()
    if required and not value:
        frappe.throw(required)
    if len(value) > NOTE:
        frappe.throw(f"Use at most {NOTE} characters.")
    return value


def _content(company, bom, lot, split, split_source, split_note, overhead):
    tree = sources.bom_tree(bom, company)
    try:
        return engine.build(tree, lot, split, split_source, split_note, overhead, frappe.get_cached_value("Company", company, "default_currency")), tree
    except engine.Unsupported as error:
        frappe.throw(str(error))


def default_bom(company, item):
    return frappe.db.get_value("BOM", {"company": company, "item": item, "is_default": 1, "is_active": 1, "docstatus": 1}, "name")


def hour_components(bom, company):
    """Native cost components of the workstations in a BOM and its sub-assemblies, for the preparation form."""
    frappe.only_for(PREPARERS)
    sources.require_company(company)
    found = {}

    def walk(node):
        for op in node["operations"]:
            for part in op["components"]:
                found.setdefault(part["name"], []).append({"workstation": op["workstation"], "rate": part["rate"]})
        for line in node["lines"]:
            if line["child"]:
                walk(line["child"])
    walk(sources.bom_tree(bom, company))
    return [{"name": name, "stations": sorted({(r["workstation"], flt(r["rate"])) for r in rows})} for name, rows in sorted(found.items())]


def prepare(company, item, bom, lot_size, valid_from, split=None, split_source=None, split_note=None, overhead=None, note=None):
    frappe.only_for(PREPARERS)
    sources.require_company(company)
    for doctype, name in (("Item", item), ("BOM", bom)):
        if not sources.may_read(doctype, name):
            sources.refuse()
    if frappe.db.get_value("BOM", bom, "item") != item:
        frappe.throw("Select a BOM of this product.")
    if not valid_from or getdate(valid_from) < getdate(nowdate()):
        frappe.throw("A baseline cannot start in the past. Earlier comparisons must stay as they were.")
    split_note, note = _note(split_note), _note(note)
    if overhead:
        overhead = {**overhead, "note": _note(overhead.get("note"))}
    content, tree = _content(company, bom, lot_size, split, split_source, split_note, overhead)
    _named_lock({"kind": "cost-baseline-v1", "company": company, "item": item}, "Another user is preparing a baseline of this product. Try again in a moment.")
    stored, parts = plain(content), content["composition"]
    version = (frappe.db.sql(f"SELECT MAX(version) FROM `tab{DOCTYPE}` WHERE company = %s AND item = %s FOR UPDATE", (company, item))[0][0] or 0) + 1
    doc = frappe.get_doc({"doctype": DOCTYPE, "company": company, "item": item, "item_name": tree["item_name"], "bom": bom, "uom": content["uom"],
        "lot_size": lot_size, "currency": content["currency"], "version": version, "state": "Draft", "valid_from": valid_from, "note": note,
        "prepared_by": frappe.session.user, "prepared_at": now_datetime(), "material_cost": parts["material"], "combined_cost": parts["combined"],
        "labour_cost": parts["labour"], "machine_cost": parts["machine"], "overhead_cost": parts["overhead"], "total_cost": content["total"],
        "allocated_cost": content["overhead"]["amount"] if content["overhead"] else 0,
        "has_assumption": int("Assumption" in (content["split_source"], (content["overhead"] or {}).get("source"))),
        "content_json": stored, "content_digest": digest(stored)})
    with _write(doc):
        doc.insert(ignore_permissions=True)
    return doc.name


def _decide(name, modified):
    if not isinstance(name, str) or not sources.may_read(DOCTYPE, name):
        sources.refuse()
    found = frappe.db.get_value(DOCTYPE, name, ["company", "item"], as_dict=True)
    _named_lock({"kind": "cost-baseline-v1", "company": found.company, "item": found.item}, "Another user is deciding on this product. Try again in a moment.")
    doc = frappe.get_doc(DOCTYPE, name, for_update=True)
    if str(doc.modified) != str(modified):
        frappe.throw("Someone changed this baseline. Reload it before you continue.")
    if doc.state != "Draft":
        frappe.throw("This baseline is already decided.")
    return doc


def approve(name, modified, note=None):
    frappe.only_for(APPROVERS)
    doc = _decide(name, modified)
    if doc.prepared_by == frappe.session.user:
        frappe.throw("Another person must approve the baseline that you prepared.", frappe.PermissionError)
    if getdate(doc.valid_from) < getdate(nowdate()):
        frappe.throw("The start date has passed. Prepare a new version.")
    later = frappe.db.sql(f"""SELECT name FROM `tab{DOCTYPE}` WHERE company = %s AND item = %s AND bom = %s AND state = 'Approved' AND valid_from >= %s
        LIMIT 1 FOR UPDATE""", (doc.company, doc.item, doc.bom, doc.valid_from))  # A locking read sees what another approval just saved.
    if later:
        frappe.throw(f"{later[0][0]} already starts on or after this date. Prepare a version with a later start date.")
    stored = load(doc)
    now, _ = _content(doc.company, doc.bom, stored["lot"], stored["split"], stored["split_source"], stored["split_note"], stored["overhead"])
    if plain(now) != doc.content_json:
        frappe.throw("The BOM, a price or an hour rate changed after this baseline was prepared. Prepare it again.")
    doc.update({"state": "Approved", "approved_by": frappe.session.user, "approved_at": now_datetime(), "decision_note": _note(note)})
    with _write(doc):
        doc.save(ignore_permissions=True)
    return doc.name


def discard(name, modified):
    frappe.only_for([*PREPARERS, *APPROVERS])
    doc = _decide(name, modified)
    doc.state = "Discarded"
    with _write(doc):
        doc.save(ignore_permissions=True)
    return doc.name


def load(doc):
    """The frozen content, after proof that nobody changed it outside this service."""
    if digest(doc.content_json) != doc.content_digest:
        frappe.throw(f"The stored content of {doc.name} does not match its fingerprint. It cannot be used.")
    return json.loads(doc.content_json)


def approved(company, item):
    """Approved versions, newest start date first. Each carries no cost until it is opened."""
    if not frappe.db.table_exists(DOCTYPE):
        return []
    return frappe.get_all(DOCTYPE, filters={"company": company, "item": item, "state": "Approved"}, order_by="valid_from desc, version desc",
        fields=["name", "version", "bom", "valid_from", "lot_size", "has_assumption", "approved_by", "approved_at", "prepared_by"])


def choose(versions, bom, start, wanted=None):
    """(baseline, why). The rule never depends on versions that were approved later than the first usable one."""
    if wanted:
        row = next((v for v in versions if v.name == wanted), None)
        if not row:
            frappe.throw("This baseline is not approved for this product.")
        return row, "selected"
    same = [v for v in versions if v.bom == bom]
    if start:
        valid = [v for v in same if getdate(v.valid_from) <= getdate(start)]
        if valid:
            return valid[0], "effective"
    return (same[-1], "first") if same else (None, None)
