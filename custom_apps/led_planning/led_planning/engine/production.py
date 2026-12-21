"""From daily demand to weekly production lots. No Frappe dependency."""
from datetime import timedelta
from math import ceil

DAY = timedelta(days=1)
MIN_DAYS = 5  # working days for one lot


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
