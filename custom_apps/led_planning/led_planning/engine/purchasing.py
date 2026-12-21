"""Material requirements of the lots and the choice of a supplier. No Frappe dependency."""
from datetime import timedelta
from math import ceil

from led_planning.engine.explosion import run as explode


def requirements(lots, boms, stock, inspection_days, cycle="Monthly"):
    """Net purchase needs, one delivery per material and month (or week).

    Every lot needs its materials received and inspected before it starts. Stock serves the earliest lot first.
    """
    demands = [{"id": f"{lot['name']}", "item": lot["item"], "qty": lot["qty"],
                "date": str(lot["start_date"] - timedelta(days=inspection_days))} for lot in lots]
    if not demands:
        return []
    days = {d["id"]: lot["start_date"] - timedelta(days=inspection_days) for d, lot in zip(demands, lots)}
    # Finished goods are already netted by the production plan, so only purchased materials use stock here.
    bought = {item: qty for item, qty in stock.items() if boms.get(item, "") is None}
    groups = {}
    for row in explode({"boms": boms, "demands": demands, "available_stock": bought})["requirements"]:
        if boms[row["item"]] is not None:
            continue
        day = days[row["demand_id"]]
        key = (day.year, day.month) if cycle == "Monthly" else day.isocalendar()[:2]
        group = groups.setdefault((row["item"], key), {"item": row["item"], "required_by": day, "gross": 0.0, "from_stock": 0.0, "net": 0.0})
        group["required_by"] = min(group["required_by"], day)
        for field, source in (("gross", "gross_qty"), ("from_stock", "stock_allocated"), ("net", "net_qty")):
            group[field] += float(row[source])
    return sorted(groups.values(), key=lambda g: (g["item"], g["required_by"]))


def order_quantity(need, minimum=0, pack=0):
    """Whole units, at least the minimum, in full packs."""
    quantity = max(ceil(round(need, 6)), ceil(minimum or 0))
    return ceil(quantity / pack) * pack if pack else quantity


def compare(need, required_by, offers, today, reliability):
    """Every supplier for one need, the best first, each with a reason in plain words.

    1. in time and reliable enough, lowest amount; 2. in time; 3. earliest arrival.
    """
    options = []
    for offer in offers:
        lead = timedelta(days=int(offer["lead_days"] or 0))
        order_date = max(today, required_by - lead)
        quantity = order_quantity(need, offer.get("minimum"), offer.get("pack"))
        receipt = order_date + lead
        in_time, reliable = receipt <= required_by, float(offer["on_time"] or 0) >= reliability
        options.append({**offer, "order_qty": quantity, "amount": quantity * float(offer["rate"]), "order_date": order_date,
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
