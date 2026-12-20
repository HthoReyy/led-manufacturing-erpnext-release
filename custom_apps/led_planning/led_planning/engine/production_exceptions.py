"""Pure rules that turn the readiness analysis into problems with one responsible role each.

A rule states what is wrong in the native documents now. It never decides that a problem is solved:
that follows only from the rule no longer finding it in a complete evaluation.
"""
from decimal import Decimal

from led_planning.engine import production_readiness as readiness
from led_planning.engine.production_readiness import ZERO, day, number, text

SHORTAGE, LATE, PURCHASE, OVERLOAD, DEMAND, REPLAN, REVIEW = RULES = (
    "Material shortage", "Late order", "Late purchase", "Overload", "Demand differs from plan",
    "Approved plan not carried out", "Data needs review")
URGENT, UPCOMING = "Urgent", "Upcoming"


def _problem(rule, company, doctype, name, when, today, *, row=None, **facts):
    when = when or today
    return {"key": "|".join((rule, company, doctype, name, str(row or ""))), "rule": rule, "source_doctype": doctype, "source_name": name,
            "source_row": row, "date": str(when), "severity": URGENT if when <= today else UPCOMING, **facts}


def _late_purchases(orders, rows, company, today):
    """Purchase Order rows that an open Work Order waits for and that are overdue or arrive after its start."""
    found = {}
    for row in rows:
        needed = day(orders[row["name"]].get("planned_start")) or today
        for line in row["materials"]:
            waiting = [(i, i["date"] > needed, False) for i in line["incoming"] if i["kind"] == "Purchase Order"]
            if line["uncovered"]:
                waiting += [(o, True, True) for o in line["overdue"]]
            for supply, late, overdue in waiting:
                if not late:
                    continue
                target = found.setdefault(supply["row"], {"name": supply["name"], "item": line["item"], "uom": line["uom"], "expected": supply["date"],
                                                          "overdue": overdue, "needed": needed, "qty": ZERO, "orders": []})
                target["needed"] = min(target["needed"], needed)
                target["qty"] += number(supply["qty"]) if not overdue or not target["orders"] else ZERO
                target["orders"].append(row["name"])
    return [_problem(PURCHASE, company, "Purchase Order", f["name"], f["needed"], today, row=key, item=f["item"], uom=f["uom"], qty=text(f["qty"]),
                     expected=f["expected"] and str(f["expected"]), overdue=f["overdue"], orders=sorted(set(f["orders"])))
            for key, f in found.items()]


def workload(snapshot, stations):
    """Open planned hours by capacity-1 workstation and day. Work without a usable date counts today."""
    today, load = day(snapshot["as_of"]), {}
    for order in snapshot["orders"]:
        if order["docstatus"] != 1 or order["status"] == "Stopped":
            continue
        for step in order["operations"]:
            hours = stations.get(step.get("workstation"))
            minutes = readiness.open_minutes(order, step)
            if not hours or hours[1] != 1 or not minutes:
                continue
            card = next((c for c in order["cards"] if c.get("operation_id") == step["name"] and c.get("docstatus") == 0), None)
            when = max(today, readiness.bench_day(order, step, card)[0] or today)
            entry = load.setdefault((step["workstation"], when), {"hours": ZERO, "orders": set()})
            entry["hours"] += Decimal(minutes) / 60
            entry["orders"].add(order["name"])
    return load


def find(snapshot, rows, stations=None, demand=(), replan=None):
    """Every current problem of one Company, the most urgent first."""
    company, today, problems = snapshot["company"], day(snapshot["as_of"]), []
    orders = {o["name"]: o for o in snapshot["orders"]}
    for row in rows:
        order = orders[row["name"]]
        start = day(order.get("planned_start"))
        common = {"item": order["item"], "orders": [row["name"]]}
        if row["material_state"] == readiness.REVIEW:
            if order["status"] != "Stopped":
                problems.append(_problem(REVIEW, company, "Work Order", row["name"], start, today, reason=row["reason"], **common))
        elif row["material_state"] == readiness.SHORTAGE or (row["material_state"] == readiness.AWAITING and start and row["ready_date"] > start):
            problems.append(_problem(SHORTAGE, company, "Work Order", row["name"], start, today, expected=row["ready_date"] and str(row["ready_date"]),
                missing=[{"item": m["item"], "qty": text(m["qty"]), "uom": m["uom"], "no_date": bool(m["uncovered"])} for m in row["missing"]], **common))
        if row["schedule_state"] in (readiness.LATE, readiness.AT_RISK):
            due = day(order.get("customer_date")) or day(order.get("planned_end"))
            problems.append(_problem(LATE, company, "Work Order", row["name"], due, today, state=row["schedule_state"],
                expected=row["projected_finish"] and str(row["projected_finish"]), remaining=text(row["remaining"]), uom=order.get("uom"),
                sales_order=order.get("sales_order"), planned_end=str(day(order["planned_end"])) if order.get("planned_end") else None,
                customer_date=str(order["customer_date"]) if order.get("customer_date") else None, **common))
    problems += _late_purchases(orders, rows, company, today)
    for (station, when), entry in workload(snapshot, stations or {}).items():
        available = stations[station][0]
        if entry["hours"] > available:
            problems.append(_problem(OVERLOAD, company, "Workstation", station, when, today, row=str(when), hours=text(round(entry["hours"], 2)),
                                     available=text(available), orders=sorted(entry["orders"])))
    for line in demand:
        if number(line["ordered"]) != number(line["planned"]):
            problems.append(_problem(DEMAND, company, "Sales Order", line["sales_order"], day(line.get("delivery_date")), today, row=line["row"],
                                     item=line["item"], uom=line.get("uom"), ordered=text(line["ordered"]), planned=text(line["planned"]), orders=[]))
    if replan and not replan["carried_out"]:
        open_rows = [r for r in replan["rows"] if r["state"] in ("Not changed", "Changed differently")]
        problems.append(_problem(REPLAN, company, "LED Production Replan", replan["name"], min(day(r["target_start"]) for r in open_rows), today,
                                 orders=sorted(r["name"] for r in open_rows)))
    return sorted(problems, key=lambda p: (p["severity"] != URGENT, p["date"], RULES.index(p["rule"]), p["source_name"], str(p["source_row"])))
