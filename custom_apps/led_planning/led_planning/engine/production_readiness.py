"""Pure production readiness: one allocation of stock and dated supply for every open Work Order.

The result is an analysis in a fixed order of precedence. It reserves nothing in ERPNext.

Order of precedence for one unit of stock or incoming supply (006 BR-002):
0. an active native reservation belongs to the Work Order that holds it;
1. running orders, 2. the approved priority, 3. the earlier planned end, 4. the name.
"""
from datetime import date, timedelta
from decimal import ROUND_FLOOR, Decimal

READY, AWAITING, SHORTAGE, REVIEW = "Ready", "Awaiting Receipt", "Shortage", "Needs Review"
ON_TIME, AT_RISK, LATE, NO_DATE, NOT_ASSESSED = "On Time", "At Risk", "Late", "No Date", "Not Assessed"
TRANSFER, CONSUME, MAKE = ("Material Transfer for Manufacture", "Material Consumption for Manufacture", "Manufacture")
ZERO = Decimal(0)
MAX_PASSES = 4  # A finished product, its assemblies and their parts; one pass more proves that nothing moves.


class NeedsReview(ValueError):
    """The source documents do not prove a quantity."""


def number(value):
    return Decimal(str(value or 0))


def text(value):
    value = number(value)
    return format(value.quantize(Decimal(1)) if value == value.to_integral_value() else value.normalize(), "f")


def day(value):
    return date.fromisoformat(str(value)[:10]) if value else None


# Movements -------------------------------------------------------------------

def _ledger(ledger):
    found = {}
    for row in ledger:
        key = (row["voucher_no"], row["voucher_detail_no"])
        target = found.setdefault(key, {})
        target[row["warehouse"]] = target.get(row["warehouse"], ZERO) + number(row["actual_qty"])
    return found


def check_movements(order):
    """Prove the Work Order counters against its submitted Stock Entries and Stock Ledger rows.

    Raises NeedsReview for everything that this feature does not interpret.
    """
    materials = {}
    for row in order["materials"]:
        if row["item"] in materials:
            raise NeedsReview("The same material is listed twice in this Work Order.")
        if number(row.get("returned")):
            raise NeedsReview("Material was returned from this Work Order.")
        materials[row["item"]] = row
    if number(order.get("process_loss")):
        raise NeedsReview("This Work Order has a process loss.")
    if number(order.get("disassembled")):
        raise NeedsReview("Finished goods of this Work Order were disassembled.")
    moved, used, made = dict.fromkeys(materials, ZERO), dict.fromkeys(materials, ZERO), ZERO
    ledger = _ledger(order.get("ledger", ()))
    for entry in order.get("entries", ()):
        purpose = entry["purpose"]
        if purpose not in (TRANSFER, CONSUME, MAKE) or entry.get("is_return"):
            raise NeedsReview("A Stock Entry of this Work Order needs a manual check.")
        for row in entry["rows"]:
            item, qty = row["item"], number(row["qty"])
            finished = bool(row.get("is_finished_item"))
            if finished != (item == order["item"]) or (finished and purpose != MAKE) or (not finished and item not in materials):
                raise NeedsReview("A Stock Entry uses an item that is not planned in this Work Order.")
            source, target = row.get("source"), row.get("target")
            if qty <= 0 or (purpose == TRANSFER and not (source and target and source != target)) or (
                    purpose != TRANSFER and bool(source) == finished):
                raise NeedsReview("A Stock Entry has an unclear direction.")
            expected = {}
            if source:
                expected[source] = -qty
            if target:
                expected[target] = qty
            if ledger.get((entry["name"], row["name"])) != expected:
                raise NeedsReview("A Stock Entry does not match the stock ledger.")
            if finished:
                made += qty
            elif purpose == TRANSFER:
                moved[item] += qty
            else:
                used[item] += qty
    if made != number(order["produced"]):
        raise NeedsReview("The completed quantity does not match the stock ledger.")
    for item, row in materials.items():
        if moved[item] != number(row["transferred"]) or used[item] != number(row["consumed"]):
            raise NeedsReview("The material quantities of this Work Order do not match the stock ledger.")


def started(order):
    """Material left the store, output exists, or an operation began. ERPNext owns the status."""
    return bool(order["docstatus"] == 1 and (order["status"] == "In Process" or number(order["produced"])
        or any(number(m["transferred"]) or number(m["consumed"]) for m in order["materials"])))


def remaining(order):
    return max(ZERO, number(order["qty"]) - number(order["produced"]) - number(order.get("process_loss")))


# Allocation ------------------------------------------------------------------

def precedence(orders, priority=()):
    rank = {name: index for index, name in enumerate(priority)}
    return sorted(orders, key=lambda o: (not started(o), rank.get(o["name"], len(rank)),
                                         day(o.get("planned_end")) or date.max, o["name"]))


def free_stock(stock, reservations):
    """(free quantity by item and warehouse, own reservation by Work Order row).

    Native reservations leave the free pool. Sales Order demand is counted once: the larger of the
    reservation and the open quantity that ERPNext keeps on the Bin.
    """
    held, sold, own, free, backed = {}, {}, {}, {}, {}
    for row in reservations:
        key, qty = (row["item"], row["warehouse"]), max(ZERO, number(row["qty"]))
        held[key] = held.get(key, ZERO) + qty
        if row["voucher_type"] == "Sales Order":
            sold[key] = sold.get(key, ZERO) + qty
        if row["voucher_type"] == "Work Order":
            owner = (row["voucher_no"], row["voucher_row"])
            own[owner] = own.get(owner, ZERO) + qty
    for key, row in stock.items():
        actual = max(ZERO, number(row["actual"]))
        other = max(ZERO, number(row.get("sales")) - sold.get(key, ZERO)) + number(row.get("subcontract"))
        free[key] = max(ZERO, actual - held.get(key, ZERO) - other)
        backed[key] = actual
    return free, own, backed


def _usable_receipts(snapshot, finish):
    """Open supply with a date from today on, oldest first. Overdue orders are kept apart."""
    today, usable, overdue = day(snapshot["as_of"]), [], []
    for row in snapshot.get("receipts", ()):
        (usable if day(row.get("date")) and day(row["date"]) >= today else overdue).append(
            {**row, "kind": "Purchase Order", "left": number(row["qty"]), "date": day(row.get("date"))})
    for order in snapshot["orders"]:
        # Only a submitted order is a commitment; its date is the projected finish of this analysis.
        if order["docstatus"] == 1 and remaining(order) and order["status"] != "Stopped" and finish.get(order["name"]):
            usable.append({"kind": "Work Order", "name": order["name"], "row": order["name"], "item": order["item"],
                "warehouse": order.get("finished_warehouse"), "plan": order.get("plan"), "left": remaining(order),
                "date": finish[order["name"]]})
    usable.sort(key=lambda r: (r["date"], not r.get("plan"), r["name"], str(r["row"])))
    return usable, overdue


def _allocate(snapshot, ordered, reviews, finish):
    free, own, backed = free_stock(snapshot["stock"], snapshot.get("reservations", ()))
    receipts, overdue = _usable_receipts(snapshot, finish)
    taken, rows = {}, {}
    for order in ordered:
        result, reason = [], reviews.get(order["name"])
        for material in order["materials"]:
            key, required = (material["item"], material["warehouse"]), number(material["required"])
            moved, used = number(material["transferred"]), number(material["consumed"])
            need = max(ZERO, required - max(moved, used))
            line = {"item": material["item"], "warehouse": material["warehouse"], "uom": material.get("uom"),
                    "required": required, "transferred": moved, "consumed": used, "in_wip": max(ZERO, moved - used),
                    "needed": need, "reserved": ZERO, "from_stock": ZERO, "incoming": [], "overdue": [],
                    "stock": backed.get(key, ZERO), "held_earlier": dict(taken.get(key, {}))}
            if reason:  # Unproven quantities neither take nor promise anything.
                line.update(short_now=None, uncovered=None, ready_date=None)
                result.append(line)
                continue
            mine = own.get((order["name"], material["row"]), ZERO)
            line["reserved"] = min(need, mine, backed.get(key, ZERO))
            from_pool = min(need - line["reserved"], free.get(key, ZERO))
            free[key] = free.get(key, ZERO) - from_pool
            line["from_stock"] = line["reserved"] + from_pool
            if from_pool:
                taken.setdefault(key, {})[order["name"]] = from_pool
            short = line["short_now"] = need - line["from_stock"]
            for supply in receipts:
                if not short:
                    break
                if (supply["item"], supply["warehouse"]) != key or not supply["left"] or supply["name"] == order["name"] or (
                        supply.get("plan") and supply["plan"] != order.get("plan")):
                    continue
                part = min(short, supply["left"])
                supply["left"] -= part
                short -= part
                line["incoming"].append({k: supply[k] for k in ("kind", "name", "row", "date")} | {"qty": part})
            line["uncovered"] = short
            line["ready_date"] = None if short else max((i["date"] for i in line["incoming"]), default=day(snapshot["as_of"]))
            if line["short_now"]:
                line["overdue"] = [{k: o[k] for k in ("name", "row", "date")} | {"qty": o["left"]} for o in overdue
                                   if (o["item"], o["warehouse"]) == key
                                   and (not o.get("plan") or o["plan"] == order.get("plan"))]
            result.append(line)
        rows[order["name"]] = result
    return rows


# States ----------------------------------------------------------------------

def _can_make(order, lines):
    """Whole finished units that the material in WIP and the allocated stock can complete."""
    left, qty = remaining(order), number(order["qty"])
    units = left
    for line in lines:
        each = line["required"] / qty
        if each:
            units = min(units, (line["in_wip"] + line["from_stock"]) / each)
    return max(ZERO, units.to_integral_value(rounding=ROUND_FLOOR))


def duration(order):
    """Calendar days between planned start and end, in proportion to the remaining quantity."""
    start, end = day(order.get("planned_start")), day(order.get("planned_end"))
    if not start or not end or end <= start:
        return 0
    share = remaining(order) / number(order["qty"])
    return int(-(-((end - start).days * share) // 1))


def _states(order, lines, reason, today):
    left, end, due = remaining(order), day(order.get("planned_end")), day(order.get("customer_date"))
    if reason:
        state, ready = REVIEW, None
    elif not left or not any(line["short_now"] for line in lines):
        state, ready = READY, today
    elif any(line["uncovered"] for line in lines):
        state, ready = SHORTAGE, None
    else:
        state, ready = AWAITING, max(line["ready_date"] for line in lines)
    finish = max(filter(None, (end, ready + timedelta(days=duration(order))))) if ready and left else None
    if end and end < today and left:
        schedule = LATE
    elif reason:
        schedule = NOT_ASSESSED
    elif not left:
        schedule = ON_TIME
    elif not end and not (due and (finish is None or finish > due)):
        schedule = NO_DATE
    elif finish is None or (end and finish > end) or (due and finish > due):
        schedule = AT_RISK
    else:
        schedule = ON_TIME
    return state, ready, finish, schedule


def evaluate(snapshot, priority=None):
    """Allocation and both states for every open order, in the order of precedence."""
    today = day(snapshot["as_of"])
    priority = snapshot.get("priority", ()) if priority is None else priority
    ordered, reviews = precedence(snapshot["orders"], priority), {}
    for order in ordered:
        try:
            if not number(order["qty"]) > 0 or not order["materials"]:
                raise NeedsReview("This Work Order has no quantity or no materials.")
            if order["status"] == "Stopped":
                raise NeedsReview("This Work Order is stopped.")
            if any(not m["warehouse"] for m in order["materials"]):
                raise NeedsReview("A material has no source warehouse.")
            check_movements(order)
        except NeedsReview as error:
            reviews[order["name"]] = str(error)
    finish = {o["name"]: max(today, day(o["planned_end"])) if day(o.get("planned_end")) else None for o in ordered
              if o["name"] not in reviews}
    for _ in range(MAX_PASSES):
        lines, results, projected = _allocate(snapshot, ordered, reviews, finish), [], {}
        for rank, order in enumerate(ordered, 1):
            own, reason = lines[order["name"]], reviews.get(order["name"])
            state, ready, done, schedule = _states(order, own, reason, today)
            projected[order["name"]] = done
            results.append({"name": order["name"], "rank": rank, "started": started(order), "material_state": state,
                "schedule_state": schedule, "reason": reason, "ready_date": ready, "projected_finish": done,
                "remaining": remaining(order), "can_start_now": state == READY and bool(remaining(order)),
                "can_make_now": ZERO if reason else _can_make(order, own),
                "missing": [] if reason else [{"item": l["item"], "qty": l["short_now"], "uom": l["uom"],
                                               "uncovered": l["uncovered"]} for l in own if l["short_now"]],
                "materials": own})
        if {k: v for k, v in projected.items() if k not in reviews} == finish:
            break
        finish = {k: v for k, v in projected.items() if k not in reviews}
    return results


# Workload --------------------------------------------------------------------

def bench_day(order, operation, card=None):
    """The day on which an operation loads its workstation, and whether the Job Card shows another one.

    ERPNext does not move a Job Card when the dates of its Work Order change. An order that has not
    started follows its Work Order; a running order keeps the date of its Job Card.
    """
    shown = day(card.get("expected_start")) if card else None
    if started(order) or not day(order.get("planned_start")):
        return shown, False
    first = min((day(o["start"]) for o in order["operations"] if o.get("start")), default=None)
    offset = (day(operation["start"]) - first).days if first and operation.get("start") else 0
    planned = day(order["planned_start"]) + timedelta(days=offset)
    return planned, bool(shown and shown != planned)


def card_minutes(operation_minutes, order_qty, card_qty, fallback):
    """Planned minutes of one Job Card, from its share of the Work Order operation.

    A card that ERPNext creates for a remaining quantity holds no time, and a card that was split
    keeps the time of the whole order. The operation is the only proven rate.
    """
    if number(operation_minutes) and number(order_qty) and number(card_qty):
        return number(operation_minutes) * number(card_qty) / number(order_qty)
    return number(fallback)


def open_minutes(order, operation):
    """Planned minutes of the quantity that has not passed this operation yet."""
    left = max(ZERO, number(order["qty"]) - number(operation.get("completed")))
    return number(operation.get("minutes")) * left / number(order["qty"])
