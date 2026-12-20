"""Expected purchasing payments from proposals, orders, invoices and payments.

Pure calculation on rows that the adapter already authorized. Every amount enters
one category. Documents are connected by their recorded references only, never by
supplier, amount or date. Amounts are Decimal in Company currency, tax included
unless an entry says "before tax".
"""

from datetime import date, timedelta
from decimal import Decimal

from led_planning.engine.procurement import money, text

ZERO = Decimal(0)
DUE, PROJECTED, ASSUMED, UNDATED = "Actual due date", "Projected date", "Planning assumption", "Date not determined"
BEFORE_TAX = "Tax not determined; amount before tax"


def spread(amount, weights):
    """Divide an amount in proportion; the last part takes the rounding."""
    total = sum(weights, ZERO)
    if not total or not amount:
        return [ZERO for _ in weights]
    parts = [money(amount * weight / total) for weight in weights[:-1]]
    return [*parts, amount - sum(parts, ZERO)]


def _entry(category, amount, day, basis, row, **extra):
    return {"category": category, "amount": amount, "date": day, "basis": basis if day else UNDATED, "supplier": row["supplier"],
            "document_type": row["document_type"], "document": row["name"], "item": row.get("item"), "taxed": True, "note": None,
            "verified": True, "releasable": True, **extra}


def _by_terms(schedule, terms, invoice_date, amount):
    """Native terms on the expected invoice date. Uncovered money stays undated."""
    if not terms or not invoice_date:
        return [(None, amount)]
    rows = schedule(terms, invoice_date, amount)
    return [(day, value) for day, value in rows if value] + (
        [(None, amount - sum((v for _, v in rows), ZERO))] if sum((v for _, v in rows), ZERO) != amount else [])


# Proposals -------------------------------------------------------------------

def remaining_quantity(row):
    """Quantity that is still expected to be ordered under one proposal."""
    if row["closed"]:
        return max(ZERO, row["requested_qty"] - row["ordered_qty"])
    if row["ordered_qty"] >= row["required_qty"]:
        return ZERO
    return max(ZERO, row["order_qty"] - row["ordered_qty"])


def _projected(row, schedule):
    quantity = remaining_quantity(row)
    if not quantity:
        return []
    price = row["unit_gross"] if row["unit_gross"] is not None else row["unit_net"]
    flags = {"taxed": row["unit_gross"] is not None, "verified": row["closed"] or row["verified"], "releasable": row["releasable"],
             "checked_on": row.get("checked_on"), "note": "Released, not ordered" if row["closed"] else None}
    entries, left = [], quantity
    # Earlier deliveries are ordered first, so the open quantity sits in the later ones.
    for line in sorted(row["deliveries"], key=lambda x: (x["order_date"], x["receipt_date"] or date.max), reverse=True):
        part = min(left, line["qty"])
        left -= part
        if not part:
            continue
        value = money(part * price)
        advance = money(value * row["advance_percent"] / 100) if row["advance_percent"] else ZERO
        if advance:
            entries.append(_entry("projected", advance, line["order_date"], ASSUMED, row, part="Planned advance", **flags))
        entries += [_entry("projected", amount, day, PROJECTED, row, part="By payment terms", **flags)
                    for day, amount in _by_terms(schedule, row["terms"], line["receipt_date"], value - advance)]
    return entries


# Orders ----------------------------------------------------------------------

def _order_position(order, payments):
    """Open value and the separate facts about its advance."""
    price = [r["unit_gross"] if order["taxed"] else r["unit_net"] for r in order["rows"]]
    open_rows = [ZERO if order["closed"] else money(max(ZERO, r["qty"] - r["invoiced_qty"]) * p) for r, p in zip(order["rows"], price)]
    # The native PO keeps the historical advance even after a transfer to an invoice.
    unclear = payments is None and bool(order["advance_paid"]) and any(r["invoiced_qty"] for r in order["rows"])
    if payments is None:
        on_order, moved = order["advance_paid"], None
    else:
        on_order = sum((p["amount"] for p in payments if p["doctype"] == "Purchase Order" and p["name"] == order["name"]), ZERO)
        moved = sum((p["amount"] for p in payments if p["doctype"] == "Purchase Invoice" and p["advance_order"] == order["name"]), ZERO)
    value = sum(open_rows, ZERO)
    committed = ZERO if unclear else max(ZERO, value - on_order)
    cash = None if moved is None else on_order + moved
    planned = order["planned_advance"]
    expected = ZERO
    if planned and cash is not None and order["has_invoice"] is False:
        expected = min(committed, max(ZERO, planned - cash))
    return {"open_rows": open_rows, "open": value, "committed": committed, "on_order": on_order, "moved": moved, "cash": cash,
            "planned": planned, "expected_advance": expected, "above_open": ZERO if unclear else max(ZERO, on_order - value), "unclear": value if unclear else ZERO}


def _committed(order, position, schedule):
    flags = {"taxed": order["taxed"], "note": "Different supplier than approved" if order.get("other_supplier") else None}
    entries, advance = [], position["expected_advance"]
    if advance:
        entries.append(_entry("committed", advance, order["order_date"], ASSUMED, order, part="Planned advance", **flags))
    for row, amount in zip(order["rows"], spread(position["committed"] - advance, position["open_rows"])):
        if amount:
            entries += [_entry("committed", value, day, PROJECTED, order, part="By payment terms", **{**flags, "item": row["item"]})
                        for day, value in _by_terms(schedule, order["terms"], row["receipt_date"], amount)]
    return entries


# Invoices --------------------------------------------------------------------

def invoice_dates(outstanding, rows):
    """Dated and undated parts of an invoice balance. Nothing is moved to fit."""
    live = [r for r in rows if r["outstanding"] > 0]
    if rows and all(r["due_date"] for r in rows) and len({r["due_date"] for r in rows}) == 1:
        return [(rows[0]["due_date"], outstanding)]
    if sum((r["outstanding"] for r in live), ZERO) > outstanding:
        return [(None, outstanding)]
    dated = [(r["due_date"], r["outstanding"]) for r in live
             if r["due_date"] and r["amount"] - r["paid"] - r["discount"] == r["outstanding"]]
    rest = outstanding - sum((amount for _, amount in dated), ZERO)
    return dated + ([(None, rest)] if rest else [])


# Reconciliation --------------------------------------------------------------

def _components(orders, invoices, proposals):
    """Groups of documents connected by recorded references."""
    parent = {}

    def find(key):
        parent.setdefault(key, key)
        while parent[key] != key:
            key = parent[key]
        return key

    for order in orders:
        find(("o", order["name"]))
    for proposal in proposals:
        find(("p", proposal["name"]))
        for link in proposal["links"]:
            parent[find(("p", proposal["name"]))] = find(("o", link["order"]))
    for invoice in invoices:
        find(("i", invoice["name"]))
        for row in invoice["rows"]:
            if row["order"]:
                parent[find(("i", invoice["name"]))] = find(("o", row["order"]))
    groups = {}
    for kind, rows in (("o", orders), ("p", proposals), ("i", invoices)):
        for row in rows:
            groups.setdefault(find((kind, row["name"])), {"o": [], "p": [], "i": []})[kind].append(row)
    return list(groups.values())


def reconcile(group, positions, entries, payments, settlements):
    """Explain the difference between planned and actual value of connected documents."""
    names = {("Purchase Order", o["name"]) for o in group["o"]} | {("Purchase Invoice", i["name"]) for i in group["i"]}
    proposals = {p["name"] for p in group["p"]}
    if any(not o["taxed"] for o in group["o"]) or any(p["unit_gross"] is None for p in group["p"]):
        return {"documents": sorted(n for _, n in names), "proposals": sorted(proposals), "status": "Tax not determined"}
    order_rows = {r["name"]: r for o in group["o"] for r in o["rows"]}
    closed = {r["name"] for o in group["o"] if o["closed"] for r in o["rows"]}
    linked = {}
    original = price = tax = quantity = ZERO
    for p in group["p"]:
        ordered = ZERO
        for link in p["links"]:
            row = order_rows.get(link["row"])
            if not row:
                continue
            ordered += link["qty"]
            linked[link["row"]] = linked.get(link["row"], ZERO) + link["qty"]
            price += (row["unit_net"] - p["unit_net"]) * link["qty"]
            tax += ((row["unit_gross"] - row["unit_net"]) - (p["unit_gross"] - p["unit_net"])) * link["qty"]
        original += (ordered + (ZERO if p["review"] else remaining_quantity(p))) * p["unit_gross"]
    invoiced = {}
    for invoice in group["i"]:
        net = sum((r["net"] for r in invoice["rows"]), ZERO)
        extra = invoice["total"] - net
        for row in invoice["rows"]:
            base = order_rows.get(row["order_row"])
            row_tax = extra * row["net"] / net if net else ZERO
            if not base:
                original += row["net"] + row_tax
                continue
            invoiced[row["order_row"]] = invoiced.get(row["order_row"], ZERO) + row["qty"]
            price += row["net"] - base["unit_net"] * row["qty"]
            tax += row_tax - (base["unit_gross"] - base["unit_net"]) * row["qty"]
    for name, row in order_rows.items():
        original += max(ZERO, row["qty"] - linked.get(name, ZERO)) * row["unit_gross"]
        difference = invoiced.get(name, ZERO) - row["qty"]
        if difference > 0 or name in closed:
            quantity += difference * row["unit_gross"]
    now = {kind: sum((e["amount"] for e in entries if e["category"] == kind and (
        (e["document_type"], e["document"]) in names or e["document"] in proposals)), ZERO) for kind in ("projected", "committed", "payable")}
    now["paid"] = sum((p["amount"] for p in payments if (p["doctype"], p["name"]) in names), ZERO)
    now["other"] = sum((s["amount"] for s in settlements if s["invoice"] in {i["name"] for i in group["i"]}), ZERO)
    above = sum((positions[o["name"]]["above_open"] for o in group["o"]), ZERO)
    expected = money(original) + money(price) + money(tax) + money(quantity)
    rest = money(sum(now.values(), ZERO) - above - expected)
    rounding = rest if abs(rest) <= 1 * max(1, len(names)) else ZERO
    return {"documents": sorted(n for _, n in names), "proposals": sorted(proposals), "status": "Reconciled" if rest == rounding and not above else "Unresolved",
            "original": money(original), "price_variance": money(price), "tax_variance": money(tax), "quantity_variance": money(quantity),
            "rounding": rounding, "total_now": money(sum(now.values(), ZERO)), **now, "unresolved": rest - rounding + above}


# Projection ------------------------------------------------------------------

def project(*, today, last, proposals=None, orders=None, invoices=None, payments=None, settlements=(), deposits=(), schedule,
            paid_from=None, paid_to=None):
    """Categories, weeks and totals. None means the user may not read that category."""
    entries, review, unresolved, advances, positions = [], [], [], [], {}
    for row in proposals or ():
        if row["review"]:
            price = row["unit_gross"] if row["unit_gross"] is not None else row["unit_net"]
            review.append({"document": row["name"], "supplier": row["supplier"], "item": row.get("item"), "reason": row["review"],
                           "amount": money(remaining_quantity(row) * price), "taxed": row["unit_gross"] is not None})
        else:
            entries += _projected(row, schedule)
    for order in orders or ():
        position = positions[order["name"]] = _order_position(order, payments)
        entries += _committed(order, position, schedule)
        if position["cash"] is not None and (position["cash"] or position["planned"]):
            advances.append({"order": order["name"], "supplier": order["supplier"], "planned": position["planned"], "cash_paid": position["cash"],
                "on_order": position["on_order"], "on_invoices": position["moved"], "expected": position["expected_advance"]})
        if position["above_open"]:
            unresolved.append({"document": order["name"], "supplier": order["supplier"], "amount": position["above_open"],
                               "reason": "The advance is above the value not yet invoiced."})
        if position["unclear"]:
            unresolved.append({"document": order["name"], "supplier": order["supplier"], "amount": position["unclear"],
                               "reason": "An advance may already be on an invoice. Payment access is needed to determine the open commitment.",
                               "excluded_from": "committed"})
        if payments is not None and position["cash"] != order["advance_paid"]:
            unresolved.append({"document": order["name"], "supplier": order["supplier"], "amount": order["advance_paid"] - position["cash"],
                               "reason": "Payment Entry references differ from the advance recorded on the order."})
    for invoice in invoices or ():
        if invoice["outstanding"] < 0 or invoice["is_return"]:
            if invoice["outstanding"]:
                unresolved.append({"document": invoice["name"], "supplier": invoice["supplier"], "amount": invoice["outstanding"],
                                   "reason": "Open supplier credit. It is not deducted from other payments."})
        elif invoice["outstanding"]:
            entries += [_entry("payable", amount, day, DUE, invoice, part="Invoice balance",
                               note=None if invoice["rows"] and all(r["order"] for r in invoice["rows"]) else "Invoice without a purchase order")
                        for day, amount in invoice_dates(invoice["outstanding"], invoice["schedule"])]
        if payments is not None and not invoice["is_return"]:
            settled = sum((p["amount"] for p in payments if p["doctype"] == "Purchase Invoice" and p["name"] == invoice["name"]), ZERO)
            other = sum((s["amount"] for s in settlements if s["invoice"] == invoice["name"]), ZERO)
            gap = invoice["total"] - invoice["outstanding"] - settled - other
            if gap:
                unresolved.append({"document": invoice["name"], "supplier": invoice["supplier"], "amount": gap,
                                   "reason": "The invoice balance is not explained by its payments and settlements."})
    rights = {"projected": proposals is not None, "committed": orders is not None, "payable": invoices is not None, "paid": payments is not None}
    result = summarize(entries, today, last, rights)
    result["incomplete_committed"] = any(position["unclear"] for position in positions.values())
    if result["incomplete_committed"]:
        result["complete"] = False
    period = [p for p in payments or () if (not paid_from or p["date"] >= paid_from) and (not paid_to or p["date"] <= paid_to)]
    result.update({"paid": sum((p["amount"] for p in period), ZERO) if rights["paid"] else None, "payments": period,
        "unallocated": list(deposits) if rights["paid"] else None, "other_settlements": list(settlements) if rights["paid"] and rights["payable"] else None,
        "review": review, "unresolved": unresolved, "advances": advances, "reconciliation": None})
    if all(rights.values()):
        groups = _components(orders, [i for i in invoices if not i["is_return"]], [p for p in proposals if p["links"]])
        result["reconciliation"] = [reconcile(g, positions, entries, payments, settlements) for g in groups if g["o"] or g["i"]]
    return result


def summarize(entries, today, last, rights):
    """Separate lines, four totals and weeks of future cash."""
    def total(rows):
        return sum((e["amount"] for e in rows), ZERO)

    taxed = [e for e in entries if e["taxed"]]
    own = {kind: [e for e in taxed if e["category"] == kind] for kind in ("projected", "committed", "payable")}
    lines = {"projected_verified": [e for e in own["projected"] if e["verified"] and e["releasable"]],
             "projected_pending": [e for e in own["projected"] if not e["verified"] and e["releasable"]],
             "projected_advisory": [e for e in own["projected"] if not e["releasable"]],
             "projected_advisory_pending": [e for e in own["projected"] if not e["releasable"] and not e["verified"]],
             "committed": own["committed"], "payable": own["payable"]}
    shown = {key: total(rows) if rights[key.split("_")[0]] else None for key, rows in lines.items()}
    before = [e for e in entries if not e["taxed"]]
    whole = rights["projected"] and rights["committed"] and rights["payable"] and not before
    # An entry leaves once, also when it is both pending and advisory.
    views = {"everything": lambda e: True, "without_pending": lambda e: e["verified"], "without_advisory": lambda e: e["releasable"],
             "without_both": lambda e: e["verified"] and e["releasable"]}
    totals = {key: total(e for e in taxed if keep(e)) if whole else None for key, keep in views.items()}
    weeks = {}
    for entry in taxed:
        day = entry["date"]
        entry["bucket"] = ("undetermined" if not day else "overdue" if day < today else "later" if day > last
                           else str(day - timedelta(days=day.weekday())))
        week = weeks.setdefault(entry["bucket"], {"bucket": entry["bucket"], "projected": ZERO, "advisory": ZERO, "pending": ZERO,
                                                  "committed": ZERO, "payable": ZERO, "total": ZERO})
        week[entry["category"]] += entry["amount"]
        week["total"] += entry["amount"]
        if entry["category"] == "projected":
            week["advisory"] += ZERO if entry["releasable"] else entry["amount"]
            week["pending"] += ZERO if entry["verified"] else entry["amount"]
    order = {"overdue": "0", "later": "8", "undetermined": "9"}
    for entry in before:
        entry["bucket"] = "before_tax"
    return {"entries": entries, "lines": shown, "totals": totals, "rights": rights,
            "weeks": sorted(weeks.values(), key=lambda w: order.get(w["bucket"], "1" + w["bucket"])),
            "before_tax": {kind: total(e for e in before if e["category"] == kind) for kind in ("projected", "committed") if rights[kind]},
            "undetermined": total(e for e in taxed if not e["date"]), "complete": whole}


def plain(value):
    """JSON-safe copy: decimals as text, dates as ISO."""
    if isinstance(value, dict):
        return {key: plain(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [plain(item) for item in value]
    return text(value) if isinstance(value, Decimal) else str(value) if isinstance(value, date) else value
