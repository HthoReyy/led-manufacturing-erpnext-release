"""What a Work Order has cost so far, what it should have cost, and why they differ. Pure: no Frappe, no I/O.

The value that ERPNext posted for the good output is the figure to explain. Nothing is added to it: material
comes from the stock ledger, work is recorded time multiplied by an hour rate, and both are already inside it.
Costs that ERPNext does not hold are reported as missing or as a separate allocation, never as zero.
"""
from collections import defaultdict
from decimal import Decimal

from led_planning.engine.cost_standard import BASES, CATEGORIES, HUNDRED, SIXTY, ZERO
from led_planning.engine.production_readiness import number

TRANSFER, MAKE, USE, UNDO = "Material Transfer for Manufacture", "Manufacture", "Material Consumption for Manufacture", "Disassemble"
NO_OUTPUT, INTERIM, GAPS, ASSUMED, RECORDED = "No output yet", "Interim", "Recorded, with gaps", "Recorded, with assumptions", "Recorded plus estimates"
VARIANCES = ("price", "shared_store", "usage", "abnormal_loss", "outside", "time", "rate", "timing", "not_timed", "other")
KINDS = (*CATEGORIES, "combined")
OUTLIER = Decimal("0.5")
# With one of these the difference from the standard says nothing about a saving or an overrun yet.
OPEN_QUESTIONS = {"open_order", "price_outlier", "shared_store", "repost", "quantity_differs", "time_missing", "time_without_output", "draft_time", "unexplained"}
CENT = Decimal("0.01")


def _div(value, by):
    return value / by if by else None


def movements(entries, ledger):
    """Quantity and value of every stock row of this order, in stock units, from entries that are in force."""
    book = defaultdict(lambda: [ZERO, ZERO])
    for row in ledger:
        for key in ((row["detail"], "in" if number(row["qty"]) > 0 else "out"), (row["detail"], "net")):
            book[key][0] += number(row["qty"])
            book[key][1] += number(row["value"])
    items = defaultdict(lambda: {"issued": [ZERO, ZERO], "returned": [ZERO, ZERO], "made": [ZERO, ZERO], "apart": [ZERO, ZERO], "uom": None, "name": None})
    good, secondary, landed, undone = [ZERO, ZERO], ZERO, ZERO, ZERO
    for entry in entries:
        for row in entry["rows"]:
            into, out = book[row["detail"], "in"], book[row["detail"], "out"]
            target = items[row["item"]]
            if entry["purpose"] == TRANSFER:
                kind = "returned" if entry.get("is_return") else "issued"
                target[kind][0] += into[0]
                target[kind][1] += into[1]
            elif entry["purpose"] in (MAKE, USE) and row["is_finished"]:
                good[0] += into[0]
                good[1] += into[1]
                landed += number(row.get("landed"))
            elif entry["purpose"] in (MAKE, USE) and row.get("secondary"):
                secondary += into[1]
            elif entry["purpose"] in (MAKE, USE):
                kind = "made" if entry["purpose"] == MAKE else "apart"
                target[kind][0] -= out[0]
                target[kind][1] -= out[1]
            elif entry["purpose"] == UNDO and row["is_finished"]:
                undone += abs(book[row["detail"], "net"][0])
            target["uom"], target["name"] = row["uom"], row.get("item_name")
    return {k: v for k, v in items.items() if any(x[0] or x[1] for x in (v["issued"], v["returned"], v["made"], v["apart"]))}, good, secondary, landed, undone


def work(order, operations, cards, entries, good, finished):
    """Recorded time of each operation, and the part that belongs to the good output already in stock."""
    absorbed, loose, other = defaultdict(lambda: ZERO), ZERO, ZERO
    known = {op["name"] for op in operations}
    for entry in entries:
        if entry["purpose"] != MAKE:
            continue
        for row in entry["additional"]:
            amount = number(row["amount"])
            if not row["operating"] or row.get("corrective"):
                other += amount
            elif row.get("operation") in known:
                absorbed[row["operation"]] += amount
            else:
                loose += amount
    rows = []
    for op in operations:
        mine = [c for c in cards if c["operation_id"] == op["name"] and not c.get("corrective")]
        done = [c for c in mine if c["docstatus"] == 1]
        minutes = sum((number(c["minutes"]) for c in done), ZERO)
        cost = sum((number(c["minutes"]) * number(c["rate"]) / SIXTY for c in done), ZERO)
        completed = sum((number(c["completed"]) for c in done), ZERO)
        need = good * (number(op.get("output")) / number(order["qty"]) if number(op.get("output")) and number(order["qty"]) else 1)
        if not minutes:
            part = None
        elif completed:
            part = min(Decimal(1), need / completed)
        else:
            part = Decimal(1) if finished else None
        rows.append({**{k: op.get(k) for k in ("name", "item", "operation", "workstation")}, "minutes": minutes, "cost": cost, "completed": completed,
                     "rate": _div(cost * SIXTY, minutes), "part": part, "absorbed": absorbed[op["name"]],
                     "output_minutes": None if part is None else minutes * part, "output_cost": None if part is None else cost * part,
                     "waiting_cost": None if part is None else cost * (1 - part),
                     "draft_minutes": sum((number(c["minutes"]) for c in mine if c["docstatus"] == 0), ZERO), "cards": [c["name"] for c in mine]})
    return rows, loose, other


def _materials(standard, items, good, separate, abnormal, loss):
    rows = []
    lines = {line["item"]: line for line in standard}
    for item in [*lines, *(i for i in items if i not in lines)]:
        line, used = lines.get(item), items.get(item)
        qty, value = (used["made"][0] + (used["apart"][0] if separate else ZERO), used["made"][1] + (used["apart"][1] if separate else ZERO)) if used else (ZERO, ZERO)
        if not line and not qty and not value:
            continue
        issue = _div(used["issued"][1], used["issued"][0]) if used else None
        row = {"item": item, "item_name": (line or {}).get("item_name") or (used or {}).get("name"), "uom": (line or {}).get("uom") or used["uom"],
               "made_item": bool(line and line.get("bom")), "used_qty": qty, "used_value": value, "used_rate": _div(value, qty), "issue_rate": issue,
               "standard_qty": None, "standard_rate": None, "standard_value": None, "price": ZERO, "shared_store": ZERO, "usage": ZERO,
               "abnormal_loss": ZERO, "outside": ZERO}
        if line:
            per, rate = number(line["qty"]), number(line["rate"])
            allowed, lost = per * good, per * (1 - loss / HUNDRED) * abnormal
            basis = issue if issue is not None and qty else row["used_rate"]
            row.update(standard_qty=allowed, standard_rate=rate, standard_value=allowed * rate, usage=(qty - allowed - lost) * rate, abnormal_loss=lost * rate,
                       price=(basis - rate) * qty if qty else ZERO, shared_store=value - basis * qty if qty else ZERO)
        else:
            row["outside"] = value
        row["difference"] = value - (row["standard_value"] or ZERO)
        rows.append(row)
    return rows


def _operations(standard, rows, good):
    """Standard and recorded work, matched by the product of the BOM level and the operation name."""
    plan, real = {}, {}
    for op in standard:
        target = plan.setdefault((op["item"], op["operation"]), {"minutes": ZERO, "amount": ZERO, "shares": op["shares"], "workstation": op["workstation"], "own": op["own"]})
        target["minutes"] += number(op["minutes"])
        target["amount"] += number(op["amount"])
    for op in rows:
        target = real.setdefault((op["item"], op["operation"]), {"timed": True, "minutes": ZERO, "cost": ZERO, "absorbed": ZERO, "workstation": op["workstation"], "cards": [],
                                                                  "all_minutes": ZERO})
        target["timed"] = target["timed"] and op["output_minutes"] is not None
        target["minutes"] += op["output_minutes"] or ZERO
        target["cost"] += op["output_cost"] or ZERO
        target["absorbed"] += op["absorbed"]
        target["all_minutes"] += op["minutes"]
        target["cards"] += op["cards"]
    found = []
    for key in [*plan, *(k for k in real if k not in plan)]:
        std, act = plan.get(key), real.get(key)
        minutes = std["minutes"] * good if std else ZERO
        value = std["amount"] * good if std else ZERO
        rate = _div(std["amount"] * SIXTY, std["minutes"]) if std else None
        row = {"item": key[0], "operation": key[1], "workstation": (act or std)["workstation"], "own": std["own"] if std else True, "in_standard": bool(std),
               "standard_minutes": minutes if std else None, "standard_rate": rate, "standard_value": value if std else None,
               "shares": std["shares"] if std else {**dict.fromkeys(CATEGORIES, ZERO), "combined": Decimal(1)},
               "timed": bool(act and act["timed"]), "minutes": None, "rate_used": None, "value": None, "absorbed": act["absorbed"] if act else ZERO,
               "all_minutes": act["all_minutes"] if act else ZERO, "cards": act["cards"] if act else [],
               "time": ZERO, "rate": ZERO, "timing": ZERO, "not_timed": ZERO, "outside": ZERO}
        if row["timed"]:
            used = _div(act["cost"] * SIXTY, act["minutes"])
            row.update(minutes=act["minutes"], rate_used=used, value=act["cost"], timing=act["absorbed"] - act["cost"])
            if std and rate is not None:
                row["time"] = (act["minutes"] - minutes) * rate / SIXTY
                row["rate"] = act["cost"] - act["minutes"] * rate / SIXTY
            else:
                row["outside"] = act["cost"] - value
        else:
            row["not_timed"] = row["absorbed"] - value
        found.append(row)
    return found


def evaluate(facts, standard=None):
    """Recorded value, work in process, bridge from standard to recorded value, and what is missing."""
    order, entries = facts["order"], facts["entries"]
    items, (good, value), secondary, landed, undone = movements(entries, facts["ledger"])
    finished = order["status"] == "Completed"
    planned, loss = number(order["qty"]), number(order.get("process_loss"))
    operations, loose, other = work(order, facts["operations"], facts["cards"], entries, good, finished)
    made = sum((v["made"][1] for v in items.values()), ZERO)
    apart = sum((v["apart"][1] for v in items.values()), ZERO)
    absorbed = sum((op["absorbed"] for op in operations), ZERO) + loose
    tolerance = CENT * (len(facts["ledger"]) + 1)
    native = value - (made + absorbed + other + landed - secondary)
    carried = bool(apart) and abs(native) > tolerance and abs(native - apart) <= tolerance
    if carried:
        native -= apart
    issues = _issues(facts, order, items, operations, loose, good, undone, finished, apart, carried)

    open_units = max(ZERO, planned - good - loss) if not finished else ZERO
    waiting = []
    for item, row in items.items():
        left = row["issued"][0] - row["returned"][0] - row["made"][0] - row["apart"][0]
        if row["issued"][0] and left > 0:
            rate = row["issued"][1] / row["issued"][0]
            waiting.append({"item": item, "uom": row["uom"], "issued": row["issued"][0], "returned": row["returned"][0], "used": row["made"][0] + row["apart"][0],
                            "qty": left, "rate": rate, "value": left * rate})
    timed = [op for op in operations if op["minutes"]]
    process = {"units": open_units, "materials": waiting, "material_value": sum((w["value"] for w in waiting), ZERO),
               "work_value": sum((op["waiting_cost"] or ZERO for op in timed), ZERO),
               "unassigned_work": sum((op["cost"] for op in timed if op["part"] is None), ZERO), "separate_use": ZERO if finished or carried else apart,
               "ledger_value": sum((v["issued"][1] - v["returned"][1] - v["made"][1] - v["apart"][1] for v in items.values() if v["issued"][0]), ZERO)}
    if waiting and facts.get("others"):
        issues.append({"code": "shared_process", "level": "warning", "count": facts["others"]})
    process["value"] = process["material_value"] + process["work_value"] + process["unassigned_work"] + process["separate_use"]
    recorded = {"good": good, "value": value, "unit": _div(value, good), "material": made + (apart if carried else ZERO), "work": absorbed,
                "other": other + landed - secondary, "residual": native, "separate_use": ZERO if carried else apart,
                "issued": sum((v["issued"][1] for v in items.values()), ZERO), "returned": sum((v["returned"][1] for v in items.values()), ZERO),
                "work_recorded": sum((op["cost"] for op in operations), ZERO)}
    result = {"recorded": recorded, "process": process, "operations": operations, "issues": issues, "comparison": None}
    if standard and good and not undone:
        result["comparison"] = compare(order, standard, items, operations, loose, recorded, good, loss, finished, carried, apart, facts.get("inside") or {})
        issues += _standard_issues(standard, result["comparison"], tolerance)
    elif not standard:
        issues.append({"code": "no_baseline", "level": "missing"})
    missing = any(i["level"] == "missing" for i in issues)
    assumed = any(i["code"].startswith("assumed") for i in issues)
    result["conclusive"] = bool(result["comparison"]) and not OPEN_QUESTIONS & {i["code"] for i in issues}
    result["state"] = NO_OUTPUT if not good else INTERIM if not finished else GAPS if missing else ASSUMED if assumed else RECORDED
    return result


def compare(order, standard, items, operations, loose, recorded, good, loss, finished, carried, apart, inside):
    lines = standard["exploded"] if order.get("multi_level") else standard["direct"]
    plan = [op for op in standard["operations"] if order.get("multi_level") or op["own"]]
    normal = number(standard.get("loss_pct")) / HUNDRED
    abnormal = max(ZERO, loss - normal * (good + loss))
    separate = carried or finished
    materials = _materials(lines, items, good, separate, abnormal, number(standard.get("loss_pct")))
    steps = _operations(plan, operations, good)
    total = {key: sum((row.get(key, ZERO) for row in (*materials, *steps)), ZERO) for key in VARIANCES}
    total["not_timed"] += loose
    total["other"] = recorded["other"] - (apart if separate and not carried else ZERO)
    expected = sum((r["standard_value"] or ZERO for r in (*materials, *steps)), ZERO)
    kinds = {kind: {"standard": sum((s["standard_value"] or ZERO) * number(s["shares"][kind]) for s in steps),
                    "recorded": sum(((s["value"] if s["timed"] else s["absorbed"]) or ZERO) * number(s["shares"][kind]) for s in steps),
                    "time": sum(s["time"] * number(s["shares"][kind]) for s in steps)} for kind in KINDS}
    explained = sum(total.values(), ZERO)
    side = lambda planned, real: {"standard": planned, "recorded": real, "difference": None if real is None else real - planned}
    groups = {"material": side(sum((m["standard_value"] or ZERO for m in materials), ZERO), sum((m["used_value"] for m in materials), ZERO)),
              "work": side(sum((s["standard_value"] or ZERO for s in steps), ZERO), sum((s["absorbed"] for s in steps), ZERO) + loose), "other": side(ZERO, total["other"])}
    return {"materials": materials, "operations": steps, "variances": total, "groups": groups,
            "levels": _levels(standard, plan, materials, groups, good, inside, side), "standard": expected, "standard_unit": expected / good,
            "difference": recorded["value"] - expected, "unexplained": recorded["value"] - expected - explained, "kinds": kinds,
            "abnormal_units": abnormal, "allocation": _allocation(standard.get("overhead"), steps, good)}


def _levels(standard, plan, materials, groups, good, inside, side):
    """The same totals with the work inside sub-assemblies taken out of the material. It is moved, never added.

    `inside` holds the work in one unit of a sub-assembly when the ledger proves which Work Orders made it.
    """
    made = [m for m in materials if m["made_item"]]
    if not made:
        return None
    planned = sum((number(op["amount"]) for op in standard["operations"] if op not in plan), ZERO) * good
    real = ZERO
    for line in made:
        found = inside.get(line["item"])
        if line["used_qty"] and not found:
            real = None
            break
        real += line["used_qty"] * number(found["unit"]) if found else ZERO
    material = groups["material"]
    return {"material": side(material["standard"] - planned, None if real is None else material["recorded"] - real), "inside": side(planned, real), "work": groups["work"]}


def _allocation(rule, steps, good):
    """Overhead by the rule of the baseline. It is not in the stock value and is never mixed into it."""
    if not rule:
        return None
    rate, own = number(rule["rate"]), [s for s in steps if s["own"]]
    if rule["basis"] == BASES[0]:
        plan = rate * sum((s["standard_minutes"] or ZERO for s in own), ZERO) / SIXTY
        real = rate * sum((s["minutes"] for s in own), ZERO) / SIXTY if own and all(s["timed"] for s in own) else None
    else:
        plan = real = rate * good
    return {"basis": rule["basis"], "rate": rate, "source": rule["source"], "note": rule["note"], "standard": plan, "applied": real,
            "difference": None if real is None else real - plan}


def _issues(facts, order, items, operations, loose, good, undone, finished, apart, carried):
    found = []
    add = lambda code, level, **values: found.append({"code": code, "level": level, **values})
    if not finished:
        add("open_order", "warning", planned=number(order["qty"]), good=good)
    for op in operations:
        if not op["minutes"] and (good or op["absorbed"]):
            add("time_missing", "missing", operation=op["operation"], planned_cost=op["absorbed"])
        elif op["part"] is None and op["minutes"]:
            add("time_without_output", "missing", operation=op["operation"])
        elif finished and op["part"] is not None and op["part"] < 1:
            add("time_not_absorbed", "warning", operation=op["operation"], value=op["waiting_cost"])
        if op["draft_minutes"]:
            add("draft_time", "missing", operation=op["operation"], minutes=op["draft_minutes"])
    redo = sum((number(c["minutes"]) * number(c["rate"]) / SIXTY for c in facts["cards"] if c.get("corrective") and c["docstatus"] == 1), ZERO)
    if redo:
        add("corrective_work", "warning", value=redo)
    if loose:
        add("planned_work", "missing", value=loose)
    if undone:
        add("disassembled", "missing", qty=undone)
    if apart and not carried:
        add("separate_use", "warning", value=apart)
    if finished:
        for item, row in items.items():
            left = row["issued"][0] - row["returned"][0] - row["made"][0] - row["apart"][0]
            if row["issued"][0] and left > 0:
                add("material_left", "warning", item=item, qty=left, uom=row["uom"])
    if facts.get("cancelled"):
        add("cancelled", "info", count=facts["cancelled"])
    if facts.get("repost"):
        add("repost", "missing", count=facts["repost"])
    if number(order.get("produced")) - number(order.get("disassembled")) != good:
        add("quantity_differs", "missing", order=number(order.get("produced")), ledger=good)
    return found


def _standard_issues(standard, comparison, tolerance):
    found = []
    add = lambda code, level, **values: found.append({"code": code, "level": level, **values})
    steps = comparison["operations"]
    if any(number(s["shares"]["combined"]) for s in steps):
        add("combined_rate", "missing")
    if standard.get("split_source") == "Assumption":
        add("assumed_split", "warning", note=standard.get("split_note"))
    rule = comparison["allocation"]
    if not rule:
        add("overhead_missing", "missing")
    elif rule["source"] == "Assumption":
        add("assumed_overhead", "warning", note=rule["note"])
    far = [m["item"] for m in comparison["materials"] if m["standard_rate"] and m["used_qty"]
           and abs((m["issue_rate"] if m["issue_rate"] is not None else m["used_rate"]) - m["standard_rate"]) > OUTLIER * m["standard_rate"]]
    if far:
        add("price_outlier", "warning", items=far)
    if abs(comparison["variances"]["shared_store"]) > tolerance:
        add("shared_store", "warning", value=comparison["variances"]["shared_store"],
            items=[m["item"] for m in comparison["materials"] if abs(m["shared_store"]) > tolerance])
    if comparison["levels"] and comparison["levels"]["inside"]["recorded"] is None:
        add("inside_unknown", "info")  # The total and its reasons are complete; only the second view is not.
    for line in comparison["materials"]:
        if line["standard_rate"] is None:
            add("outside_material", "warning", item=line["item"])
    if comparison["abnormal_units"]:
        add("abnormal_loss", "warning", qty=comparison["abnormal_units"])
    if abs(comparison["unexplained"]) > tolerance:
        add("unexplained", "missing", value=comparison["unexplained"])
    return found
