"""Deterministic material explosion over an explicit, immutable input snapshot.

Quantities are stock-UOM decimals. This module has no Frappe dependency.
"""
from datetime import date
from decimal import Decimal, InvalidOperation


class PlanningError(ValueError):
    pass


def number(value, name, *, positive=False):
    try:
        n = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise PlanningError(f"{name} must be a finite number") from None
    if not n.is_finite() or n < 0 or (positive and n == 0):
        raise PlanningError(f"{name} must be {'positive' if positive else 'non-negative'} and finite")
    return n


def run(snapshot):
    """Return demand-pegged rows; stock is allocated once, before explosion.

    Each item must be declared in boms (None denotes a purchased leaf).
    Component stock_qty is per BOM output quantity, already converted to stock UOM.
    loss_percent is an explicit additive allowance on the component quantity.
    Smaller priority numbers win, then earlier date, then demand id.
    """
    if not isinstance(snapshot, dict):
        raise PlanningError("Snapshot must be an object")
    boms = snapshot.get("boms")
    demands = snapshot.get("demands")
    stock = snapshot.get("available_stock", {})
    if not isinstance(boms, dict) or not isinstance(demands, list) or not demands or not isinstance(stock, dict):
        raise PlanningError("boms, nonempty demands and available_stock are required")
    available = {k: number(v, f"stock {k}") for k, v in stock.items()}
    visited = set()

    def validate(item, path):
        if item in path:
            raise PlanningError("BOM cycle: " + " -> ".join(path + [item]))
        if item not in boms:
            raise PlanningError(f"Item {item} is not declared in boms")
        if item in visited:
            return
        bom = boms[item]
        if bom is not None:
            if not isinstance(bom, dict):
                raise PlanningError(f"Invalid BOM for {item}")
            number(bom.get("output_qty"), f"BOM output {item}", positive=True)
            components = bom.get("components")
            if not isinstance(components, list) or not components:
                raise PlanningError(f"BOM for {item} has no components")
            for line in components:
                if not isinstance(line, dict) or not isinstance(line.get("item"), str) or not line["item"]:
                    raise PlanningError(f"Invalid component in {item}")
                number(line.get("stock_qty"), f"component quantity in {item}", positive=True)
                number(line.get("loss_percent", 0), f"component loss in {item}")
                validate(line["item"], path + [item])
        visited.add(item)

    seen = set()
    for d in demands:
        if not isinstance(d, dict) or not isinstance(d.get("id"), str) or not d["id"] or d["id"] in seen:
            raise PlanningError("Demand IDs must be nonempty and unique")
        seen.add(d["id"])
        if not isinstance(d.get("item"), str) or not d["item"]:
            raise PlanningError("Demand item is required")
        number(d.get("qty"), f"demand {d['id']}", positive=True)
        try:
            date.fromisoformat(d["date"])
        except (KeyError, ValueError, TypeError):
            raise PlanningError(f"Invalid date for {d['id']}") from None
        if not isinstance(d.get("priority", 0), int) or isinstance(d.get("priority", 0), bool):
            raise PlanningError("priority must be an integer")
        validate(d["item"], [])

    rows = []

    def explode(item, qty, demand, parent):
        used = min(qty, available.get(item, Decimal(0)))
        available[item] = available.get(item, Decimal(0)) - used
        net = qty - used
        row_id = str(len(rows) + 1)
        rows.append({"id": row_id, "parent_id": parent, "demand_id": demand["id"],
                     "item": item, "date": demand["date"], "priority": demand.get("priority", 0),
                     "gross_qty": str(qty), "stock_allocated": str(used), "net_qty": str(net),
                     "bom": (boms[item] or {}).get("name")})
        bom = boms[item]
        if bom is not None and net:
            for line in bom["components"]:
                amount = net * number(line["stock_qty"], "component") / number(bom["output_qty"], "output", positive=True)
                amount *= Decimal(1) + number(line.get("loss_percent", 0), "loss") / 100
                explode(line["item"], amount, demand, row_id)

    for demand in sorted(demands, key=lambda d: (d.get("priority", 0), d["date"], d["id"])):
        explode(demand["item"], number(demand["qty"], "demand", positive=True), demand, None)
    return {"requirements": rows, "remaining_stock": {k: str(v) for k, v in sorted(available.items())}}
