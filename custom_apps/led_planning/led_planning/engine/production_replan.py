"""Pure, bounded replanning of submitted Work Orders that have not started.

One sequence decides both the shared material and one principal workstation. The same snapshot and the
same functions produce the plan "if the current order is kept" and the proposal. Nothing is optimized,
and no native document is changed: the result is a comparison for a person to decide on.
"""
from datetime import timedelta
from decimal import Decimal
import hashlib
import json

from led_planning.engine import production_readiness as readiness
from led_planning.engine.capacity_schedule import compare
from led_planning.engine.production_readiness import ZERO, day, number, remaining, started, text

MAX_ORDERS = 100
DONE = {"Updated", "Started", "Closed", "No date to apply"}


def _at(order, station):
    return [o for o in order["operations"] if o.get("workstation") == station]


def _worked(order):
    return any(number(c.get("recorded")) or number(c.get("completed")) or c.get("docstatus") == 1
               or c.get("status") == "Work In Progress" for c in order["cards"])


def fixed_reason(order, station, review=None):
    """Why an order keeps its place, or None when this feature may move it."""
    if order["docstatus"] != 1:
        return "Draft: submit this Work Order first."
    if order["status"] == "Stopped":
        return "This Work Order is stopped."
    if started(order) or _worked(order):
        return "Running: its dates and material stay."
    if review:
        return review
    steps = _at(order, station)
    if not steps:
        return "It has no operation at this workstation."
    if len(steps) > 1 or not number(steps[0].get("minutes")):
        return "It needs exactly one timed operation at this workstation."
    if not steps[0].get("start") or not steps[0].get("end"):
        return "ERPNext has not scheduled its operations."
    return None


def committed_load(orders, station, today, hours):
    """Hours that fixed orders still need, by day. Work above the daily hours moves to the next day."""
    load = {}
    for order in orders:
        if order["docstatus"] != 1 or order["status"] == "Stopped":
            continue
        for step in _at(order, station):
            minutes = readiness.open_minutes(order, step)
            if not minutes:
                continue
            cards = [c for c in order["cards"] if c.get("operation_id") == step["name"] and c.get("docstatus") == 0]
            dates = [readiness.bench_day(order, step, c)[0] for c in cards] or [readiness.bench_day(order, step)[0]]
            when = max(today, min((d for d in dates if d), default=today))
            load[when] = load.get(when, ZERO) + minutes / 60
    when, carry = today, ZERO
    result = {}
    while carry or any(d >= when for d in load):
        total = carry + load.get(when, ZERO)
        if total:
            result[when] = min(total, hours)
        carry = max(ZERO, total - hours)
        when += timedelta(days=1)
    return result


def _offsets(order, station):
    """Days from the order start to the workstation, and from the workstation to the order end (native schedule)."""
    step = _at(order, station)[0]
    starts = [day(o["start"]) for o in order["operations"] if o.get("start")]
    ends = [day(o["end"]) for o in order["operations"] if o.get("end")]
    return max(0, (day(step["start"]) - min(starts)).days), max(0, (max(ends) - day(step["end"])).days)


def due_date(order):
    return day(order.get("customer_date")) or day(order.get("planned_end"))


def _project(snapshot, movable, sequence, fixed, station, hours, precedence=None):
    """Dates and material of every movable order for one sequence.

    `precedence` is the complete current order, including orders that stay. An approved sequence goes
    ahead of every order that it does not list, as in the analysis after the approval.
    """
    today = day(snapshot["as_of"])
    allocation = {r["name"]: r for r in readiness.evaluate(snapshot, precedence or sequence)}
    ready, jobs, offsets = {}, [], {}
    for name in sequence:
        order = movable[name]
        offsets[name] = lead, _ = _offsets(order, station)
        available = allocation[name]["ready_date"]
        ready[name] = str(max(today, available) + timedelta(days=lead)) if available else None
        jobs.append({"name": name, "qty": remaining(order), "hours": number(_at(order, station)[0]["minutes"]) / 60})
    plan = compare(jobs, str(today), hours, committed={str(d): v for d, v in committed_load(fixed, station, today, hours).items()},
                   ready_dates=ready, sequence=sequence)
    bench, rows = {r["name"]: r for r in plan["rows"]}, {}
    for name in sequence:
        slot, (lead, tail), due, facts = bench[name], offsets[name], due_date(movable[name]), allocation[name]
        start = day(slot["start"]) - timedelta(days=lead) if slot["start"] else None
        end = day(slot["completion"]) + timedelta(days=tail) if slot["completion"] else None
        rows[name] = {"start": start and str(start), "end": end and str(end), "bench_start": slot["start"], "bench_end": slot["completion"],
            "late_days": max(0, (end - due).days) if end and due else None, "material_state": facts["material_state"],
            "ready_date": facts["ready_date"] and str(facts["ready_date"]), "can_make_now": text(facts["can_make_now"]),
            "missing": [{"item": m["item"], "qty": text(m["qty"]), "uom": m["uom"], "no_date": bool(m["uncovered"])} for m in facts["missing"]]}
    others = {n: (r["material_state"], r["ready_date"] and str(r["ready_date"])) for n, r in allocation.items() if n not in movable}
    return rows, others, {
        "late_orders": sum(1 for r in rows.values() if r["late_days"]), "late_days": sum(r["late_days"] or 0 for r in rows.values()),
        "short_lines": sum(len(r["missing"]) for r in allocation.values()),
        "unscheduled": sum(1 for r in rows.values() if not r["end"])}


def calculate(snapshot, station, hours, sequence=None):
    """Compare the current order of work with `sequence`. Both use the same facts."""
    hours = number(hours)
    current = readiness.evaluate(snapshot)
    by_name = {o["name"]: o for o in snapshot["orders"]}
    fixed = {r["name"]: fixed_reason(by_name[r["name"]], station, r["reason"]) for r in current}
    default = [r["name"] for r in current if not fixed[r["name"]]]
    if len(default) > MAX_ORDERS:
        raise ValueError(f"Replan at most {MAX_ORDERS} Work Orders.")
    sequence = list(default if sequence is None else sequence)
    if sorted(sequence) != sorted(default):
        raise ValueError("The list of Work Orders changed. Calculate the plan again.")
    movable, rest = {n: by_name[n] for n in default}, [o for o in snapshot["orders"] if fixed[o["name"]]]
    unchanged = [{"name": n, "item": by_name[n]["item"], "reason": reason} for n, reason in fixed.items() if reason]
    if not default:
        return {"rows": [], "unchanged": unchanged, "before": None, "after": None, "affected": [], "default": []}
    before, others, first = _project(snapshot, movable, default, rest, station, hours, [r["name"] for r in current])
    after, changed, second = _project(snapshot, movable, sequence, rest, station, hours)
    rows = []
    for index, name in enumerate(sequence, 1):
        order = movable[name]
        rows.append({"name": name, "rank": index, "old_rank": default.index(name) + 1, "item": order["item"], "item_name": order.get("item_name"),
            "qty": text(remaining(order)), "uom": order.get("uom"), "hours": text(round(number(_at(order, station)[0]["minutes"]) / 60, 2)),
            "native_start": str(order["planned_start"] or "")[:10] or None, "native_end": str(order["planned_end"] or "")[:10] or None,
            "customer_date": str(order["customer_date"]) if order.get("customer_date") else None,
            "due": str(due_date(order)) if due_date(order) else None, "before": before[name], "after": after[name]})
    return {"rows": rows, "unchanged": unchanged, "before": first, "after": second, "default": default,
            "affected": [{"name": n, "before": others[n][0], "after": changed[n][0], "ready_before": others[n][1], "ready_after": changed[n][1]}
                         for n in others if others[n] != changed[n]]}


# Freshness -------------------------------------------------------------------

def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), default=str).encode()).hexdigest()[:20]


def source_facts(snapshot, station, hours):
    """One short fingerprint per source that can change the result, under a name that a person understands."""
    plain = lambda value: text(value) if isinstance(value, int | float | Decimal) else None if value is None else str(value)
    pick = lambda row, *keys: [plain(row.get(k)) for k in keys]
    facts = {"Planning date": snapshot["as_of"], f"Workstation {station}": plain(number(hours)), "Approved priority": snapshot.get("replan") or "None"}
    for order in snapshot["orders"]:
        facts[f"Work Order {order['name']}"] = _hash([pick(order, "docstatus", "status", "qty", "produced", "process_loss", "plan", "finished_warehouse",
            "planned_start", "planned_end", "customer_date"),
            sorted(pick(m, "row", "item", "warehouse", "required", "transferred", "consumed", "returned") for m in order["materials"]),
            sorted(pick(o, "name", "workstation", "minutes", "completed", "start", "end") for o in order["operations"]),
            sorted(pick(c, "name", "operation_id", "workstation", "status", "docstatus", "qty", "completed", "expected_start", "recorded") for c in order["cards"])])
    for (item, warehouse), row in snapshot["stock"].items():
        facts[f"Stock of {item} in {warehouse}"] = _hash(pick(row, "actual", "sales", "subcontract"))
    for row in snapshot.get("reservations", ()):
        key = f"Reserved stock of {row['item']} in {row['warehouse']}"
        facts[key] = _hash([facts.get(key), pick(row, "voucher_type", "voucher_no", "voucher_row", "qty")])
    for row in snapshot.get("receipts", ()):
        key = f"Purchase Order {row['name']}"
        facts[key] = _hash([facts.get(key), pick(row, "row", "item", "warehouse", "date", "qty", "plan")])
    return facts


def changes(saved, current):
    return sorted(key for key in saved.keys() | current.keys() if saved.get(key) != current.get(key))


# Follow-up -------------------------------------------------------------------

def follow_up(rows, native):
    """What the Manager did in ERPNext since the approval, derived only from the Work Orders."""
    result = []
    for row in rows:
        now, target = native.get(row["name"]), row["after"]
        dates = now and (str(now["planned_start"] or "")[:10] or None, str(now["planned_end"] or "")[:10] or None)
        if not now or now["docstatus"] == 2 or now["status"] in ("Completed", "Closed", "Cancelled"):
            state = "Closed"
        elif now["started"]:
            state = "Started"
        elif not target["start"]:
            state = "No date to apply"
        elif dates == (target["start"], target["end"]):
            state = "Updated"
        else:
            state = "Not changed" if dates == (row["native_start"], row["native_end"]) else "Changed differently"
        result.append({"name": row["name"], "state": state, "target_start": target["start"], "target_end": target["end"],
                       "native_start": dates and dates[0], "native_end": dates and dates[1]})
    return {"rows": result, "carried_out": all(r["state"] in DONE for r in result)}
