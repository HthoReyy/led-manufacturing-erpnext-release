"""Conservative, independently testable lot-for-lot dated planning."""
from datetime import date, timedelta
from decimal import Decimal

from led_planning.engine.explosion import PlanningError, number, run as validate_boms


def plan(snapshot):
    try:
        as_of = date.fromisoformat(snapshot["as_of_date"])
        horizon = int(snapshot["horizon_days"])
    except (KeyError, TypeError, ValueError):
        raise PlanningError("Valid as_of_date and horizon_days are required") from None
    if horizon < 1 or horizon > 3660:
        raise PlanningError("Horizon must be between 1 and 3660 days")
    demands, boms = snapshot.get("demands"), snapshot.get("boms")
    validate_boms({"demands": demands, "boms": boms, "available_stock": {}})
    for d in demands:
        if date.fromisoformat(d["date"]) > as_of + timedelta(days=horizon):
            raise PlanningError(f"Demand {d['id']} is outside the planning horizon")
    policies = snapshot.get("policies", {})
    lots = {}
    exceptions = list(snapshot.get("exceptions", []))
    for item, qty in snapshot.get("available_stock", {}).items():
        lots.setdefault(item, []).append({"date": as_of, "remaining": number(qty, "available stock"), "source": "Opening stock"})
    seen = set()
    for supply in snapshot.get("supplies", []):
        source = supply["source"]
        if source in seen:
            raise PlanningError(f"Duplicate supply identifier {source}")
        seen.add(source)
        available_date = date.fromisoformat(supply["date"])
        if available_date < as_of:
            exceptions.append({"item": supply["item"], "reason": f"Overdue supply {source} excluded pending review"})
            continue
        lots.setdefault(supply["item"], []).append({"date": available_date, "remaining": number(supply["qty"], "supply"), "source": source})
    for item in lots:
        lots[item].sort(key=lambda x: (x["date"], x["source"]))

    rows, recommendations, rec_index = [], [], {}

    def explode(item, qty, demand, parent, required):
        allocated = Decimal(0)
        allocations = []
        # An overdue requirement can consume stock available today, but remains late.
        available_by = max(required, as_of)
        for lot in lots.get(item, []):
            if lot["date"] > available_by or allocated >= qty:
                break
            take = min(lot["remaining"], qty - allocated)
            if take:
                lot["remaining"] -= take
                allocated += take
                allocations.append({"source": lot["source"], "date": lot["date"].isoformat(), "qty": str(take)})
        shortage = qty - allocated
        later_supply = [{"source": lot["source"], "date": lot["date"].isoformat(), "qty": str(lot["remaining"])}
                        for lot in lots.get(item, []) if lot["date"] > available_by and lot["remaining"] > 0]
        policy = policies.get(item, {})
        lead = policy.get("lead_days", 0)
        if not isinstance(lead, int) or isinstance(lead, bool) or lead < 0:
            raise PlanningError(f"Invalid lead time for {item}")
        release = required - timedelta(days=lead)
        row_id = str(len(rows) + 1)
        row = {"id": row_id, "parent_id": parent, "demand_id": demand["id"], "item": item,
               "gross_qty": str(qty), "allocated_qty": str(allocated), "net_qty": str(shortage),
               "date": required.isoformat(), "release_date": release.isoformat(),
               "priority": demand.get("priority", 0), "bom": (boms[item] or {}).get("name"),
               "allocations": allocations, "late_supply": later_supply if shortage else [],
               "past_due": required < as_of, "late_release": release < as_of}
        rows.append(row)
        if not shortage:
            return
        action = policy.get("action")
        valid = (action == "Manufacture" and boms[item] is not None) or (action == "Purchase" and boms[item] is None)
        if not valid:
            exceptions.append({"item": item, "demand_id": demand["id"], "reason": "Missing or conflicting replenishment policy"})
            return
        key = (item, action, required.isoformat(), demand["id"], release.isoformat())
        if key not in rec_index:
            rec_index[key] = len(recommendations)
            recommendations.append({"item": item, "action": action, "date": required.isoformat(),
                                    "release_date": release.isoformat(), "demand_id": demand["id"],
                                    "priority": demand.get("priority", 0), "qty": "0", "requirement_ids": [],
                                    "reason": "Gross requirement exceeds eligible supply by the recommended quantity"})
        rec = recommendations[rec_index[key]]
        rec["qty"] = str(Decimal(rec["qty"]) + shortage)
        rec["requirement_ids"].append(row_id)
        if action == "Manufacture":
            bom = boms[item]
            for line in bom["components"]:
                child = shortage * number(line["stock_qty"], "component") / number(bom["output_qty"], "output", positive=True)
                child *= Decimal(1) + number(line.get("loss_percent", 0), "loss") / 100
                explode(line["item"], child, demand, row_id, release)

    for demand in sorted(demands, key=lambda d: (d.get("priority", 0), d["date"], d["id"])):
        explode(demand["item"], number(demand["qty"], "demand", positive=True), demand, None, date.fromisoformat(demand["date"]))
    return {"requirements": rows, "shortages": [r for r in rows if Decimal(r["net_qty"]) > 0],
            "recommendations": recommendations, "exceptions": exceptions,
            "assumptions": ["Lot for lot; explicit demands only", "Open Work Order receipts assume material and capacity readiness", "No automatic document creation"]}
