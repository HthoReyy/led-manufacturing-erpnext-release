"""Pure, conservative manufacturing execution accounting.

The adapter supplies Work Order and Stock Entry facts.  This module deliberately
keeps WIP owned by its Work Order: it is never returned to a global free pool.
"""
from decimal import Decimal


def qty(value):
    return Decimal(str(value or 0))


def material_state(row, bins):
    required = qty(row.get("required_qty"))
    # ERPNext maintains these fields from submitted stock entries.  The raw
    # movements are retained for audit, but are not added again here.
    transferred = min(required, max(qty(row.get("transferred_qty")), qty(row.get("entry_transferred_qty"))))
    consumed = min(required, max(qty(row.get("consumed_qty")), qty(row.get("entry_consumed_qty"))))
    wip_held = max(Decimal(0), transferred - consumed)
    outstanding = max(Decimal(0), required - consumed - wip_held)
    # Adapter supplies reservation-aware usable quantity when it can prove the
    # Work Order owns a claim; otherwise it supplies conservative free stock.
    free = qty(row.get("available_qty", bins.get((row["item_code"], row.get("source_warehouse")), 0)))
    covered = min(outstanding, free)
    return {"item": row["item_code"], "required_qty": str(required), "transferred_qty": str(transferred),
            "consumed_qty": str(consumed), "wip_held_qty": str(wip_held), "outstanding_qty": str(outstanding),
            "free_qty": str(free), "shortage_qty": str(outstanding - covered),
            "source_warehouse": row.get("source_warehouse"), "wip_warehouse": row.get("wip_warehouse"),
            "movements": row.get("movements", [])}


def replenishment_obligation(row):
    """Quantity not already moved to a WO's WIP or recorded consumed.

    Consumption is normally a subset of transferred material.  Native counters
    can lag, so the greater counter is used; returned material needs a separate
    reversal lineage and is deliberately not guessed here.
    """
    required = qty(row.get("required_qty"))
    transferred, consumed = qty(row.get("transferred_qty")), qty(row.get("consumed_qty"))
    if qty(row.get("returned_qty")):
        raise ValueError("returned material requires Stock Entry reversal reconciliation")
    return max(Decimal(0), required - max(transferred, consumed))


def reconcile_wo_movements(wo, entries, ledger):
    """Prove supported active-WO movements against exact Stock Entry Detail/SLE rows.

    Item ownership is accepted only when one WO requirement has that item.
    Reversals, ambiguous warehouses and unmatched counters fail closed.
    """
    required = wo.get("required_items", [])
    by_item = {}
    for row in required:
        item = row["item_code"]
        if item in by_item:
            raise ValueError(f"duplicate Work Order item {item}")
        by_item[item] = row
    totals = {item: {"transferred": Decimal(0), "consumed": Decimal(0)} for item in by_item}
    for entry in entries:
        if entry.get("work_order") != wo["name"] or entry.get("docstatus") != 1:
            continue
        purpose = entry.get("purpose")
        if purpose not in ("Material Transfer for Manufacture", "Material Consumption for Manufacture"):
            raise ValueError(f"unsupported Stock Entry purpose {purpose}")
        for row in entry.get("items", []):
            if row.get("is_finished_item") or row.get("item_code") not in by_item:
                raise ValueError("unmapped or finished Stock Entry Detail")
            item, amount = row["item_code"], qty(row.get("transfer_qty"))
            requirement = by_item[item]
            source, target, wip = row.get("s_warehouse"), row.get("t_warehouse"), wo.get("wip_warehouse")
            if amount <= 0 or not wip:
                raise ValueError("missing quantity or WIP warehouse")
            if purpose == "Material Transfer for Manufacture":
                if not requirement.get("source_warehouse") or source != requirement["source_warehouse"] or target != wip or source == target:
                    raise ValueError("transfer/return warehouse direction is ambiguous")
                kind, expected = "transferred", {source: -amount, target: amount}
            else:
                if source != wip or target:
                    raise ValueError("consumption/return warehouse direction is ambiguous")
                kind, expected = "consumed", {source: -amount}
            actual = {}
            matching = [sle for sle in ledger if sle.get("voucher_no") == entry["name"] and sle.get("voucher_detail_no") == row["name"] and not sle.get("is_cancelled")]
            for sle in matching:
                if sle.get("item_code") != item:
                    raise ValueError("Stock Ledger Entry item mismatch")
                wh = sle.get("warehouse")
                actual[wh] = actual.get(wh, Decimal(0)) + qty(sle.get("actual_qty"))
            if actual != expected:
                raise ValueError(f"Stock Ledger Entry quantity mismatch for {row['name']}")
            totals[item][kind] += amount
    for item, row in by_item.items():
        if totals[item]["transferred"] != qty(row.get("transferred_qty")) or totals[item]["consumed"] != qty(row.get("consumed_qty")):
            raise ValueError(f"Work Order counters do not match Stock Entry/ledger for {item}")
    return totals


def summarize(snapshot):
    """Return display-safe operational data; no recommendation or posting."""
    result, totals = [], {"planned_qty": Decimal(0), "completed_qty": Decimal(0), "remaining_qty": Decimal(0)}
    bins = {(b["item_code"], b["warehouse"]): b.get("actual_qty", 0) for b in snapshot.get("bins", [])}
    for wo in snapshot.get("work_orders", []):
        planned, completed = qty(wo.get("qty")), qty(wo.get("produced_qty"))
        remaining = max(Decimal(0), planned - completed)
        materials = [material_state(dict(row, wip_warehouse=wo.get("wip_warehouse")), bins) for row in wo.get("required_items", [])]
        shortages = sum((qty(m["shortage_qty"]) for m in materials), Decimal(0))
        progressed = any(qty(m["transferred_qty"]) or qty(m["consumed_qty"]) for m in materials)
        status = "Ready" if remaining == 0 or shortages == 0 else "Partially Ready" if shortages < sum((qty(m["outstanding_qty"]) for m in materials), Decimal(0)) else "Waiting for Material"
        if wo.get("status") in ("Stopped", "Cancelled"):
            status = "Unsupported / Needs Review"
        if wo.get("planned_end_date") and str(wo.get("planned_end_date"))[:10] < str(snapshot.get("as_of_date"))[:10] and remaining:
            status = "At Risk"
        if wo.get("needs_review_reason"):
            status = "Needs Review"
        result.append({"name": wo["name"], "production_item": wo["production_item"], "status": wo.get("status"),
                       "planned_qty": str(planned), "completed_qty": str(completed), "remaining_qty": str(remaining),
                       "material_readiness": status, "needs_review_reason": wo.get("needs_review_reason"), "has_wip": progressed, "wip_warehouse": wo.get("wip_warehouse"),
                       "production_plan": wo.get("production_plan"),
                       "planned_start_date": wo.get("planned_start_date"), "planned_end_date": wo.get("planned_end_date"),
                       "materials": materials, "job_cards": wo.get("job_cards", [])})
        totals["planned_qty"] += planned; totals["completed_qty"] += completed; totals["remaining_qty"] += remaining
    dashboard = {"total_active_work_orders": sum(1 for r in result if r["remaining_qty"] != "0"),
                 "ready": sum(1 for r in result if r["material_readiness"] == "Ready"),
                 "waiting": sum(1 for r in result if r["material_readiness"] in ("Waiting for Material", "Partially Ready")),
                 "at_risk": sum(1 for r in result if r["material_readiness"] == "At Risk"),
                 "with_wip": sum(1 for r in result if r["has_wip"])}
    return {"as_of_date": snapshot.get("as_of_date"), "work_orders": result,
            "summary": {k: str(v) for k, v in totals.items()}, "dashboard": dashboard}
