"""Material requirements of the lots and the choice of a supplier. No Frappe dependency."""
from datetime import timedelta
from math import ceil

EPSILON = 1e-6

from led_planning.engine.explosion import run as explode


def requirements(lots, boms, stock, inspection_days, cycle="Monthly", safety=None):
    """Net purchase needs, one delivery per material and month (or week).

    Every lot needs its materials received and inspected before it starts. Stock serves the earliest lot first.
    The safety stock of a material is not used (BR-011); when the stock is below it, the first delivery restores it.
    """
    safety = safety or {}
    demands = [{"id": f"{lot['name']}", "item": lot["item"], "qty": lot["qty"],
                "date": str(lot["start_date"] - timedelta(days=inspection_days))} for lot in lots]
    if not demands:
        return []
    days = {d["id"]: lot["start_date"] - timedelta(days=inspection_days) for d, lot in zip(demands, lots)}
    # Finished goods are already netted by the production plan, so only purchased materials use stock here.
    bought = {item: max(0.0, float(qty) - float(safety.get(item) or 0)) for item, qty in stock.items() if boms.get(item, "") is None}
    restore = {item: max(0.0, float(safety.get(item) or 0) - float(stock.get(item) or 0)) for item, bom in boms.items() if bom is None}
    groups = {}
    for row in explode({"boms": boms, "demands": demands, "available_stock": bought})["requirements"]:
        if boms[row["item"]] is not None:
            continue
        day = days[row["demand_id"]]
        key = (day.year, day.month) if cycle == "Monthly" else day.isocalendar()[:2]
        group = groups.setdefault((row["item"], key), {"item": row["item"], "required_by": day, "gross": 0.0, "from_stock": 0.0, "net": 0.0, "safety": 0.0})
        group["required_by"] = min(group["required_by"], day)
        for field, source in (("gross", "gross_qty"), ("from_stock", "stock_allocated"), ("net", "net_qty")):
            group[field] += float(row[source])
    rows = sorted(groups.values(), key=lambda g: (g["item"], g["required_by"]))
    for item, quantity in restore.items():
        first = next((row for row in rows if row["item"] == item), None)
        if first and quantity > 0:
            first["safety"], first["net"] = quantity, first["net"] + quantity
    return rows


def rate_for(quantity, rate, breaks=()):
    """Price of the highest break the quantity reaches. breaks: [(minimum quantity, rate)]."""
    return min([rate, *(r for minimum, r in breaks if quantity >= minimum)])


def order_quantity(need, minimum=0, pack=0):
    """Whole units, at least the minimum, in full packs."""
    quantity = max(ceil(round(need, 6)), ceil(minimum or 0))
    return ceil(quantity / pack) * pack if pack else quantity


def compare(need, required_by, offers, today, reliability, holding=0.0, hold_days=0):
    """Every supplier for one need, the best first, each with a reason in plain words.

    1. in time and reliable enough, lowest amount; 2. in time; 3. earliest arrival.
    holding: cost of holding stock per year in % of its price; hold_days: days the extra units of a price break wait for their use.
    """
    options = []
    for offer in offers:
        lead = timedelta(days=int(offer["lead_days"] or 0))
        order_date = max(today, required_by - lead)
        base, breaks = float(offer["rate"]), offer.get("breaks") or ()
        needed = order_quantity(need, offer.get("minimum"), offer.get("pack"))

        def cost(quantity):
            """Amount plus the holding cost of the units beyond the need of this delivery."""
            rate = rate_for(quantity, base, breaks)
            return quantity * rate + (quantity - needed) * rate * holding / 100 * hold_days / 365

        # Buying up to a price break is worth it when the amount plus the holding cost of the extra units is lower (BR-010).
        quantity, price_break = needed, None
        for minimum, _rate in sorted(breaks):
            larger = order_quantity(minimum, offer.get("minimum"), offer.get("pack"))
            if larger > quantity and cost(larger) < cost(quantity) - EPSILON:
                quantity, price_break = larger, minimum
        rate = rate_for(quantity, base, breaks)
        receipt = order_date + lead
        in_time, reliable = receipt <= required_by, float(offer["on_time"] or 0) >= reliability
        options.append({**offer, "list_rate": base, "rate": rate, "order_qty": quantity, "amount": quantity * rate, "price_break": price_break,
                        "holding_cost": cost(quantity) - quantity * rate, "order_date": order_date,
                        "receipt_date": receipt, "in_time": in_time, "reliable": reliable, "late_days": max(0, (receipt - required_by).days)})
    options.sort(key=lambda o: (not o["in_time"], not o["reliable"] if o["in_time"] else o["receipt_date"].toordinal(), o["amount"],
                                -float(o["on_time"] or 0), o["supplier"]))
    for index, option in enumerate(options):
        if not option["in_time"]:
            option["reason"] = "Late"
        elif not option["reliable"]:
            option["reason"] = "In time, but often late"
        else:
            option["reason"] = "In time and reliable" if index else "Lowest amount in time"
    return options
