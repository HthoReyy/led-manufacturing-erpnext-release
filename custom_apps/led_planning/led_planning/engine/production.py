"""From daily demand to weekly production lots within the hours of the machines. No Frappe dependency."""
from collections import defaultdict
from datetime import timedelta
from math import ceil

import numpy as np

DAY = timedelta(days=1)
MIN_DAYS = 5  # working days for one lot
EPSILON = 1e-6
SAFETY_METHODS = ("Service level", "Days of sales")
GROUP_WEIGHT = 24  # equation (5) of the paper: lambda = 12 / (12 + 24) for twelve origins


def safety_stock(method, service_level, errors, group, daily_average, days):
    """Safety stock and how it was found (BR-008).

    Service level, equation (5) of the paper: errors are the protection-period errors (actual - forecast) of the product at the
    calibration origins, group the errors of every product of the plan with the same demand pattern, the product included.
    Safety stock = max(0, lambda x q_tau(errors) + (1 - lambda) x q_tau(group)), tau = service level, lambda = n / (n + 24),
    which is 1/3 for twelve origins; rounded up to whole units. q_tau is the sample quantile of NumPy and R (type 7 of
    Hyndman and Fan, 1996).
    Days of sales: average daily sales x days, as in Feature 010. Without errors the second rule is used.
    """
    if method == "Service level" and errors:
        if not 50 <= service_level < 100:
            raise ValueError("The service level is between 50% and 99.9%.")
        tau, group = service_level / 100, list(group or errors)
        own, pooled = float(np.quantile(errors, tau)), float(np.quantile(group, tau))
        weight = len(errors) / (len(errors) + GROUP_WEIGHT)
        value = weight * own + (1 - weight) * pooled
        return {"qty": max(0, ceil(round(value, 6))), "method": method, "tau": tau, "own": own, "group": pooled, "weight": weight,
                "origins": len(errors), "group_errors": len(group)}
    return {"qty": round(daily_average * days), "method": "Days of sales", "days": days, "fallback": method == "Service level"}


def reach(minutes, unit_cost, hourly_rate, premium, holding):
    """Days a unit may be made before its lot when a machine is full: until holding it costs more than overtime (BR-009).

    minutes: {item: {machine: minutes per unit}}; unit_cost: {item: standard cost of one unit}; hourly_rate: {machine: rate};
    premium: overtime premium in % of the hourly rate; holding: holding cost per year in % of the unit cost.
    Overtime cost of one unit on the machine = minutes / 60 x rate x premium; holding cost of one unit per day = cost x holding / 365.
    Returns {item: {machine: whole days}}; None means no limit, when holding costs nothing.
    """
    result = {}
    for item, machines in minutes.items():
        per_day = unit_cost.get(item, 0) * holding / 100 / 365
        result[item] = {machine: int(round(used / 60 * hourly_rate.get(machine, 0) * premium / 100 / per_day, 6)) if per_day > 0 else None
                        for machine, used in machines.items()}
    return result


def spread(quantity, count):
    """Whole units over `count` days; the first days take the remainder."""
    base, rest = divmod(int(quantity), count)
    return [base + (i < rest) for i in range(count)]


def working_days(sale_start, inspection_days, is_working, before=None):
    """Working days to make one lot: the seven days that end early enough for inspection before the sales week.

    `before` is the first day of the next lot of the product: the work of two lots does not share a day.
    Holidays leave fewer than MIN_DAYS working days: then the lot starts earlier.
    """
    last = sale_start - DAY * (1 + inspection_days)
    first = last - DAY * 6
    if before:
        last = min(last, before - DAY)
    days, day = [], last
    while day >= first or len(days) < MIN_DAYS:
        if (last - day).days > 60:
            raise ValueError("No working day was found in the 60 days before a sales week. Check the holiday list.")
        if is_working(day):
            days.append(day)
        day -= DAY
    return days[::-1]


def plan_lots(demand, opening, safety, inspection_days, is_working):
    """One lot per sales week. `demand` is an ordered list of (day, quantity).

    The lots together make demand + safety stock - opening stock, rounded up.
    """
    lots, produced, needed = [], 0, 0.0
    for index in range(0, len(demand), 7):
        week = demand[index:index + 7]
        needed += sum(quantity for _, quantity in week)
        quantity = max(0, ceil(round(needed + safety - opening - produced, 6)))
        if quantity:
            produced += quantity
            lots.append({"sale_date": week[0][0], "qty": quantity})
    before = None
    for lot in reversed(lots):
        open_days = working_days(lot["sale_date"], inspection_days, is_working, before)
        before = open_days[0]
        days = [(day, part) for day, part in zip(open_days, spread(lot["qty"], len(open_days))) if part]
        lot.update({"start_date": days[0][0], "end_date": days[-1][0], "days": days})
    return lots


def projected_stock(demand, opening, receipts):
    """Closing stock of every demand day. `receipts` maps a day to the quantity ready for sale."""
    if not demand:
        return []
    stock = opening + sum(q for day, q in receipts.items() if day < demand[0][0])
    result = []
    for day, quantity in demand:
        stock += receipts.get(day, 0) - quantity
        result.append((day, round(stock, 2)))
    return result


def level(lots, minutes, capacity, earliest, is_working, fixed=None, days=None):
    """Make the work that exceeds the regular hours of a machine on earlier working days (BR-009).

    lots: [{"name", "item", "sale_date", "days": [(day, qty)]}], changed in place;
    minutes: {item: {machine: minutes per unit}}; capacity(machine, day): regular minutes of that day;
    fixed: {machine: {day: minutes}} already used by approved plans; earliest: first day production may use;
    days: {item: {machine: days}} from `reach`: when that machine is full, units of the item move at most so many days before the
    first day of their lot, because earlier stock would cost more to hold than overtime costs. Without it only `earliest` limits.

    Days are visited from the last to the first. On a day with too much work for a machine, units of the lot with the
    latest sales week that may still move go to the working day before; that day is checked when the sweep reaches it.
    Returns {machine: minutes above the regular hours after levelling, to the last day of work; before `earliest` nothing can be made, so
    all work there counts} and, per lot, the units made
    before its own first day.
    """
    first = [min((d for d, q in lot["days"] if q), default=None) for lot in lots]
    allowed = days or {}

    def limit(index, machine):
        reach_days = allowed.get(lots[index]["item"], {}).get(machine)
        return earliest if first[index] is None or reach_days is None else max(earliest, first[index] - DAY * reach_days)

    load = defaultdict(lambda: defaultdict(float))
    for machine, used_days in (fixed or {}).items():
        for day, used in used_days.items():
            load[machine][day] += used
    plan = []
    for lot in lots:
        made = defaultdict(int)
        for day, quantity in lot["days"]:
            made[day] += quantity
            for machine, per_unit in minutes[lot["item"]].items():
                load[machine][day] += quantity * per_unit
        plan.append(made)
    every = sorted({day for made in plan for day in made})
    last = day = every[-1] if every else earliest
    while every and day >= earliest:
        for machine in sorted(load):
            while load[machine][day] - capacity(machine, day) > EPSILON:
                excess = load[machine][day] - capacity(machine, day)
                before = day - DAY
                while before >= earliest and not is_working(before):
                    before -= DAY
                users = [i for i, made in enumerate(plan) if made.get(day) and minutes[lots[i]["item"]].get(machine) and before >= limit(i, machine)]
                if not users:  # Nothing may move earlier, or only other plans work here.
                    break
                index = max(users, key=lambda i: (lots[i]["sale_date"], minutes[lots[i]["item"]][machine], lots[i]["name"]))
                item = lots[index]["item"]
                units = min(plan[index][day], ceil(round(excess / minutes[item][machine], 6)))
                plan[index][day] -= units
                plan[index][before] += units
                for other, per_unit in minutes[item].items():
                    load[other][day] -= units * per_unit
                    load[other][before] += units * per_unit
        day -= DAY
    # Counted once at the end: work moved away later by another machine of the same day is no longer missing there.
    short = defaultdict(float)
    for machine, used_days in load.items():
        for day, used in used_days.items():
            if earliest <= day <= last and used - capacity(machine, day) > EPSILON:
                short[machine] += used - capacity(machine, day)
    for lot, made in zip(lots, plan):
        for machine, per_unit in minutes[lot["item"]].items():
            if past := sum(quantity for day, quantity in made.items() if day < earliest):
                short[machine] += past * per_unit
    moved = {}
    for lot, made, start in zip(lots, plan, first):
        lot["days"] = sorted((d, q) for d, q in made.items() if q)
        if lot["days"]:
            lot["start_date"], lot["end_date"] = lot["days"][0][0], lot["days"][-1][0]
            moved[lot["name"]] = sum(q for d, q in lot["days"] if d < start)
    return dict(short), moved


def machine_load(lots, minutes):
    """Minutes of work per machine and day."""
    load = defaultdict(lambda: defaultdict(float))
    for lot in lots:
        for day, quantity in lot["days"]:
            for machine, per_unit in minutes[lot["item"]].items():
                load[machine][day] += quantity * per_unit
    return load
