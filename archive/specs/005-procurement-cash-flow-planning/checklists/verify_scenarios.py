"""Recalculate every figure used in scenarios.md. Standard library only; reads and writes nothing."""
from datetime import date, timedelta
from math import ceil

D = date
NEED = [(D(2027, 1, 4), 402), (D(2027, 1, 11), 564), (D(2027, 1, 18), 558),
        (D(2027, 1, 25), 564), (D(2027, 2, 1), 558), (D(2027, 2, 8), 84)]
SUPPLY = [(D(2026, 12, 21), 300), (D(2027, 1, 11), 500)]


def net_rows(need, supply):
    """Same netting idea as the accepted MRP: a supply covers a need dated on or after it."""
    lots, rows = [list(s) for s in sorted(supply)], []
    for day, qty in need:
        for lot in lots:
            if lot[0] <= day and qty:
                take = min(lot[1], qty)
                lot[1] -= take
                qty -= take
        if qty:
            rows.append((day, qty))
    return rows


def shortages(rows, receipts):
    """Daily remaining shortage, grouped as (first day, last day, quantity)."""
    out, day, end = [], rows[0][0], rows[-1][0]
    while day <= end:
        short = max(0, sum(q for d, q in rows if d <= day) - sum(q for d, q in receipts if d <= day))
        if short and out and out[-1][2] == short and out[-1][1] == day - timedelta(1):
            out[-1][1] = day
        elif short:
            out.append([day, day, short])
        day += timedelta(1)
    return [tuple(x) for x in out]


def order_qty(net, moq, pack):
    return ceil(max(net, moq) / pack) * pack


rows = net_rows(NEED, SUPPLY)
assert [q for _, q in rows] == [102, 64, 558, 564, 558, 84]
net = sum(q for _, q in rows)
assert net == 1930

# S1 supplier comparison, all ordered on 21/12/2026
plan = D(2026, 12, 21)
result = {}
for name, price, lead, moq, pack in (("A", 2400, 9, 500, 500), ("B", 2150, 24, 5000, 1000), ("C", 2550, 4, 200, 200)):
    qty, receipt = order_qty(net, moq, pack), plan + timedelta(lead)
    result[name] = (qty, qty - net, receipt, qty * price, rows[0][0] - timedelta(lead), shortages(rows, [(receipt, qty)]))
assert result["A"] == (2000, 70, D(2026, 12, 30), 4_800_000, D(2026, 12, 26), [])
assert result["B"][:5] == (5000, 3070, D(2027, 1, 14), 10_750_000, D(2026, 12, 11))
assert result["B"][5] == [(D(2027, 1, 4), D(2027, 1, 10), 102), (D(2027, 1, 11), D(2027, 1, 13), 166)]
assert result["C"] == (2000, 70, D(2026, 12, 25), 5_100_000, D(2026, 12, 31), [])
assert 102 * 7 + 166 * 3 == 1212

# S1 delay tolerance of A: calendar days before the first shortage
late = next(n for n in range(60) if shortages(rows, [(D(2026, 12, 30) + timedelta(n), 2000)])) - 1
assert late == 5

# S2 split deliveries
assert shortages(rows, [(D(2026, 12, 30), 1000), (D(2027, 1, 25), 1000)]) == []
assert shortages(rows, [(D(2026, 12, 30), 500), (D(2027, 1, 25), 1500)]) == [(D(2027, 1, 18), D(2027, 1, 24), 224)]
assert D(2027, 1, 25) - timedelta(9) == D(2027, 1, 16)

# S1b: supplier C accepts multiples of 10, so it can deliver the exact need
assert order_qty(net, 200, 10) == net and net * 2550 == 4_921_500 and 4_921_500 - 4_800_000 == 121_500

# S3 excess: 1,930 exact need; then 300 real need on 15/02, order stays 2,000
assert 2000 - 1930 == 70 and 70 * 2400 == 168_000
extended = rows + [(D(2027, 2, 15), 300)]
assert sum(q for _, q in extended) == 2230
assert shortages(extended, [(D(2026, 12, 30), 2000)]) == [(D(2027, 2, 15), D(2027, 2, 15), 230)]

# S5 stale: stock rises from 300 to 500
stale = net_rows(NEED, [(plan, 500), (D(2027, 1, 11), 500)])
assert sum(q for _, q in stale) == 1730

# S6-S7 aluminium housing, 10% tax, price 42,000 then 43,000 for the first 200
gross = 46_200
proposal = 455 * gross
po = 300 * gross
assert 455 * 42_000 == 19_110_000 and proposal == 21_021_000 and po == 13_860_000 and 155 * gross == 7_161_000
adv = po * 30 // 100
alloc = 200 * gross * 30 // 100
inv = 200 * 43_000 * 110 // 100
assert (adv, alloc, inv) == (4_158_000, 2_772_000, 9_460_000)
steps = {  # projected, committed, payable, paid
    "approved": (proposal, 0, 0, 0),
    "po300": (proposal - po, po, 0, 0),
    "advance": (proposal - po, po - adv, 0, adv),
    "invoice200": (proposal - po, 100 * gross - (adv - alloc), inv - alloc, adv),
    "pay3m": (proposal - po, 100 * gross - (adv - alloc), inv - alloc - 3_000_000, adv + 3_000_000),
}
variance = 200 * 1000 * 110 // 100
assert variance == 220_000
for name, value in steps.items():
    expect = proposal + (variance if name in ("invoice200", "pay3m") else 0)
    assert sum(value) == expect, name
assert steps["invoice200"] == (7_161_000, 3_234_000, 6_688_000, 4_158_000)
assert steps["pay3m"] == (7_161_000, 3_234_000, 3_688_000, 7_158_000)

# S8 weekly outlook, tax-inclusive
week = {"28/12": proposal * 30 // 100, "04/01": 2_730_000 * 110 // 100, "25/01": 4_800_000 * 110 // 100,
        "01/02": proposal - proposal * 30 // 100, "08/02": 500 * 2400 * 110 // 100}
assert week == {"28/12": 6_306_300, "04/01": 3_003_000, "25/01": 5_280_000, "01/02": 14_714_700, "08/02": 1_320_000}
assert sum(week.values()) == 30_624_000 and proposal + 5_280_000 == 26_301_000
for start, due in ((D(2026, 12, 28), D(2026, 12, 30)), (D(2027, 1, 4), D(2027, 1, 8)),
                   (D(2027, 1, 25), D(2026, 12, 30) + timedelta(30)), (D(2027, 2, 1), D(2027, 1, 4) + timedelta(30)),
                   (D(2027, 2, 8), D(2027, 1, 11) + timedelta(30))):
    assert start.weekday() == 0 and 0 <= (due - start).days < 7

assert sum(week.values()) - week["25/01"] == 25_344_000 and proposal == 21_021_000
assert 21_021_000 + 5_280_000 + 1_320_000 + 3_003_000 == 30_624_000


# S9 invoice schedule: rows are (due, amount, paid on that term, outstanding)
def schedule(outstanding, lines):
    """Returns ({due: amount}, undetermined) without creating any balancing value."""
    if len({d for d, *_ in lines}) == 1 and lines[0][0]:
        return {lines[0][0]: outstanding}, 0
    sound = [(d, o) for d, amount, paid, o in lines if d and 0 <= o <= amount and amount - paid == o]
    total = sum(o for _, _, _, o in lines)
    if total > outstanding:
        return {}, outstanding
    dated = {}
    for due, value in sound:
        if value:
            dated[due] = dated.get(due, 0) + value
    return dated, outstanding - sum(dated.values())


M, f, m = 1_000_000, D(2027, 2, 5), D(2027, 3, 7)
assert schedule(8 * M, [(f, 5 * M, 2 * M, 3 * M), (m, 5 * M, 0, 5 * M)]) == ({f: 3 * M, m: 5 * M}, 0)
assert schedule(8 * M, [(f, 5 * M, 0, 5 * M), (m, 5 * M, 0, 5 * M)]) == ({}, 8 * M)
assert schedule(8 * M, [(f, 3 * M, 0, 3 * M), (m, 4_500_000, 0, 4_500_000)]) == ({f: 3 * M, m: 4_500_000}, 500_000)
assert schedule(8 * M, [(f, 10 * M, 0, 10 * M)]) == ({f: 8 * M}, 0)
assert schedule(8 * M, [(f, 3 * M, 0, 3 * M), (None, 5 * M, 0, 5 * M)]) == ({f: 3 * M}, 5 * M)

# S10 replacement after partial purchase: 455 decided, 400 released, 300 ordered, 55 still required
assert (400 - 300) * gross == 4_620_000 and 55 * gross == 2_541_000
assert po + 100 * gross + 55 * gross == proposal

# S11 planned advance of 30% on the PO of 300, then 2,000,000 actually paid
planned, paid = po * 30 // 100, 2_000_000
assert planned == 4_158_000 and planned - paid == 2_158_000 and po - planned == 9_702_000
assert (planned - paid) + (po - planned) == po - paid == 11_860_000

# S12 exclusive quantity stages
need, requested, ordered, received = 1000, 1000, 1000, 600
stages = (need - requested, requested - ordered, ordered - received, received)
assert stages == (0, 0, 400, 600) and sum(stages) == need

# S13 advance moves from the PO to an invoice: cash paid is unchanged, no second planned advance
cash, moved = planned, 2_772_000
assert cash - moved == 1_386_000 and max(0, planned - cash) == 0 and planned - (cash - moved) == 2_772_000

# S14 verified, pending and advisory lines
pending, advisory, committed, payable = 21_021_000, 5_280_000, 1_320_000, 3_003_000
everything = pending + advisory + committed + payable
assert (everything, everything - pending, everything - advisory, committed + payable) == (
    30_624_000, 9_603_000, 25_344_000, 4_323_000)

print("All scenario figures verified.")
