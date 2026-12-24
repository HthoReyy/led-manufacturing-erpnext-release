"""Day by day simulation of lots on machines, with disruptions and responses. No Frappe dependency.

machines: {name: {"type", "hours" (per working day), "rate" (per hour), "off": set of days without work}}
routes:   {item: [{"operation", "machine", "minutes" (per unit), "after"}, ...]} in process order.
          "after" lists the steps that must finish a unit first. Without it a step follows the one before it, so
          steps of two sub-assemblies on different machines run at the same time, and the assembly waits for both.
lots:     [{"name", "item", "qty" (still to make), "days": [(day, qty)], "end_date", "sale_date"}]
events:   [{"kind", "machine", "from", "to", "hours", "loss"}]
"""
from datetime import timedelta

DAY = timedelta(days=1)
EPSILON = 1e-6
STOPS = ("Breakdown", "Maintenance")
# Labour Code 2019 of Vietnam, article 107(2)(b), with Decree 145/2020/ND-CP, article 59: overtime on a working day is at most half of its
# regular hours, and at most 40 hours a month. A machine stands for the crew that runs it.
OVERTIME_SHARE, OVERTIME_MONTH = 0.5, 40.0
RESPONSES = {
    "none": (False, False), "alternate": (True, False), "overtime": (False, True), "both": (True, True),
}


def simulate(lots, routes, machines, start, events=(), alternate=False, overtime=0.0, overtime_from=None):
    """Finish date of every lot when each step waits for the previous one and machines have limited hours.

    Work is released by the plan and done in order of due date. Alternate machines are machines of the same type and serve
    their own lots first. Overtime is used only for work that regular hours leave behind, and on each machine at most
    OVERTIME_SHARE of its regular hours a day and OVERTIME_MONTH hours a month.
    """
    queue = sorted(lots, key=lambda l: (l["end_date"], l["sale_date"], l["name"]))
    done = {lot["name"]: [0.0] * len(routes[lot["item"]]) for lot in queue}
    finish, output, extra = {}, {}, {}
    used, available, month_used = {}, {}, {}
    stages = max((len(route) for route in routes.values()), default=0)
    peers = {name: [m for m in machines if m != name and machines[m]["type"] == machines[name]["type"]] for name in machines}
    day = min([start, *(d for lot in queue for d, _ in lot["days"])]) if queue else start
    day, open_lots = max(day, start), [lot for lot in queue if lot["qty"] > 0]
    limit = max([lot["end_date"] for lot in open_lots], default=day) + DAY * 180
    while open_lots and day <= limit:
        regular, late_hours = {}, {}
        for name, machine in machines.items():
            stopped = day in machine["off"] or any(e["kind"] in STOPS and e["machine"] == name and e["from"] <= day <= e["to"] for e in events)
            loss = max((e.get("loss") or 0 for e in events if e["kind"] == "Staff shortage" and e["machine"] in (name, None, "")
                        and e["from"] <= day <= e["to"]), default=0)
            added = max((e.get("hours") or 0 for e in events if e["kind"] == "Overtime" and e["machine"] in (name, None, "")
                         and e["from"] <= day <= e["to"]), default=0)
            if overtime and (overtime_from is None or day >= overtime_from):
                added = max(added, overtime)
            added = min(added, OVERTIME_SHARE * machine["hours"], max(0.0, OVERTIME_MONTH - month_used.get((name, day.year, day.month), 0.0)))
            regular[name] = 0.0 if stopped else machine["hours"] * 60 * (1 - loss / 100)
            late_hours[name] = 0.0 if stopped else added * 60
            if day not in machine["off"]:
                available.setdefault(name, {})[day] = machine["hours"] * 60
        offered = dict(late_hours)
        for stage in range(stages):
            for pool, others in ((regular, False), (regular, True), (late_hours, False), (late_hours, True)):
                if others and not alternate:
                    continue
                for lot in open_lots:
                    route = routes[lot["item"]]
                    if stage >= len(route):
                        continue
                    progress, step = done[lot["name"]], route[stage]
                    after = step.get("after", [stage - 1] if stage else [])
                    ready = min(progress[i] for i in after) if after else min(lot["qty"], sum(q for d, q in lot["days"] if d <= day))
                    for name in peers[step["machine"]] if others else [step["machine"]]:
                        waiting = ready - progress[stage]
                        if waiting <= EPSILON or pool[name] <= EPSILON:
                            continue
                        units = min(waiting, pool[name] / step["minutes"]) if step["minutes"] else waiting
                        minutes = units * step["minutes"]
                        progress[stage] += units
                        pool[name] -= minutes
                        used.setdefault(name, {})[day] = used.get(name, {}).get(day, 0.0) + minutes
                        if pool is late_hours:
                            hours = extra.setdefault(lot["name"], {})
                            hours[name] = hours.get(name, 0.0) + minutes / 60
                        if stage == len(route) - 1:
                            output.setdefault(lot["name"], {})[day] = output.get(lot["name"], {}).get(day, 0.0) + units
        for name, minutes in offered.items():
            if minutes > late_hours[name]:
                month_used[name, day.year, day.month] = month_used.get((name, day.year, day.month), 0.0) + (minutes - late_hours[name]) / 60
        for lot in open_lots:
            if done[lot["name"]][-1] >= lot["qty"] - EPSILON * 10:
                finish[lot["name"]] = day
        open_lots = [lot for lot in open_lots if lot["name"] not in finish]
        day += DAY
    return {"finish": finish, "output": output, "overtime": extra, "used": used, "available": available}


def assess(result, lots, demand, opening, made, inspection_days, machines, premium, today):
    """Delay of every lot, days without stock from today on, and the added cost of overtime."""
    rows = []
    for lot in lots:
        if lot["qty"] <= 0:
            continue
        end = result["finish"].get(lot["name"])
        delay = max(0, (end - lot["end_date"]).days) if end else None
        misses = end is None or end + DAY * (inspection_days + 1) > lot["sale_date"]
        hours = result["overtime"].get(lot["name"], {})
        rows.append({"lot": lot["name"], "item": lot["item"], "qty": lot["qty"], "planned": lot["end_date"], "finish": end, "delay": delay,
                     "late_for_sale": bool(misses and delay != 0), "overtime_hours": sum(hours.values()),
                     "overtime_cost": sum(h * machines[m]["rate"] * premium / 100 for m, h in hours.items())})
    shortages = []
    for item, days in demand.items():
        ready = {}
        for lot in lots:
            if lot["item"] == item:
                for day, quantity in result["output"].get(lot["name"], {}).items():
                    usable = day + DAY * (inspection_days + 1)
                    ready[usable] = ready.get(usable, 0) + quantity
        stock = opening.get(item, 0) + made.get(item, 0) + sum(q for d, q in ready.items() if days and d < days[0][0])
        first, count, worst = None, 0, 0.0
        for day, quantity in days:
            stock += ready.get(day, 0) - quantity
            if stock < -0.5 and day >= today:
                first, count, worst = first or day, count + 1, min(worst, stock)
        if count:
            shortages.append({"item": item, "from": first, "days": count, "qty": round(-worst)})
    late = [row for row in rows if row["delay"] != 0]
    return {"lots": rows, "shortages": shortages, "late_lots": len(late), "missed_lots": sum(r["late_for_sale"] for r in late),
            "max_delay": max((r["delay"] if r["delay"] is not None else 999 for r in rows), default=0),
            "total_delay": sum(r["delay"] if r["delay"] is not None else 999 for r in rows),
            "overtime_hours": sum(r["overtime_hours"] for r in rows), "extra_cost": sum(r["overtime_cost"] for r in rows)}


def recommend(outcomes):
    """The response that protects sales first, then the plan, then cost. Ties keep the simplest response."""
    order = list(RESPONSES)
    return min(outcomes, key=lambda k: (outcomes[k]["missed_lots"], outcomes[k]["total_delay"], round(outcomes[k]["extra_cost"], 2), order.index(k)))
