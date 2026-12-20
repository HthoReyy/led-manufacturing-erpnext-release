"""Purchasing decision support over accepted net requirement rows.

Pure calculations: no Frappe dependency, no demand or stock netting. Quantities
are Decimal in Stock UOM unless a name says "purchase". Days are calendar days.
"""

from datetime import date, timedelta
from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal
from hashlib import sha256
import json

from led_planning.engine.explosion import PlanningError, number
from led_planning.engine.material_planning import allocate_request_coverage

POLICY = "procurement-v1"
ZERO = Decimal(0)
MAX_ROWS = 1000
MAX_DELIVERIES = 12


def text(value):
    """Plain decimal text without exponent or trailing zeros."""
    value = Decimal(value)
    return format(value.quantize(Decimal(1)) if value == value.to_integral_value() else value.normalize(), "f")


def money(value, places=2):
    return Decimal(value).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)


def _day(value, label):
    try:
        return value if isinstance(value, date) else date.fromisoformat(str(value))
    except ValueError:
        raise PlanningError(f"{label} must be a valid date.") from None


# Requirement -----------------------------------------------------------------

def consolidate(rows, first=None, last=None):
    """Combine outstanding purchase rows of one Item. Keep every source row."""
    first = _day(first, "From date") if first else None
    last = _day(last, "To date") if last else None
    if first and last and first > last:
        raise PlanningError("The requirement window starts after it ends.")
    scope = {(row["item"], row["warehouse"], row["uom"]) for row in rows}
    if len(scope) != 1:
        raise PlanningError("Combine rows of one Item, warehouse and Stock UOM only.")
    kept, excluded, seen = [], [], set()
    for row in sorted(rows, key=lambda r: (r["required_date"], r["seq"])):
        quantity = number(row["qty"], "Outstanding quantity")
        day = _day(row["required_date"], "Required date")
        if not quantity or (first and day < first) or (last and day > last):
            continue
        if row["base_key"] in seen:
            raise PlanningError("A requirement row appears twice. Calculate the material plan again.")
        seen.add(row["base_key"])
        if row.get("blocked"):
            excluded.append({"required_date": str(day), "qty": text(quantity), "reasons": list(row.get("warnings") or [])})
            continue
        kept.append({"base_key": row["base_key"], "seq": int(row["seq"]), "required_date": str(day), "qty": text(quantity),
            "release_date": row.get("release_date"), "finished_item": row.get("finished_item"), "demand_date": row.get("demand_date"),
            "past": bool(row.get("past")), "warnings": list(row.get("warnings") or [])})
    if len(kept) > MAX_ROWS:
        raise PlanningError(f"Choose a shorter window. One proposal holds at most {MAX_ROWS} rows.")
    return {"rows": kept, "excluded": excluded, "required_qty": text(sum((Decimal(r["qty"]) for r in kept), ZERO)),
            "first_required_date": kept[0]["required_date"] if kept else None,
            "last_required_date": kept[-1]["required_date"] if kept else None}


def requirement_digest(company, warehouse, item, uom, rows):
    identity = [company, warehouse, item, uom, sorted([r["base_key"], r["required_date"], text(r["qty"])] for r in rows)]
    return sha256(json.dumps(identity, separators=(",", ":")).encode()).hexdigest()


def differences(saved, expected, current):
    """Compare what should still be open with the current plan, row by row."""
    after = {r["base_key"]: r for r in current}
    before = {r["base_key"] for r in saved}
    changes = []
    for row in saved:
        want, found = Decimal(expected[row["base_key"]]), after.get(row["base_key"])
        have = Decimal(found["qty"]) if found else ZERO
        if want != have or (found and found["required_date"] != row["required_date"]):
            changes.append({"required_date": row["required_date"], "expected": text(want), "current": text(have)})
    changes += [{"required_date": r["required_date"], "expected": "0", "current": text(r["qty"])}
                for r in current if r["base_key"] not in before and Decimal(r["qty"])]
    return sorted(changes, key=lambda c: c["required_date"])


# Own execution ---------------------------------------------------------------

def quantity_stages(required, requested=0, ordered=0, received=0):
    """Place every unit in one stage. Successive documents are never added."""
    need, asked, bought, got = (Decimal(str(v)) for v in (required, requested, ordered, received))
    if not ZERO <= got <= bought <= asked <= need:
        raise PlanningError("Request, order and receipt quantities do not follow each other; Needs Review")
    return {"not_requested": need - asked, "requested": asked - bought, "on_order": bought - got, "received": got}


def expected_outstanding(rows, *, today, received=0, on_order=(), requests=()):
    """Replay the proposal's own supply on its saved rows as the accepted MRP does.

    Physical supply serves the earliest need it can reach. A request first covers
    its own row. Each unit enters once, in the stage that currently holds it.
    """
    today = _day(today, "Planning date")
    lots = [[today, Decimal(str(received))]] + sorted([_day(d, "Order date"), Decimal(str(q))] for d, q in on_order)
    recommendations = []
    for row in sorted(rows, key=lambda r: r["seq"]):
        remaining, needed_by = Decimal(row["qty"]), max(_day(row["required_date"], "Required date"), today)
        for lot in lots:
            if lot[0] > needed_by or not remaining:
                break
            take = min(lot[1], remaining)
            lot[1] -= take
            remaining -= take
        recommendations.append({"action": "Purchase", "item": "", "date": row["required_date"],
                                "demand_id": row["base_key"], "qty": text(remaining)})
    covered = allocate_request_coverage(recommendations, [{"item": "", "name": str(i), "date": r["required_date"],
        "demand_id": r["base_key"], "qty": text(r["qty"])} for i, r in enumerate(requests)])
    return {rec["demand_id"]: Decimal(covered.get(str(i), {}).get("outstanding_qty", rec["qty"]))
            for i, rec in enumerate(recommendations)}


# Quantity --------------------------------------------------------------------

def _units(stock_qty, factor, places):
    return (Decimal(stock_qty) / factor).quantize(Decimal(1).scaleb(-places), rounding=ROUND_CEILING)


def to_stock(quantity, factor, stock_places):
    stock = number(quantity, "Order quantity") * factor
    if stock != stock.quantize(Decimal(1).scaleb(-stock_places)):
        raise PlanningError("The purchase quantity does not convert to a valid Stock UOM quantity. Review the UOM conversion.")
    return stock


def order_quantity(required, *, minimum=0, multiple=0, item_minimum=0, factor=1, purchase_places=0, stock_places=0):
    """Minimum first, then packing, in purchase UOM. Returns visible adjustments."""
    factor = number(factor, "UOM conversion", positive=True)
    need = number(required, "Requirement", positive=True)
    base = _units(need, factor, purchase_places)
    floor = max(number(minimum, "Supplier minimum"), _units(number(item_minimum, "Item minimum"), factor, purchase_places))
    raised = max(base, floor)
    step = number(multiple, "Packing multiple")
    packed = (raised / step).to_integral_value(rounding=ROUND_CEILING) * step if step else raised
    stock = to_stock(packed, factor, stock_places)
    return {"purchase_qty": packed, "stock_qty": stock, "minimum_adjustment": (raised - base) * factor,
            "packing_adjustment": (packed - raised) * factor, "excess": max(ZERO, stock - need)}


def quantity_problems(deliveries, *, minimum=0, multiple=0, item_minimum=0):
    """Minimum per order (same order date), packing per delivery line."""
    minimum, multiple, item_minimum = (Decimal(str(v or 0)) for v in (minimum, multiple, item_minimum))
    problems, orders = [], {}
    for line in deliveries:
        if multiple and line["purchase_qty"] % multiple:
            problems.append(f"Delivery of {text(line['purchase_qty'])} is not a multiple of {text(multiple)}.")
        total = orders.setdefault(line["order_date"], [ZERO, ZERO])
        total[0] += line["purchase_qty"]
        total[1] += line["qty"]
    for day, (purchase, stock) in sorted(orders.items(), key=lambda o: str(o[0])):
        when = f" on {day}" if day else ""
        if purchase < minimum:
            problems.append(f"Order{when} of {text(purchase)} is below the supplier minimum of {text(minimum)}.")
        elif stock < item_minimum:
            problems.append(f"Order{when} of {text(stock)} is below the Item minimum of {text(item_minimum)}.")
    return problems


# Delivery --------------------------------------------------------------------

def shortage_periods(rows, deliveries):
    """Every period in which cumulative receipts stay below cumulative need."""
    need, supply = {}, {}
    for row in rows:
        day = _day(row["required_date"], "Required date")
        need[day] = need.get(day, ZERO) + Decimal(row["qty"])
    for line in deliveries:
        supply[line["receipt_date"]] = supply.get(line["receipt_date"], ZERO) + line["qty"]
    first, last = min(need), max(max(need), *supply) if supply else max(need)
    balance = sum((q for d, q in supply.items() if d < first), ZERO)
    days = sorted({d for d in (*need, *supply) if d >= first})
    periods = []
    for index, day in enumerate(days):
        balance += supply.get(day, ZERO) - need.get(day, ZERO)
        end = days[index + 1] - timedelta(days=1) if index + 1 < len(days) else last
        if balance < 0:
            if periods and periods[-1]["qty"] == -balance and periods[-1]["to"] == day - timedelta(days=1):
                periods[-1]["to"] = end
            else:
                periods.append({"from": day, "to": end, "qty": -balance})
    return periods


def needed_by(rows, deliveries):
    """Date on which each delivery is first needed, or None when it is never needed."""
    steps, total = [], ZERO
    for row in sorted(rows, key=lambda r: r["required_date"]):
        total += Decimal(row["qty"])
        steps.append((total, _day(row["required_date"], "Required date")))
    result, received = {}, ZERO
    for index, line in sorted(enumerate(deliveries), key=lambda pair: (pair[1]["receipt_date"] or date.max, pair[0])):
        result[index] = next((day for level, day in steps if level > received), None)
        received += line["qty"]
    return [result[index] for index in range(len(deliveries))]


def evaluate(rows, deliveries, *, today, lead_days=None, problems=(), excluded=()):
    """Delivery feasibility, remaining shortage and release compatibility."""
    if not rows or not 1 <= len(deliveries) <= MAX_DELIVERIES:
        raise PlanningError(f"Enter 1 to {MAX_DELIVERIES} deliveries for a requirement.")
    today = _day(today, "Planning date")
    required = sum((Decimal(r["qty"]) for r in rows), ZERO)
    ordered = sum((line["qty"] for line in deliveries), ZERO)
    dated = all(line["receipt_date"] and line["order_date"] for line in deliveries)
    late_order = any(line["order_date"] and line["order_date"] < today for line in deliveries)
    needs = needed_by(rows, deliveries)
    reasons, periods = [], []
    if not dated:
        fit = "Not confirmed"
        reasons.append("The supplier lead time is not confirmed, so delivery in time cannot be confirmed.")
    else:
        periods = shortage_periods(rows, deliveries)
        fit = "Not feasible" if periods or late_order or problems else "Feasible"
        if periods:
            reasons.append(f"Short {text(periods[0]['qty'])} from {periods[0]['from']}.")
        if late_order:
            reasons.append("An order date has already passed.")
    reasons.extend(problems)
    slack = [(need - line["receipt_date"]).days for need, line in zip(needs, deliveries) if need and dated]
    excess, open_qty = max(ZERO, ordered - required), max(ZERO, required - ordered)
    limits = []
    if excess:
        limits.append(f"{text(excess)} above the requirement has no requirement row.")
    if any(r["past"] for r in rows):
        limits.append("A required date has passed.")
    if problems:
        limits.append("The quantity does not meet the supplier or Item conditions.")
    open_from, level = None, ZERO
    if open_qty:
        for row in sorted(rows, key=lambda r: r["required_date"]):
            level += Decimal(row["qty"])
            if level > ordered:
                open_from = _day(row["required_date"], "Required date")
                break
    return {"delivery_fit": fit, "feasible": fit == "Feasible", "release_fit": "Advisory only" if limits else "Releasable",
            "releasable": not limits, "release_limits": limits, "reasons": reasons, "shortages": periods,
            "largest_shortage": max((p["qty"] for p in periods), default=ZERO), "open_qty": open_qty, "open_from": open_from,
            "excess": excess, "ordered_qty": ordered, "required_qty": required, "excluded_rows": len(excluded),
            "delay_days": min(slack) if fit == "Feasible" and slack else None,
            "latest_order_dates": [need - timedelta(days=lead_days) if need and lead_days is not None else None for need in needs]}


# Recommendation --------------------------------------------------------------

def rank(alternatives):
    """Eligible, feasible, lowest goods cost; fixed tie-break. No weights."""
    candidates = sorted((a for a in alternatives if a["eligible"] and a["feasible"] and a["net_amount"] is not None),
        key=lambda a: (a["net_amount"], a["excess"], a["first_receipt"], a["supplier"], a["key"]))
    best = candidates[0] if candidates else None
    releasable = next((a for a in candidates if a["releasable"]), None)
    warnings = []
    if best:
        unknown = sorted({a["supplier"] for a in candidates if a["gross_amount"] is None})
        if unknown:
            warnings.append("Tax is not determined for " + ", ".join(unknown) + ". Ranking uses the price before tax.")
        taxed = [a for a in candidates if a["gross_amount"] is not None]
        if len(taxed) > 1 and min(taxed, key=lambda a: a["gross_amount"])["gross_amount"] < next(
                (a["gross_amount"] for a in taxed if a["key"] == best["key"]), ZERO):
            warnings.append("Tax or charges would change the order of the alternatives.")
    reasons = {}
    for option in alternatives:
        if best and option["key"] == best["key"]:
            reasons[option["key"]] = "Lowest goods cost among the alternatives that deliver in time."
        elif not option["eligible"]:
            reasons[option["key"]] = "Not eligible: " + " ".join(option["blocks"])
        elif not option["feasible"]:
            reasons[option["key"]] = "Not recommended: " + " ".join(option["reasons"])
        elif option["net_amount"] == best["net_amount"]:
            reasons[option["key"]] = "Same goods cost; placed lower by excess, receipt date or supplier name."
        else:
            reasons[option["key"]] = f"Costs {text(option['net_amount'] - best['net_amount'])} more before tax."
    return {"recommended": best and best["key"], "recommended_releasable": releasable and releasable["key"],
            "releasable_difference": releasable["net_amount"] - best["net_amount"] if releasable else None,
            "reasons": reasons, "warnings": warnings, "policy": POLICY}
