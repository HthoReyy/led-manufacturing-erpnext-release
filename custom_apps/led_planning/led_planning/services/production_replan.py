"""Authority, lifecycle and freshness of replanning decisions (Feature 007).

Nothing here creates, changes, submits or cancels a native document. After an approval the
Production Manager edits the Work Orders in ERPNext; this module only reads whether that happened.
"""
from contextlib import contextmanager
from contextvars import ContextVar
import json
import time

import frappe
from frappe.utils import getdate, now_datetime, nowdate

from led_planning.adapters import production_sources as sources
from led_planning.engine import production_readiness as readiness
from led_planning.engine import production_replan as engine
from led_planning.services import decision_guard as guard
from led_planning.services.procurement_proposal import _named_lock

DOCTYPE = sources.REPLAN
PLANNER, MANAGER, AUDITOR = "LED Production Planner", "LED Production Manager", "LED Auditor"
REASONS = ("Demand", "Supply", "Progress", "Priority")
NEXT = {"Draft": {"Pending Approval"}, "Pending Approval": {"Draft", "Approved", "Rejected"}, "Approved": {"Superseded", "Cancelled"}}
AFTER_DRAFT = {"state", "submitted_by", "submitted_at", "decided_by", "decided_at", "decision_reason", "closed_at", "history_json"}
# Sources of a replan that the proven Feature 003 list does not hold. They are locked for this decision only.
EXTRA_TABLES = ("Work Order Item", "Work Order Operation", "Job Card", "Production Plan Item", "Workstation", "Material Request Item")
MAX_HISTORY, NOTE = 200, 500
_intent = ContextVar("led_replan_write_intent", default=None)


class Stale(frappe.ValidationError):
    """A source changed; nothing was saved."""


def loads(value, default):
    return json.loads(value) if value else default


def dumps(value):
    return json.dumps(value, separators=(",", ":"), default=str)


# Records and rights ----------------------------------------------------------

@contextmanager
def _write(doc):
    token = _intent.set((doc, frappe.session.user))
    try:
        yield
    finally:
        _intent.reset(token)


def validate_record(doc):
    if _intent.get() != (doc, frappe.session.user):
        frappe.throw("Replanning decisions change only through Production Control.", frappe.PermissionError)
    if len(loads(doc.history_json, [])) > MAX_HISTORY:
        frappe.throw("This plan has too many history entries. Prepare a new plan.")
    if doc.is_new():
        if doc.state != "Draft":
            frappe.throw("A new plan starts as a Draft.")
        return
    before = doc.get_doc_before_save()
    if before.state != doc.state and doc.state not in NEXT.get(before.state, ()):
        frappe.throw(f"A plan cannot change from {before.state} to {doc.state}.")
    if before.state != "Draft" and any(doc.has_value_changed(f.fieldname) for f in doc.meta.fields
            if f.fieldname not in AFTER_DRAFT and f.fieldtype not in ("Section Break", "Column Break")):
        frappe.throw("A submitted plan cannot be edited. Withdraw it first.")


def _save(doc):
    # Only this narrow record is written, after the action's own role, scope and state checks.
    with _write(doc):
        doc.insert(ignore_permissions=True) if doc.is_new() else doc.save(ignore_permissions=True)
    return doc


def _log(doc, action, **detail):
    history = loads(doc.history_json, [])
    history.append({"action": action, "user": frappe.session.user, "at": str(now_datetime()), "state": doc.state, **detail})
    doc.history_json = dumps(history)


def has_permission(doc, ptype="read", user=None, **kwargs):
    user = user or frappe.session.user
    if ptype not in ("read", "select", "print", "report"):
        return False
    if doc.get("state") == "Draft" and user != "Administrator" and not {PLANNER, AUDITOR}.intersection(frappe.get_roles(user)):
        return False
    return bool(not doc.get("company") or frappe.has_permission("Company", "read", doc=doc.company, user=user))


def query_conditions(user=None):
    user = user or frappe.session.user
    if user == "Administrator" or {PLANNER, AUDITOR}.intersection(frappe.get_roles(user)):
        return ""
    return f"`tab{DOCTYPE}`.state != 'Draft'"


def _open(name, modified=None, *, lock=False):
    """Load a readable plan. A missing and a forbidden record look the same."""
    if not isinstance(name, str) or not frappe.db.exists(DOCTYPE, name):
        frappe.throw("This plan is not available to you.", frappe.PermissionError)
    doc = frappe.get_doc(DOCTYPE, name, for_update=lock)
    if not frappe.has_permission(DOCTYPE, "read", doc=doc):
        frappe.throw("This plan is not available to you.", frappe.PermissionError)
    if modified is not None and str(doc.modified) != str(modified):
        frappe.throw("Someone changed this plan. Reload it before you continue.", Stale)
    return doc


def _expect(doc, *states):
    if doc.state not in states:
        frappe.throw(f"This action is not possible while the plan is {doc.state}.")


def _note(value, message):
    value = str(value or "").strip()
    if not value:
        frappe.throw(message)
    if len(value) > NOTE:
        frappe.throw(f"Use at most {NOTE} characters.")
    return value


def _lock(company, seconds=15):
    _named_lock({"kind": "production-replan-v1", "company": company},
                "Another user is deciding on a plan of this Company. Try again in a moment.", seconds)


# Calculation -----------------------------------------------------------------

def _complete_scope(snapshot):
    """A plan made from part of the orders would be wrong, so a restricted user gets no plan."""
    visible = sources.Visible(snapshot["company"])
    if any(not visible.order(o) for o in snapshot["orders"]):
        frappe.throw("You may not read every open Work Order of this Company, so a plan would be incomplete.", frappe.PermissionError)


def _hours(snapshot, station):
    if not isinstance(station, str) or not frappe.has_permission("Workstation", "read", doc=station):
        frappe.throw("Select a workstation that you may read.", frappe.PermissionError)
    found = sources.station_hours(station)
    if not found or found[1] != 1:
        frappe.throw("Select a workstation with daily hours, capacity 1 and no holiday list.")
    if frappe.db.sql("""SELECT name FROM `tabJob Card` WHERE workstation=%s AND company!=%s AND docstatus=0
            AND status NOT IN ('Completed', 'Cancelled') LIMIT 1""", (station, snapshot["company"])):
        frappe.throw("Another Company has open work at this workstation. Its load cannot be shown here.")
    return found[0]


def _calculate(company, station, sequence=None):
    snapshot = sources.snapshot(company)
    _complete_scope(snapshot)
    hours = _hours(snapshot, station)
    try:
        result = engine.calculate(snapshot, station, hours, sequence)
    except ValueError as error:
        frappe.throw(str(error), Stale)
    return snapshot, result, engine.source_facts(snapshot, station, hours)


def _digest(facts):
    return frappe.utils.sha256_hash(dumps(sorted(facts.items())))


def stations(snapshot):
    """Workstations with capacity 1 that open orders use, the busiest first."""
    load = {}
    for order in snapshot["orders"]:
        for step in order["operations"]:
            if step.get("workstation"):
                load[step["workstation"]] = load.get(step["workstation"], 0) + readiness.open_minutes(order, step)
    found = [n for n in load if (sources.station_hours(n) or (0, 0))[1] == 1 and frappe.has_permission("Workstation", "read", doc=n)]
    return sorted(found, key=lambda n: (-load[n], n))


def _public(snapshot, result, facts):
    return {**result, "as_of": snapshot["as_of"], "read_at": str(now_datetime()), "digest": _digest(facts)}


def preview(company, station, sequence=None):
    """Calculate without saving."""
    frappe.only_for(PLANNER)
    sources.require_company(company)
    return {"workstation": station, **_public(*_calculate(company, station, sequence))}


def get_plan(company, station=None):
    """The starting point of the planning view: the current order of work and the saved plans."""
    frappe.only_for([PLANNER, MANAGER, AUDITOR])
    sources.require_company(company)
    plans = frappe.get_list(DOCTYPE, filters={"company": company, "state": ["in", ["Draft", "Pending Approval", "Approved"]]},
        fields=["name", "state", "workstation", "planning_date", "reason_type", "orders_moved", "submitted_by", "modified"],
        order_by="creation desc", limit_page_length=20)
    result = {"plans": plans, "stations": [], "workstation": None, "plan": None,
              "can_plan": PLANNER in frappe.get_roles(), "can_decide": MANAGER in frappe.get_roles()}
    if result["can_plan"]:
        found = stations(sources.snapshot(company))
        result["stations"], result["workstation"] = found, station if station in found else (found or [None])[0]
        if result["workstation"]:
            result["plan"] = preview(company, result["workstation"])
    return result


# Planner ---------------------------------------------------------------------

def _apply(doc, result, facts, sequence):
    doc.update({"planning_date": nowdate(), "source_digest": _digest(facts), "source_json": dumps(facts), "sequence_json": dumps(sequence),
        "result_json": dumps(result), "orders_moved": sum(1 for r in result["rows"] if r["rank"] != r["old_rank"]),
        **{f"{k}_{side}": result[side][k] for side in ("before", "after") for k in ("late_orders", "late_days", "short_lines", "unscheduled")}})


def save_draft(company, station, sequence, reason_type, reason, digest, name=None, modified=None):
    frappe.only_for(PLANNER)
    sources.require_company(company)
    if reason_type not in REASONS:
        frappe.throw("Choose why the plan changes.")
    reason = _note(reason, "Explain why the plan changes.")
    if not isinstance(sequence, list) or not sequence:
        frappe.throw("There is no Work Order to plan.")
    _, result, facts = _calculate(company, station, sequence)
    if _digest(facts) != digest:
        frappe.throw("Stock, supply, orders or progress changed. Calculate the plan again.", Stale)
    if name:
        doc = _open(name, modified, lock=True)
        _expect(doc, "Draft")
        if doc.owner != frappe.session.user or doc.company != company:
            frappe.throw("Only the planner who prepared this Draft may change it.", frappe.PermissionError)
    else:
        doc = frappe.new_doc(DOCTYPE)
        doc.update({"company": company, "state": "Draft"})
    doc.update({"workstation": station, "reason_type": reason_type, "reason": reason})
    _apply(doc, result, facts, sequence)
    _log(doc, "Saved")
    return view(_save(doc).name)


def _changes(doc):
    """Named sources that differ from the saved plan, read now."""
    snapshot = sources.snapshot(doc.company)
    _complete_scope(snapshot)
    current = engine.source_facts(snapshot, doc.workstation, _hours(snapshot, doc.workstation))
    return engine.changes(loads(doc.source_json, {}), current)


def _require_current(doc):
    changed = _changes(doc)
    if changed:
        more = f" and {len(changed) - 5} more" if len(changed) > 5 else ""
        frappe.throw(f"These sources changed since the calculation: {', '.join(changed[:5])}{more}. Nothing was saved. "
                     "Calculate the plan again.", Stale)


def submit(name, modified):
    frappe.only_for(PLANNER)
    doc = _open(name, lock=True)
    if doc.state == "Pending Approval" and doc.submitted_by == frappe.session.user:
        return view(doc.name)  # The same submission again.
    _expect(doc, "Draft")
    if str(doc.modified) != str(modified):
        frappe.throw("Someone changed this plan. Reload it before you continue.", Stale)
    if doc.owner != frappe.session.user:
        frappe.throw("Only the planner who prepared this Draft may submit it.", frappe.PermissionError)
    _require_current(doc)
    doc.update({"state": "Pending Approval", "submitted_by": frappe.session.user, "submitted_at": now_datetime()})
    _log(doc, "Submitted")
    return view(_save(doc).name)


def withdraw(name, modified):
    frappe.only_for(PLANNER)
    doc = _open(name, modified, lock=True)
    if doc.state != "Pending Approval":
        frappe.throw("This plan was already decided or withdrawn.")
    if doc.submitted_by != frappe.session.user:
        frappe.throw("Only the planner who submitted this plan may withdraw it.", frappe.PermissionError)
    doc.update({"state": "Draft", "submitted_by": None, "submitted_at": None})
    _log(doc, "Withdrawn")
    return view(_save(doc).name)


# Manager ---------------------------------------------------------------------

def _involved(doc):
    return {doc.owner, doc.submitted_by, *(e["user"] for e in loads(doc.history_json, []) if e["action"] in ("Saved", "Submitted"))}


def _repeated(doc, decision):
    return doc.state == decision and doc.decided_by == frappe.session.user


def _finish(doc, decision, reason):
    now = now_datetime()
    if decision == "Approved":
        for other in frappe.db.sql(f"SELECT name FROM `tab{DOCTYPE}` WHERE company=%s AND state='Approved' ORDER BY name FOR UPDATE", doc.company):
            old = frappe.get_doc(DOCTYPE, other[0], for_update=True)
            old.update({"state": "Superseded", "closed_at": now})
            _log(old, "Superseded", by=doc.name)
            _save(old)
    doc.update({"state": decision, "decided_by": frappe.session.user, "decided_at": now, "decision_reason": reason or None})
    _log(doc, decision)
    _save(doc)


def decide(name, decision, modified, reason=None):
    frappe.only_for(MANAGER)
    if decision not in ("Approved", "Rejected"):
        frappe.throw("Choose Approve or Reject.")
    doc = _open(name)
    if _repeated(doc, decision):
        return view(name)  # The same decision again: one decision, one history entry.
    reason = _note(reason, "Enter a reason for the rejection.") if decision == "Rejected" else str(reason or "").strip()[:NOTE]
    if frappe.session.user in _involved(doc):
        frappe.throw("You prepared or submitted this plan. Another manager must decide.", frappe.PermissionError)
    _expect(doc, "Pending Approval")
    if decision == "Rejected":
        _lock(doc.company)
        doc = _open(name, modified, lock=True)
        _expect(doc, "Pending Approval")
        _finish(doc, decision, reason)
        return view(name)
    if str(doc.planning_date) != nowdate():
        frappe.throw("This plan was calculated on another day. Ask the planner to calculate it again.", Stale)
    _require_current(doc)  # Quick refusal. It stops no other user and decides nothing.
    timing = _approve(doc, modified, reason)
    return {**view(name), "timing": timing}


def _approve(doc, modified, reason):
    """Decide on sources that nobody can change until this transaction ends."""
    begun = time.monotonic()

    def rows():
        for doctype in EXTRA_TABLES:
            frappe.db.sql(f"SELECT name FROM `tab{doctype}` FORCE INDEX (PRIMARY) ORDER BY name FOR UPDATE NOWAIT")
        frappe.db.sql(f"SELECT name FROM `tab{DOCTYPE}` WHERE company=%s ORDER BY name FOR UPDATE NOWAIT", doc.company)
    proof = guard.protect(doc.company, lambda remaining: _lock(doc.company, remaining()), rows)
    held = proof.metrics["hold_started"]
    try:
        current = _open(doc.name, modified, lock=True)
        _expect(current, "Pending Approval")
        with guard.reading(proof):
            _still_authorized(current)
            _require_current(current)
        _finish(current, "Approved", reason)
        frappe.db.commit()  # Release every other user at once; the answer is read afterwards.
    except BaseException:
        frappe.db.rollback()
        raise
    return {"waited_seconds": round(held - begun, 3), "held_seconds": round(time.monotonic() - held, 3),
            "rows_held": proof.metrics.get("rows_scanned")}


def _still_authorized(doc):
    """The approver's role and scope as committed now, not as at the start of the request."""
    user = frappe.session.user
    if not (frappe.db.get_value("User", user, "enabled") and frappe.db.exists("Has Role", {"parent": user, "parenttype": "User", "role": MANAGER})):
        raise frappe.PermissionError
    frappe.local.role_permissions = {}
    if not frappe.has_permission(DOCTYPE, "read", doc=doc):
        raise frappe.PermissionError


def cancel(name, modified, reason):
    frappe.only_for(MANAGER)
    reason = _note(reason, "Enter a reason for the cancellation.")
    doc = _open(name)
    _lock(doc.company)
    doc = _open(name, modified, lock=True)
    _expect(doc, "Approved")
    doc.update({"state": "Cancelled", "closed_at": now_datetime()})
    _log(doc, "Cancelled", note=reason)
    return view(_save(doc).name)


# Reading ---------------------------------------------------------------------

def follow_up(doc):
    """Execution, derived from the native Work Orders. Nothing is stored."""
    rows = loads(doc.result_json, {}).get("rows", [])
    names = [r["name"] for r in rows]
    native = {o.name: o for o in frappe.get_all("Work Order", filters={"name": ["in", names]}, fields=["name", "docstatus", "status",
        "produced_qty", "planned_start_date as planned_start", "planned_end_date as planned_end"], limit_page_length=0)} if names else {}
    moved = set(frappe.get_all("Work Order Item", filters={"parent": ["in", names], "transferred_qty": [">", 0]}, pluck="parent")) if names else set()
    for order in native.values():
        order["started"] = order.status == "In Process" or bool(order.produced_qty) or order.name in moved
    return engine.follow_up(rows, native)


def view(name):
    doc = _open(name)
    result, roles, user = loads(doc.result_json, {}), frappe.get_roles(), frappe.session.user
    visible = sources.Visible(doc.company)
    hidden = any(not visible.reads("Work Order", r["name"]) for r in result.get("rows", []))
    if hidden:
        frappe.throw("You may not read every Work Order of this plan.", frappe.PermissionError)
    result["affected"] = [r for r in result.get("affected", []) if visible.reads("Work Order", r["name"])]
    result["unchanged"] = [r for r in result.get("unchanged", []) if visible.reads("Work Order", r["name"])]
    return {"name": doc.name, "company": doc.company, "workstation": doc.workstation, "state": doc.state, "planning_date": str(doc.planning_date),
        "is_today": getdate(doc.planning_date) == getdate(nowdate()), "reason_type": doc.reason_type, "reason": doc.reason,
        "submitted_by": doc.submitted_by, "decided_by": doc.decided_by, "decided_at": doc.decided_at and str(doc.decided_at),
        "decision_reason": doc.decision_reason, "modified": str(doc.modified), "result": result,
        "history": [{k: e.get(k) for k in ("action", "user", "at", "note")} for e in loads(doc.history_json, [])],
        "progress": {**follow_up(doc), "read_at": str(now_datetime())} if doc.state == "Approved" else None,
        "actions": {"edit": doc.state == "Draft" and doc.owner == user and PLANNER in roles,
                    "submit": doc.state == "Draft" and doc.owner == user and PLANNER in roles,
                    "withdraw": doc.state == "Pending Approval" and doc.submitted_by == user and PLANNER in roles,
                    "decide": doc.state == "Pending Approval" and MANAGER in roles and user not in _involved(doc),
                    "cancel": doc.state == "Approved" and MANAGER in roles}}
