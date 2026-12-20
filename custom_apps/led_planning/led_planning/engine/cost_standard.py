"""Analytical standard cost of one product, from an explicit BOM tree. Pure: no Frappe, no I/O.

The same cost is stored in two shapes, because ERPNext runs an order in two ways:
- direct:   the lines of this BOM. A sub-assembly is one line that already holds its own material and work.
- exploded: raw material of every level plus the work of every level.
Both shapes have the same total. A comparison uses one of them, never both.
"""
from decimal import Decimal

from led_planning.engine.production_readiness import number

ZERO, SIXTY, HUNDRED = Decimal(0), Decimal(60), Decimal(100)
PLACES = Decimal("0.000000001")
CATEGORIES = ("labour", "machine", "overhead")
BASES = ("Per operation hour", "Per good unit")
SOURCES = ("Document", "Assumption")
MAX_DEPTH = 15


class Unsupported(ValueError):
    """The BOM or the rule cannot be costed honestly. The message is for the user."""


def exact(value):
    return number(value).quantize(PLACES)


def shares(components, split):
    """Part of each cost kind in one native hour rate. Without a rule the rate stays combined."""
    total = sum((number(c["rate"]) for c in components), ZERO)
    found = dict.fromkeys((*CATEGORIES, "combined"), ZERO)
    if not total:
        return {**found, "combined": Decimal(1)}
    for component in components:
        weight, rule = number(component["rate"]) / total, split.get(component["name"])
        if not rule:
            found["combined"] += weight
            continue
        for kind in CATEGORIES:
            found[kind] += weight * number(rule.get(kind)) / HUNDRED
    return found


def check_split(split, source, note):
    for name, rule in split.items():
        values = [number(rule.get(kind)) for kind in CATEGORIES]
        if set(rule) - set(CATEGORIES) or any(v < 0 for v in values) or sum(values) != HUNDRED:
            raise Unsupported(f"The parts of {name} must add up to exactly 100%.")
    if split and (source not in SOURCES or not note):
        raise Unsupported("State where the division of the hour rate comes from.")


def check_overhead(overhead):
    if overhead and (overhead.get("basis") not in BASES or number(overhead.get("rate")) <= 0
                     or overhead.get("source") not in SOURCES or not overhead.get("note")):
        raise Unsupported("An overhead rule needs a basis, an amount above zero and its source.")


def _minutes(op, node, lot, kept):
    """Minutes for one good unit. Mirrors how ERPNext fills the operations of a Work Order."""
    minutes = number(op["minutes"])
    if op.get("fixed"):
        return minutes / lot
    if number(op.get("batch")):
        return minutes / number(op["batch"]) / kept
    return minutes / (number(node["quantity"]) * kept)


def _walk(node, lot, split, warnings, boms, depth=0):
    if depth > MAX_DEPTH:
        raise Unsupported("The BOM has too many levels.")
    for reason in node.get("unsupported", ()):
        raise Unsupported(f"BOM {node['bom']}: {reason}")
    quantity, kept = number(node["quantity"]), 1 - number(node.get("loss_pct")) / HUNDRED
    if quantity <= 0 or not 0 < kept <= 1:
        raise Unsupported(f"BOM {node['bom']} has no valid output quantity.")
    if node["bom"] not in {b["name"] for b in boms}:
        boms.append({"name": node["bom"], "item": node["item"], "modified": str(node["modified"]),
                     "price_rule": node.get("price_rule"), "price_list": node.get("price_list")})
    direct, leaves, work = [], {}, []
    for op in node["operations"]:
        minutes, rate = exact(_minutes(op, node, lot, kept)), exact(op["rate"])
        if not rate or not minutes:
            warnings.append({"code": "no_rate", "bom": node["bom"], "operation": op["operation"]})
        work.append({"item": node["item"], "bom": node["bom"], "operation": op["operation"], "workstation": op.get("workstation"),
                     "own": depth == 0, "minutes": minutes, "rate": rate, "amount": exact(minutes * rate / SIXTY),
                     "shares": {k: exact(v) for k, v in shares(op.get("components", ()), split).items()}})
    for line in node["lines"]:
        qty, child = number(line["qty"]) / (quantity * kept), line.get("child")
        if child:
            made = _walk(child, lot * qty, split, warnings, boms, depth + 1)
            rate = made["total"]
            if abs(rate - number(line["rate"])) > Decimal("0.01"):
                warnings.append({"code": "old_sub_rate", "item": line["item"], "stored": exact(line["rate"]), "now": rate})
            for leaf in made["leaves"].values():
                _add(leaves, leaf, leaf["qty"] * qty)
            work.extend({**op, "minutes": exact(op["minutes"] * qty), "amount": exact(op["amount"] * qty)} for op in made["work"])
        else:
            rate, price = exact(line["rate"]), line.get("price")
            if not rate:
                warnings.append({"code": "no_price", "item": line["item"]})
            if price and number(price["rate"]) != rate:
                warnings.append({"code": "price_changed", "item": line["item"], "stored": rate, "now": number(price["rate"])})
            _add(leaves, {**line, "rate": rate}, qty)
        _add_line(direct, {"item": line["item"], "item_name": line.get("item_name"), "uom": line["uom"], "qty": qty, "rate": rate,
                           "bom": child["bom"] if child else None, "price": None if child else line.get("price")})
    material = sum((row["qty"] * row["rate"] for row in direct), ZERO)
    own = sum((op["amount"] for op in work if op["bom"] == node["bom"] and op["item"] == node["item"]), ZERO)
    return {"direct": direct, "leaves": leaves, "work": work, "total": exact(material + own)}


def _add(found, line, qty):
    row = found.setdefault(line["item"], {"item": line["item"], "item_name": line.get("item_name"), "uom": line["uom"], "qty": ZERO,
                                          "rate": line["rate"], "price": line.get("price"), "value": ZERO})
    row["qty"] += qty
    row["value"] += qty * line["rate"]
    row["rate"] = row["value"] / row["qty"] if row["qty"] else line["rate"]


def _add_line(rows, line):
    """The same material on two BOM lines is one standard."""
    for row in rows:
        if row["item"] == line["item"]:
            value = row["qty"] * row["rate"] + line["qty"] * line["rate"]
            row["qty"] += line["qty"]
            row["rate"] = value / row["qty"]
            return
    rows.append(line)


def build(tree, lot, split=None, split_source=None, split_note=None, overhead=None, currency=None):
    """The complete, self-contained standard of one good unit at one lot size."""
    lot, split = number(lot), split or {}
    if lot <= 0:
        raise Unsupported("Enter a lot size above zero.")
    check_split(split, split_source, split_note)
    check_overhead(overhead)
    warnings, boms = [], []
    top = _walk(tree, lot, split, warnings, boms)
    direct = [{**row, "qty": exact(row["qty"]), "rate": exact(row["rate"]), "amount": exact(row["qty"] * row["rate"])} for row in top["direct"]]
    leaves = [{"item": r["item"], "item_name": r["item_name"], "uom": r["uom"], "qty": exact(r["qty"]), "rate": exact(r["rate"]),
               "amount": exact(r["value"]), "price": r["price"]} for r in top["leaves"].values()]
    parts = {"material": sum((r["amount"] for r in leaves), ZERO), **{k: sum((op["amount"] * op["shares"][k] for op in top["work"]), ZERO)
                                                                     for k in (*CATEGORIES, "combined")}}
    extra = None
    if overhead:
        hours = sum((op["minutes"] for op in top["work"] if op["own"]), ZERO) / SIXTY
        rate = exact(overhead["rate"])
        extra = {"basis": overhead["basis"], "rate": rate, "source": overhead["source"], "note": overhead["note"],
                 "amount": exact(rate * (hours if overhead["basis"] == BASES[0] else 1))}
    return {"schema": 1, "item": tree["item"], "uom": tree["uom"], "bom": tree["bom"], "lot": lot, "currency": currency,
            "loss_pct": number(tree.get("loss_pct")), "direct": direct, "exploded": leaves, "operations": top["work"],
            "split": split, "split_source": split_source if split else None, "split_note": split_note if split else None,
            "overhead": extra, "composition": {k: exact(v) for k, v in parts.items()}, "total": exact(sum(parts.values(), ZERO)),
            "boms": boms, "warnings": warnings}
