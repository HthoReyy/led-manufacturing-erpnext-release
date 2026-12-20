"""Pure, conservative manufacturing execution accounting.

The adapter supplies Work Order and Stock Entry facts.  This module deliberately
keeps WIP owned by its Work Order: it is never returned to a global free pool.
"""
from decimal import Decimal


def qty(value):
    return Decimal(str(value or 0))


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
