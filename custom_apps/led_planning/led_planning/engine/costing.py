"""Cost of one lot against its frozen standard. No Frappe dependency."""


def standard(materials, operations):
    """Cost of one unit. materials: [(qty, rate)], operations: [(minutes, hourly rate)]."""
    material = sum(qty * rate for qty, rate in materials)
    operation = sum(minutes / 60 * rate for minutes, rate in operations)
    return {"material": material, "operation": operation, "total": material + operation}


def explain(quantity, standard_materials, actual_materials, standard_operation, actual_operation, overtime, lost=0.0):
    """Split the difference from the standard into five causes that add up exactly (BR-007, BR-014).

    quantity: good units; lost: units started but lost in the process (ERPNext Process Loss).
    standard_materials: {item: (qty per unit, rate)}; actual_materials: {item: (total qty, rate)}.
    price = actual qty x (actual rate - standard rate);
    loss = lost units x standard cost of one unit;
    usage = (actual qty - standard qty of all units started) x standard rate;
    operation = actual operation cost - standard operation cost of all units started.
    A material outside the standard counts as usage, at its own rate.
    """
    started = quantity + lost
    rows, price, usage = [], 0.0, 0.0
    for item in sorted({*standard_materials, *actual_materials}):
        per_unit, base_rate = standard_materials.get(item, (0.0, None))
        used, rate = actual_materials.get(item, (0.0, base_rate or 0.0))
        base_rate = rate if base_rate is None else base_rate
        expected = per_unit * quantity
        row = {"item": item, "standard_qty": expected, "standard_rate": base_rate, "actual_qty": used, "actual_rate": rate,
               "price": used * (rate - base_rate), "usage": (used - per_unit * started) * base_rate, "loss": per_unit * lost * base_rate}
        price, usage = price + row["price"], usage + row["usage"]
        rows.append(row)
    base_material = sum(r["standard_qty"] * r["standard_rate"] for r in rows)
    material = sum(r["actual_qty"] * r["actual_rate"] for r in rows)
    base_operation = standard_operation * quantity
    base, total = base_material + base_operation, material + actual_operation + overtime
    loss = sum(r["loss"] for r in rows) + standard_operation * lost
    return {"standard": base, "actual": total, "difference": total - base, "percent": (total - base) / base * 100 if base else None,
            "causes": {"price": price, "usage": usage, "loss": loss, "operation": actual_operation - standard_operation * started, "overtime": overtime},
            "materials": rows, "material": material, "operation": actual_operation, "lost": lost}
