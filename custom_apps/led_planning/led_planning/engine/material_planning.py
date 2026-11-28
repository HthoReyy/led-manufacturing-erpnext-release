"""Dated demand and purchase presentation for the operational material plan."""

from collections import Counter, defaultdict
from datetime import date, timedelta
from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP, localcontext
from hashlib import sha256
import json

from led_planning.engine.explosion import number
from led_planning.engine.forecast_explorer import period_bounds


PURPOSE = "Forecast Material Planning"
DEMAND_PREFIX = "MM:"


def _demand_id(*parts):
    return DEMAND_PREFIX + sha256(json.dumps(parts).encode()).hexdigest()


def dated_demands(daily, commitments, precision, version, start, end):
    """Add open SO balances and consume forecast only on the same item and date.

    Round cumulative residual per item and emit the change for each daily row.
    A whole UOM rounds up once over the full window. Fractions use stock Qty precision.
    """
    demands, evidence = [], []
    with localcontext() as context:
        context.prec = 50
        for item in sorted(daily):
            consumed = defaultdict(Decimal)
            for row in sorted(commitments.get(item, ()), key=lambda row: (row["date"], row["source"])):
                day = date.fromisoformat(row["date"])
                if day > end:
                    continue
                outstanding = number(row["qty"], "Sales Order balance")
                reserved = number(row.get("reserved_qty", 0), "Attributed reservation")
                consumed[day] += number(row.get("forecast_consumption_qty", outstanding), "Forecast consumption")
                if outstanding > reserved:
                    demands.append({"id": _demand_id("Sales Order", row["source"], row["date"]), "item": item,
                        "qty": str(outstanding - reserved), "date": row["date"], "priority": 0, "source": row["source"],
                        "reserved_qty": str(reserved)})
            places = precision[item]
            quantum = Decimal(1).scaleb(-places)
            mode = ROUND_CEILING if places == 0 else ROUND_HALF_UP
            cumulative = rounded_before = Decimal(0)
            for day, gross in sorted(daily[item].items()):
                if not start <= day <= end:
                    continue
                overlap = min(gross, consumed[day])
                residual = gross - overlap
                cumulative += residual
                rounded = cumulative.quantize(quantum, rounding=mode)
                quantity = rounded - rounded_before
                rounded_before = rounded
                evidence.append({"item": item, "date": day.isoformat(), "forecast_qty": str(gross),
                    "consumed_qty": str(overlap), "residual_qty": str(residual), "planned_qty": str(quantity),
                    "quantity_precision": places})
                if quantity:
                    demands.append({"id": _demand_id("Forecast", version, item, day.isoformat()), "item": item,
                        "qty": str(quantity), "date": day.isoformat(), "priority": 0, "source": f"Forecast:{version}"})
    return sorted(demands, key=lambda row: (row["date"], row["id"])), evidence


def allocate_request_coverage(recommendations, requests):
    """Apply each eligible native request balance once outside physical MRP.

    Prefer the original claim's pegging when the same dated need still exists.
    Allocate the remaining balance chronologically, starting at its request date.
    """
    purchases = {index: rec for index, rec in enumerate(recommendations) if rec["action"] == "Purchase"}
    remaining = {index: Decimal(rec["qty"]) for index, rec in purchases.items()}
    by_item = defaultdict(list)
    for index in sorted(purchases, key=lambda i: (purchases[i]["date"], i)):
        by_item[purchases[index]["item"]].append(index)
    allocated = defaultdict(list)
    for source in sorted(requests, key=lambda row: (row["date"], row["name"])):
        quantity = Decimal(source["qty"])
        eligible = [i for i in by_item[source["item"]] if purchases[i]["date"] >= source["date"]]
        eligible.sort(key=lambda i: not (purchases[i]["date"] == source["date"]
            and purchases[i]["demand_id"] == source.get("demand_id")))
        for index in eligible:
            if not quantity:
                break
            take = min(quantity, remaining[index])
            if take:
                allocated[index].append({**source, "qty": str(take)})
                remaining[index] -= take
                quantity -= take
    return {str(i): {"outstanding_qty": str(remaining[i]), "requests": allocated[i]} for i in allocated}


def release_status(release, today, within):
    if release < today:
        return "Overdue"
    if release == today:
        return "Due Today"
    return "Due Soon" if release <= today + timedelta(days=within) else "Future"


def purchase_rows(snapshot, result):
    config = snapshot["material_planning"]
    today = date.fromisoformat(snapshot["as_of_date"])
    roots = {d["id"]: d for d in snapshot["demands"]}
    coverage = result.get("purchase_coverage", {})
    requirements = result["requirements"]
    raw = [r for r in requirements if not snapshot["boms"][r["item"]]]
    by_id = {r["id"]: r for r in raw}
    rows = []

    def add(reqs, index=None):
        first = reqs[0]
        root = roots[first["demand_id"]]
        if root["date"] < config["from_date"]:
            return
        item = first["item"]
        totals = {key: str(sum(Decimal(r[key]) for r in reqs)) for key in ("gross_qty", "allocated_qty", "net_qty")}
        linked = coverage.get(str(index), {})
        outstanding = linked.get("outstanding_qty", totals["net_qty"])
        timing = release_status(date.fromisoformat(first["release_date"]), today, config["due_soon_days"])
        warnings = []
        if index is not None and timing == "Overdue":
            warnings.append("Release date has passed.")
        if index is not None and first["date"] < today.isoformat():
            warnings.append("Required date has passed. ERPNext cannot create a new request with that receipt date.")
        blockers = snapshot["purchase_blockers"].get(item, []) if index is not None else []
        policy = snapshot["policies"][item]
        amount = Decimal(outstanding)
        if amount and amount != amount.quantize(Decimal(1).scaleb(-policy["quantity_precision"])):
            blockers = [*blockers, "The quantity does not fit the purchase stock UOM precision. Review the BOM or UOM."]
        if any(r["late_supply"] for r in reqs):
            warnings.append("Incoming supply is dated after this requirement. Check its timing before purchasing.")
        later_requests = [request for request in snapshot.get("purchase_requests", ())
                          if request["item"] == item and request["date"] > first["date"]]
        if amount and later_requests:
            warnings.append("Existing purchase requests are dated later. Check whether they can cover this need before purchasing.")
        incoming = [a for r in reqs for a in r["allocations"] if a["source"] != "Opening stock"]
        stocked = [a for r in reqs for a in r["allocations"] if a["source"] == "Opening stock"]
        if index is None:
            status = "Supply covered" if not Decimal(totals["net_qty"]) else "Needs Review"
        elif not amount:
            status = "Request covered"
        else:
            status = "Needs Review" if blockers else timing
        rows.append({"index": index, "item": item, **totals, "uom": policy["stock_uom"],
            "required_date": first["date"], "release_date": first["release_date"], "release_status": timing,
            "release_week": period_bounds(date.fromisoformat(first["release_date"]), "Weekly")[2],
            "status": status, "outstanding_qty": outstanding, "lead_days": policy["lead_days"],
            "actionable": index is not None and amount > 0 and not blockers and first["date"] >= today.isoformat(),
            "on_hand": str(sum((Decimal(a["qty"]) for a in stocked), Decimal(0))),
            "incoming_qty": str(sum((Decimal(a["qty"]) for a in incoming), Decimal(0))), "incoming": incoming,
            "requests": linked.get("requests", []), "later_requests": later_requests[:10],
            "finished_item": root["item"], "demand_date": root["date"],
            "demand_source": root["source"], "warnings": [*warnings, *blockers], "requirements": reqs})

    recommended = set()
    for index, rec in enumerate(result["recommendations"]):
        if rec["action"] != "Purchase":
            continue
        recommended.update(rec["requirement_ids"])
        add([by_id[i] for i in rec["requirement_ids"]], index)
    for row in raw:
        if row["id"] not in recommended:
            add([row])
    return sorted(rows, key=lambda r: (not Decimal(r["outstanding_qty"]), r["release_date"], r["item"], r["required_date"]))


def purchase_summary(rows, exceptions):
    needing_purchase = [r for r in rows if r["index"] is not None and Decimal(r["outstanding_qty"])]
    schedule = {}
    for granularity in ("Daily", "Weekly"):
        counts = Counter()
        for row in needing_purchase:
            day = date.fromisoformat(row["release_date"])
            _, _, label = period_bounds(day, granularity)
            counts[label] += 1
        schedule[granularity] = [{"period": label, "recommendations": count} for label, count in sorted(counts.items())]
    return {
        "materials_required": len({r["item"] for r in rows}),
        "materials_requiring_purchase": len({r["item"] for r in needing_purchase}),
        "overdue_releases": sum(r["release_status"] == "Overdue" for r in needing_purchase),
        "due_within": sum(r["release_status"] in ("Due Today", "Due Soon") for r in needing_purchase),
        "exception_count": len(exceptions), "schedule": schedule,
    }
