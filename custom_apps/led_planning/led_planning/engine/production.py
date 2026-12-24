"""From daily demand to weekly production lots within the hours of the machines. No Frappe dependency."""
from collections import defaultdict
from datetime import timedelta
from math import ceil
from statistics import NormalDist

DAY = timedelta(days=1)
MIN_DAYS = 5  # working days for one lot
EPSILON = 1e-6
SAFETY_METHODS = ("Service level", "Days of sales")


def safety_stock(method, service_level, error, daily_average, days):
    """Safety stock and how it was found.

    Service level: z(service level) x RMSE of the demand over the protection window, rounded up (BR-008).
    Days of sales: average daily sales x days, as in Feature 010. Without a measured error the second rule is used.
    """
    if method == "Service level" and error and error.get("rmse") is not None:
        if not 50 <= service_level < 100:
            raise ValueError("The service level is between 50% and 99.9%.")
        z = NormalDist().inv_cdf(service_level / 100)
        return {"qty": max(0, ceil(round(z * error["rmse"], 6))), "method": method, "z": z, "sigma": error["rmse"], "window": error.get("days")}
    return {"qty": round(daily_average * days), "method": "Days of sales", "days": days, "fallback": method == "Service level"}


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


def level(lots, minutes, capacity, earliest, is_working, fixed=None, max_days=28):
    """Make the work that exceeds the regular hours of a machine on earlier working days (BR-009).

    lots: [{"name", "item", "sale_date", "days": [(day, qty)]}], changed in place;
    minutes: {item: {machine: minutes per unit}}; capacity(machine, day): regular minutes of that day;
    fixed: {machine: {day: minutes}} already used by approved plans; earliest: first day production may use;
    max_days: a lot starts at most this many days before its own first day, since stock made much earlier ties up money and space.

    Days are visited from the last to the first. On a day with too much work for a machine, units of the lot with the
    latest sales week that may still move go to the working day before; that day is checked when the sweep reaches it.
    Returns {machine: minutes that fit on no day} and, per lot, the units made before its own first day.
    """
    first = [min((d for d, q in lot["days"] if q), default=None) for lot in lots]
    limit = [max(earliest, start - DAY * max_days) if start else earliest for start in first]
    load = defaultdict(lambda: defaultdict(float))
    for machine, days in (fixed or {}).items():
        for day, used in days.items():
            load[machine][day] += used
    plan = []
    for lot in lots:
        days = defaultdict(int)
        for day, quantity in lot["days"]:
            days[day] += quantity
            for machine, per_unit in minutes[lot["item"]].items():
                load[machine][day] += quantity * per_unit
        plan.append(days)
    short = defaultdict(float)
    every = sorted({day for days in plan for day in days})
    day = every[-1] if every else earliest
    while every and day >= earliest:
        for machine in sorted(load):
            while load[machine][day] - capacity(machine, day) > EPSILON:
                excess = load[machine][day] - capacity(machine, day)
                before = day - DAY
                while before >= earliest and not is_working(before):
                    before -= DAY
                users = [i for i, days in enumerate(plan) if days.get(day) and minutes[lots[i]["item"]].get(machine) and before >= limit[i]]
                if not users:  # Nothing may move earlier, or only other plans work here.
                    short[machine] += excess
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
    moved = {}
    for lot, days, start in zip(lots, plan, first):
        lot["days"] = sorted((d, q) for d, q in days.items() if q)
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
