"""Who sees, takes and notes a production problem (Feature 008).

Only the native sources close a record: no function here accepts "resolved" from a person. A record
keeps who works on a problem; its quantities are always calculated from the sources when shown.
"""
from contextlib import contextmanager
from contextvars import ContextVar
import json

import frappe
from frappe.utils import now_datetime

from led_planning.adapters import production_sources as sources
from led_planning.engine import production_exceptions as engine
from led_planning.engine import production_readiness as readiness
from led_planning.services import production_replan as replans
from led_planning.services.procurement_proposal import _named_lock

DOCTYPE = "LED Production Exception"
PLANNER, MANAGER, PURCHASING, WAREHOUSE, FLOOR, AUDITOR = ("LED Production Planner", "LED Production Manager", "LED Purchasing Officer",
                                                          "LED Warehouse Officer", "LED Shop Floor Operator", "LED Auditor")
OWNER = {engine.SHORTAGE: PLANNER, engine.LATE: MANAGER, engine.PURCHASE: PURCHASING, engine.OVERLOAD: PLANNER, engine.DEMAND: PLANNER,
         engine.REPLAN: MANAGER, engine.REVIEW: WAREHOUSE}
SHOP = {engine.SHORTAGE, engine.LATE, engine.REVIEW}
SEES = {PLANNER: set(engine.RULES), MANAGER: set(engine.RULES), AUDITOR: set(engine.RULES), PURCHASING: {engine.PURCHASE},
        WAREHOUSE: SHOP | {engine.PURCHASE}, FLOOR: SHOP}
NEXT = {"New": {"In Progress", "Resolved"}, "In Progress": {"Resolved"}, "Resolved": {"New", "In Progress"}}
MAX_HISTORY, NOTE, PAGE = 500, 1000, 25
_intent = ContextVar("led_exception_write_intent", default=None)


class Incomplete(frappe.ValidationError):
    """A source could not be read, so nothing may be closed."""


def loads(value):
    return json.loads(value) if value else []


# Records ---------------------------------------------------------------------

@contextmanager
def _write(doc):
    token = _intent.set((doc, frappe.session.user))
    try:
        yield
    finally:
        _intent.reset(token)


def validate_record(doc):
    if _intent.get() != (doc, frappe.session.user):
        frappe.throw("Exception records change only through the Planning Dashboard.", frappe.PermissionError)
    before = None if doc.is_new() else doc.get_doc_before_save()
    if before and before.state != doc.state and doc.state not in NEXT[before.state]:
        frappe.throw(f"An exception cannot change from {before.state} to {doc.state}.")
    if before and any(before.get(f) != doc.get(f) for f in ("exception_key", "rule", "company", "source_doctype", "source_name", "source_row")):
        frappe.throw("The source of an exception cannot change.")
    if len(loads(doc.history_json)) > MAX_HISTORY:
        frappe.throw("This exception has too many history entries.")


def _save(doc):
    with _write(doc):
        doc.insert(ignore_permissions=True) if doc.is_new() else doc.save(ignore_permissions=True)
    return doc


def _log(doc, action, **detail):
    doc.history_json = json.dumps([*loads(doc.history_json), {"action": action, "user": frappe.session.user, "at": str(now_datetime()), **detail}])


def rules_for(user=None):
    roles, found = set(frappe.get_roles(user or frappe.session.user)), set()
    for role, rules in SEES.items():
        if role in roles:
            found |= rules
    return found


def has_permission(doc, ptype="read", user=None, **kwargs):
    user = user or frappe.session.user
    if ptype not in ("read", "select", "print", "report"):
        return False
    if not doc.get("company"):
        return True
    if user != "Administrator" and doc.rule not in rules_for(user):
        return False
    try:
        return bool(frappe.has_permission("Company", "read", doc=doc.company, user=user)
                    and frappe.has_permission(doc.source_doctype, "read", doc=doc.source_name, user=user))
    except frappe.DoesNotExistError:
        frappe.clear_last_message()
        return False


def query_conditions(user=None):
    """Lists show only the rules of the role. Single records also need the right to read their source."""
    user = user or frappe.session.user
    if user == "Administrator":
        return ""
    rules = rules_for(user)
    if not rules:
        return "1=0"
    return f"`tab{DOCTYPE}`.rule IN ({', '.join(frappe.db.escape(r) for r in sorted(rules))})"


def _lock(company):
    _named_lock({"kind": "production-exception-v1", "company": company}, "Another user is checking this Company. Try again in a moment.")


# Evaluation ------------------------------------------------------------------

def _demand(company):
    """Sales Order rows in a submitted Production Plan, with the planned quantity in stock units."""
    return frappe.db.sql("""SELECT soi.parent AS sales_order, soi.name AS `row`, soi.item_code AS item, soi.stock_uom AS uom, soi.delivery_date,
            soi.stock_qty AS ordered, SUM(ppi.planned_qty) AS planned
        FROM `tabProduction Plan Item` ppi JOIN `tabProduction Plan` pp ON pp.name = ppi.parent
        JOIN `tabSales Order Item` soi ON soi.name = ppi.sales_order_item JOIN `tabSales Order` so ON so.name = soi.parent
        WHERE pp.company = %s AND pp.docstatus = 1 AND pp.status NOT IN ('Closed', 'Cancelled')
          AND so.docstatus = 1 AND so.status NOT IN ('Closed', 'Completed', 'Cancelled')
        GROUP BY soi.name ORDER BY soi.parent, soi.idx""", company, as_dict=True)


def evaluate(company):
    """(problems, readiness rows, snapshot, complete). A failed read is reported, never treated as "no problem"."""
    complete, snapshot, rows, demand, active, stations = True, None, [], [], None, {}
    try:
        snapshot = sources.snapshot(company)
        rows = readiness.evaluate(snapshot)
        stations = {n: sources.station_hours(n) for n in {o["workstation"] for x in snapshot["orders"] for o in x["operations"] if o.get("workstation")}}
        demand = _demand(company)
        if snapshot["replan"]:
            doc = frappe.get_doc(sources.REPLAN, snapshot["replan"])
            active = {"name": doc.name, **replans.follow_up(doc)}
    except Exception:
        frappe.logger("led_planning").exception("Production exceptions could not be evaluated")
        frappe.clear_last_message()
        complete = False
    if snapshot is None or not complete:
        return [], rows if complete else [], snapshot, False
    return engine.find(snapshot, rows, stations, demand, active), rows, snapshot, True


# What a user sees ------------------------------------------------------------

def _readable(problem, visible, orders):
    if problem["source_doctype"] == "Work Order":
        return visible.order(orders[problem["source_name"]])
    return visible.reads(problem["source_doctype"], problem["source_name"])


def _public(problem, visible):
    """Facts of the problem without the names of records that the user may not read."""
    result = {**problem, "orders": [n for n in problem["orders"] if visible.reads("Work Order", n)], "owner_role": OWNER[problem["rule"]]}
    if problem.get("sales_order") and not visible.reads("Sales Order", problem["sales_order"]):
        result.update(sales_order=None, customer_date=None)
    return result


def _records(company, **filters):
    return frappe.get_all(DOCTYPE, filters={"company": company, **filters}, fields=["name", "exception_key", "rule", "source_doctype", "source_name", "state",
        "assigned_to", "times_opened", "first_seen", "last_checked", "closed_at", "modified", "history_json"], order_by="closed_at desc, name desc",
        limit_page_length=0)


def _card(record):
    return {"name": record.name, "state": record.state, "assigned_to": record.assigned_to, "taken_by": record.assigned_to
            and frappe.utils.get_fullname(record.assigned_to), "times_opened": record.times_opened, "first_seen": str(record.first_seen),
            "closed_at": record.closed_at and str(record.closed_at), "modified": str(record.modified),
            "history": [{**{k: e.get(k) for k in ("action", "at", "note")}, "user": frappe.utils.get_fullname(e["user"])} for e in loads(record.history_json)]}


def _actions(problem, record, roles, user):
    responsible = OWNER[problem["rule"]] in roles or MANAGER in roles
    taken = record and record.state == "In Progress" and record.assigned_to
    return {"take": responsible and (not taken or (taken != user and MANAGER in roles)),
            "note": bool(taken and (taken == user or MANAGER in roles))}


def _tiles(rows, snapshot, visible):
    """Decision numbers within the Work Orders that the user may read; None when a role has no access to them."""
    if snapshot is None or not frappe.has_permission("Work Order", "read"):
        return None
    orders = {o["name"]: o for o in snapshot["orders"]}
    seen = [r for r in rows if visible.order(orders[r["name"]])]
    late = [r for r in seen if r["schedule_state"] in (readiness.LATE, readiness.AT_RISK)]
    sales = {orders[r["name"]].get("sales_order") for r in late if orders[r["name"]].get("customer_date") and (
        r["projected_finish"] is None or r["projected_finish"] > readiness.day(orders[r["name"]]["customer_date"]))} - {None}
    return {"can_start": sum(1 for r in seen if r["can_start_now"]),
            "short": sum(1 for r in seen if r["material_state"] in (readiness.AWAITING, readiness.SHORTAGE)), "late": len(late),
            "sales_orders": sum(1 for s in sales if visible.reads("Sales Order", s)) if frappe.has_permission("Sales Order", "read") else None}


def get_view(company, rule=None, resolved=False, page=1):
    frappe.only_for(list(SEES))
    sources.require_company(company)
    allowed, roles, user, page = rules_for(), set(frappe.get_roles()), frappe.session.user, max(1, int(page or 1))
    problems, rows, snapshot, complete = evaluate(company)
    visible = sources.Visible(company)
    last = frappe.db.get_value(DOCTYPE, {"company": company}, "last_checked", order_by="last_checked desc")
    result = {"state": "ready" if complete else "unavailable", "read_at": str(now_datetime()), "last_checked": last and str(last),
              "tiles": _tiles(rows, snapshot, visible) if complete else None, "rules": [r for r in engine.RULES if r in allowed],
              "can_check": bool({PLANNER, MANAGER} & roles), "can_plan": PLANNER in roles, "rows": [], "count": None, "page": page, "page_size": PAGE}
    if resolved:
        found = [r for r in _records(company, state="Resolved") if r.rule in allowed and (not rule or r.rule == rule)
                 and visible.reads(r.source_doctype, r.source_name)]
        live = {p["key"] for p in problems}
        found = [r for r in found if r.exception_key not in live]
        result.update(count=len(found), rows=[{"rule": r.rule, "source_doctype": r.source_doctype, "source_name": r.source_name,
            "owner_role": OWNER[r.rule], "record": _card(r), "actions": {}} for r in found[(page - 1) * PAGE:page * PAGE]])
        return result
    if not complete:
        return result
    orders = {o["name"]: o for o in snapshot["orders"]}
    seen = [p for p in problems if p["rule"] in allowed and _readable(p, visible, orders)]
    records = {r.exception_key: r for r in _records(company)}
    result["by_rule"] = {r: sum(1 for p in seen if p["rule"] == r) for r in result["rules"]}
    seen = [p for p in seen if not rule or p["rule"] == rule]
    for problem in seen[(page - 1) * PAGE:page * PAGE]:
        record = records.get(problem["key"])
        card = _card(record) if record else None
        if card and record.state == "Resolved":  # It came back since the last check.
            card.update(state="New", assigned_to=None, taken_by=None, times_opened=record.times_opened + 1)
        result["rows"].append({**_public(problem, visible), "record": card, "actions": _actions(problem, record, roles, user)})
    result["count"] = len(seen)
    return result


# Actions ---------------------------------------------------------------------

def _new(company, problem, now):
    doc = frappe.new_doc(DOCTYPE)
    doc.update({"company": company, "exception_key": problem["key"], "rule": problem["rule"], "source_doctype": problem["source_doctype"],
        "source_name": problem["source_name"], "source_row": problem["source_row"], "state": "New", "times_opened": 1, "first_seen": now, "last_checked": now})
    _log(doc, "Found")
    return doc


def _reopen(doc, now):
    doc.update({"state": "New", "assigned_to": None, "closed_at": None, "times_opened": doc.times_opened + 1, "last_checked": now})
    _log(doc, "Found again")


def check_now(company):
    """Compare the records with the sources. This is the only way in which an exception closes."""
    frappe.only_for([PLANNER, MANAGER])
    sources.require_company(company)
    _lock(company)
    problems, _, _, complete = evaluate(company)
    if not complete:
        frappe.throw("Not every source could be read. No exception was closed.", Incomplete)
    now, live = now_datetime(), {p["key"]: p for p in problems}
    result = {"found": 0, "reopened": 0, "resolved": 0, "open": len(live)}
    records = {r.exception_key: r for r in _records(company)}
    for key, problem in live.items():
        if key not in records:
            _save(_new(company, problem, now))
            result["found"] += 1
        elif records[key].state == "Resolved":
            doc = frappe.get_doc(DOCTYPE, records[key].name, for_update=True)
            _reopen(doc, now)
            _save(doc)
            result["reopened"] += 1
    for key, record in records.items():
        if key not in live and record.state != "Resolved":
            doc = frappe.get_doc(DOCTYPE, record.name, for_update=True)
            doc.update({"state": "Resolved", "closed_at": now, "last_checked": now})
            _log(doc, "Source confirms it is solved")
            _save(doc)
            result["resolved"] += 1
    still = [r.name for k, r in records.items() if k in live and r.state != "Resolved"]
    if still:  # Only the time of the check; notes of a colleague must not become stale.
        frappe.db.set_value(DOCTYPE, {"name": ["in", still]}, "last_checked", now, update_modified=False)
    return {**result, "checked_at": str(now)}


def take(company, key):
    frappe.only_for(list(SEES))
    sources.require_company(company)
    _lock(company)
    problems, _, snapshot, complete = evaluate(company)
    if not complete:
        frappe.throw("Not every source could be read. Try again.", Incomplete)
    problem, roles, user = next((p for p in problems if p["key"] == key), None), set(frappe.get_roles()), frappe.session.user
    visible = sources.Visible(company)
    if not problem or problem["rule"] not in rules_for() or not _readable(problem, visible, {o["name"]: o for o in snapshot["orders"]}):
        frappe.throw("This problem is no longer open or is not available to you. Reload the list.")
    if not {OWNER[problem["rule"]], MANAGER} & roles:
        frappe.throw("Another role is responsible for this problem.", frappe.PermissionError)
    name, now = frappe.db.get_value(DOCTYPE, {"exception_key": key}, "name"), now_datetime()
    doc = frappe.get_doc(DOCTYPE, name, for_update=True) if name else _new(company, problem, now)
    if doc.state == "Resolved":
        _reopen(doc, now)
    if doc.assigned_to == user:
        return _card(doc)
    if doc.assigned_to and MANAGER not in roles:
        frappe.throw(f"{frappe.utils.get_fullname(doc.assigned_to)} already works on this problem.")
    doc.update({"state": "In Progress", "assigned_to": user})
    _log(doc, "Taken")
    return _card(_save(doc))


def add_note(name, note, modified):
    frappe.only_for(list(SEES))
    if not isinstance(name, str) or not frappe.db.exists(DOCTYPE, name):
        frappe.throw("This exception is not available to you.", frappe.PermissionError)
    doc = frappe.get_doc(DOCTYPE, name, for_update=True)
    if not frappe.has_permission(DOCTYPE, "read", doc=doc):
        frappe.throw("This exception is not available to you.", frappe.PermissionError)
    note = str(note or "").strip()
    if not note or len(note) > NOTE:
        frappe.throw(f"Write a note of 1 to {NOTE} characters.")
    if str(doc.modified) != str(modified):
        frappe.throw("Someone changed this exception. Reload the list before you continue.")
    if doc.state != "In Progress" or (doc.assigned_to != frappe.session.user and MANAGER not in frappe.get_roles()):
        frappe.throw("Take this problem before you add a note.", frappe.PermissionError)
    _log(doc, "Note", note=note)
    return _card(_save(doc))
