"""Numerical scenarios S6 to S14 of Feature 005 and their exceptions."""
from datetime import date, timedelta
from decimal import Decimal as D
import unittest

from led_planning.engine.payment_projection import invoice_dates, plain, project

TODAY, LAST = date(2026, 12, 21), date(2027, 3, 31)
NET30 = "net30"


def schedule(terms, day, amount):
    return [(day + timedelta(days=30), amount)]


def proposal(name="P1", **changes):
    row = {"name": name, "document_type": "LED Procurement Proposal", "supplier": "Housing", "item": "HOUSING", "closed": False,
        "verified": True, "releasable": True, "review": None, "unit_net": D(42000), "unit_gross": D(46200), "order_qty": D(455),
        "required_qty": D(455), "requested_qty": D(0), "ordered_qty": D(0), "advance_percent": D(0), "terms": NET30, "links": [],
        "deliveries": [{"order_date": date(2026, 12, 30), "receipt_date": date(2027, 1, 4), "qty": D(455)}]}
    return {**row, **changes}


def order(name="PO-1", qty=300, invoiced=0, **changes):
    unit = changes.pop("unit", D(42000))
    row = {"name": name, "document_type": "Purchase Order", "supplier": "Housing", "order_date": date(2026, 12, 30), "closed": False,
        "taxed": True, "advance_paid": D(0), "planned_advance": D(0), "has_invoice": bool(invoiced), "terms": NET30,
        "rows": [{"name": name + "-r", "item": "HOUSING", "qty": D(qty), "invoiced_qty": D(invoiced), "unit_net": unit,
                  "unit_gross": unit * D("1.1"), "receipt_date": date(2027, 1, 4)}]}
    return {**row, **changes}


def invoice(name="PI-1", total=9460000, outstanding=9460000, qty=200, net=8600000, po="PO-1", **changes):
    row = {"name": name, "document_type": "Purchase Invoice", "supplier": "Housing", "total": D(total), "outstanding": D(outstanding),
        "is_return": False, "rows": [{"order": po, "order_row": po and po + "-r", "qty": D(qty), "net": D(net)}],
        "schedule": [{"due_date": date(2027, 2, 3), "amount": D(total), "paid": D(0), "discount": D(0), "outstanding": D(outstanding)}]}
    return {**row, **changes}


def payment(amount, doctype="Purchase Order", name="PO-1", advance_order=None, day=TODAY):
    return {"entry": "PE", "date": day, "doctype": doctype, "name": name, "amount": D(amount), "advance_order": advance_order}


def run(**changes):
    given = {"proposals": [], "orders": [], "invoices": [], "payments": [], **changes}
    return project(today=given.pop("today", TODAY), last=given.pop("last", LAST), schedule=schedule, **given)


def link(qty, po="PO-1"):
    return [{"order": po, "row": po + "-r", "qty": D(qty)}]


class Projection(unittest.TestCase):
    def figures(self, result):
        lines = result["lines"]
        return tuple(int(v) for v in (lines["projected_verified"], lines["committed"], lines["payable"], result["paid"]))

    def test_s6_partial_linkage(self):
        result = run(proposals=[proposal(ordered_qty=D(300), requested_qty=D(300), links=link(300))], orders=[order()])
        self.assertEqual(self.figures(result), (7161000, 13860000, 0, 0))
        self.assertEqual(result["totals"]["everything"], 21021000)
        self.assertEqual(result["reconciliation"][0]["status"], "Reconciled")

    def test_s7_every_step_reconciles(self):
        done = proposal(ordered_qty=D(300), requested_qty=D(300), links=link(300))
        advance = payment(4158000)
        split = [payment(1386000), payment(2772000, "Purchase Invoice", "PI-1", "PO-1")]
        steps = [
            (run(proposals=[proposal()]), (21021000, 0, 0, 0), None),
            (run(proposals=[done], orders=[order(advance_paid=D(4158000))], payments=[advance]), (7161000, 9702000, 0, 4158000), 0),
            (run(proposals=[done], orders=[order(invoiced=200, advance_paid=D(4158000))], payments=split,
                 invoices=[invoice(outstanding=6688000)]), (7161000, 3234000, 6688000, 4158000), 220000),
            (run(proposals=[done], orders=[order(invoiced=200, advance_paid=D(4158000))],
                 payments=[*split, payment(3000000, "Purchase Invoice", "PI-1")], invoices=[invoice(outstanding=3688000)]),
             (7161000, 3234000, 3688000, 7158000), 220000)]
        for result, expected, variance in steps:
            self.assertEqual(self.figures(result), expected)
            self.assertEqual(result["unresolved"], [])
            if variance is not None:
                found = result["reconciliation"][0]
                self.assertEqual((found["status"], found["original"], found["price_variance"] + found["tax_variance"], found["unresolved"]),
                                 ("Reconciled", 21021000, variance, 0))
        self.assertEqual((found["price_variance"], found["tax_variance"]), (200000, 20000))

    def test_s7_whole_advance_allocated(self):
        result = run(proposals=[proposal(ordered_qty=D(300), links=link(300))], orders=[order(invoiced=200, advance_paid=D(4158000))],
                     payments=[payment(4158000, "Purchase Invoice", "PI-1", "PO-1")], invoices=[invoice(outstanding=5302000)])
        self.assertEqual(self.figures(result), (7161000, 4620000, 5302000, 4158000))
        self.assertEqual(result["reconciliation"][0]["total_now"], 21241000)

    def outlook(self, housing_verified=True):
        housing = proposal(advance_percent=D(30), verified=housing_verified)
        chips = proposal("P2", supplier="A", item="CHIP", unit_net=D(2400), unit_gross=D(2640), order_qty=D(2000), required_qty=D(1930),
            releasable=False, deliveries=[{"order_date": TODAY, "receipt_date": date(2026, 12, 30), "qty": D(2000)}])
        po = order(qty=500, unit=D(2400), supplier="A", rows=None)
        po["rows"] = [{"name": "PO-1-r", "item": "CHIP", "qty": D(500), "invoiced_qty": D(0), "unit_net": D(2400), "unit_gross": D(2640),
                       "receipt_date": date(2027, 1, 11)}]
        carton = invoice("PI-9", 3003000, 3003000, 455, 2730000, None)
        carton["schedule"][0]["due_date"] = date(2027, 1, 8)
        return run(proposals=[housing, chips], orders=[po], invoices=[carton])

    def test_s8_weekly_outlook(self):
        result = self.outlook()
        weeks = {w["bucket"]: int(w["total"]) for w in result["weeks"]}
        self.assertEqual(weeks, {"2026-12-28": 6306300, "2027-01-04": 3003000, "2027-01-25": 5280000, "2027-02-01": 14714700, "2027-02-08": 1320000})
        self.assertEqual((result["totals"]["everything"], result["totals"]["without_advisory"]), (30624000, 25344000))
        self.assertEqual(sum(w["total"] for w in result["weeks"]), result["totals"]["everything"])
        self.assertEqual(result["entries"][0]["basis"], "Planning assumption")
        self.assertIn("Invoice without a purchase order", {e["note"] for e in result["entries"]})

    def test_s14_four_totals(self):
        result = self.outlook(housing_verified=False)
        self.assertEqual([int(result["lines"][k]) for k in ("projected_verified", "projected_pending", "projected_advisory", "committed", "payable")],
                         [0, 21021000, 5280000, 1320000, 3003000])
        self.assertEqual([int(v) for v in result["totals"].values()], [30624000, 9603000, 25344000, 4323000])

    def test_s14_pending_and_advisory_leaves_once(self):
        result = run(proposals=[proposal(verified=False, releasable=False), proposal("P2", verified=True)])
        self.assertEqual([int(v) for v in result["totals"].values()], [42042000, 21021000, 21021000, 21021000])
        self.assertEqual(result["lines"]["projected_pending"], 0)
        self.assertEqual(result["lines"]["projected_advisory_pending"], 21021000)

    def test_changed_proposal_is_listed_not_counted(self):
        result = run(proposals=[proposal(review="The requirement changed.")])
        self.assertEqual(result["totals"]["everything"], 0)
        self.assertEqual(result["review"][0]["amount"], 21021000)

    def test_s9_invoice_schedule(self):
        feb, mar = date(2027, 2, 5), date(2027, 3, 7)
        row = lambda due, amount, paid, out: {"due_date": due, "amount": D(amount), "paid": D(paid), "discount": D(0), "outstanding": D(out)}
        cases = {
            "a": ([row(feb, 5000000, 2000000, 3000000), row(mar, 5000000, 0, 5000000)], [(feb, 3000000), (mar, 5000000)]),
            "b": ([row(feb, 5000000, 0, 5000000), row(mar, 5000000, 0, 5000000)], [(None, 8000000)]),
            "c": ([row(feb, 5000000, 2000000, 3000000), row(mar, 4500000, 0, 4500000)], [(feb, 3000000), (mar, 4500000), (None, 500000)]),
            "d": ([row(feb, 5000000, 0, 5000000), row(feb, 5000000, 0, 5000000)], [(feb, 8000000)]),
            "e": ([row(feb, 5000000, 2000000, 3000000), row(None, 5000000, 0, 5000000)], [(feb, 3000000), (None, 5000000)])}
        for name, (rows, expected) in cases.items():
            with self.subTest(name):
                self.assertEqual(invoice_dates(D(8000000), rows), expected)

    def test_s10_replacement_after_partial_purchase(self):
        old = proposal(closed=True, requested_qty=D(400), ordered_qty=D(300), links=link(300), verified=False)
        new = proposal("P2", order_qty=D(55), required_qty=D(55))
        result = run(proposals=[old, new], orders=[order()])
        self.assertEqual(self.figures(result)[:2], (4620000 + 2541000, 13860000))
        self.assertEqual(result["totals"]["without_pending"], 21021000)
        self.assertIn("Released, not ordered", {e["note"] for e in result["entries"]})

    def advance_parts(self, result):
        found = {e["part"]: int(e["amount"]) for e in result["entries"] if e["category"] == "committed"}
        return found.get("Planned advance", 0), found.get("By payment terms", 0), int(result["lines"]["committed"])

    def test_s11_planned_then_actual_advance(self):
        planned = D(4158000)
        before = run(orders=[order(planned_advance=planned)])
        after = run(orders=[order(planned_advance=planned, advance_paid=D(2000000))], payments=[payment(2000000)])
        self.assertEqual(self.advance_parts(before), (4158000, 9702000, 13860000))
        self.assertEqual(self.advance_parts(after), (2158000, 9702000, 11860000))

    def test_s13_moved_advance_is_not_projected_again(self):
        planned = D(4158000)
        paid = run(orders=[order(planned_advance=planned, advance_paid=planned)], payments=[payment(4158000)])
        moved = run(orders=[order(planned_advance=planned, advance_paid=planned, invoiced=200)], invoices=[invoice(outstanding=6688000)],
                    payments=[payment(1386000), payment(2772000, "Purchase Invoice", "PI-1", "PO-1")])
        cancelled = run(orders=[order(planned_advance=planned, advance_paid=D(1386000), has_invoice=True)], payments=[payment(1386000)],
                        deposits=[{"entry": "PE", "supplier": "Housing", "amount": D(2772000)}])
        for result, position in ((paid, (4158000, 4158000, 0, 0)), (moved, (4158000, 1386000, 2772000, 0)), (cancelled, (1386000, 1386000, 0, 0))):
            row = result["advances"][0]
            self.assertEqual((row["cash_paid"], row["on_order"], row["on_invoices"], row["expected"]), position)
            self.assertEqual(self.advance_parts(result)[0], 0)
        self.assertEqual(cancelled["lines"]["committed"], 12474000)
        self.assertEqual(cancelled["unallocated"][0]["amount"], 2772000)

    def test_advance_above_open_value(self):
        result = run(orders=[order(advance_paid=D(14000000))], payments=[payment(14000000)])
        self.assertEqual((result["lines"]["committed"], result["unresolved"][0]["amount"]), (0, 140000))
        self.assertEqual(result["reconciliation"][0]["status"], "Unresolved")

    def test_missing_reference_is_unresolved(self):
        result = run(orders=[order(advance_paid=D(500000))])
        self.assertEqual(result["lines"]["committed"], 13860000)
        self.assertEqual(result["unresolved"][0]["amount"], 500000)

    def test_unexplained_invoice_balance(self):
        result = run(orders=[order(invoiced=200)], invoices=[invoice(outstanding=9000000)])
        self.assertEqual(result["unresolved"][0]["amount"], 460000)
        explained = run(orders=[order(invoiced=200)], invoices=[invoice(outstanding=9000000)],
                        settlements=[{"invoice": "PI-1", "voucher_type": "Journal Entry", "voucher": "JV", "amount": D(460000)}])
        self.assertEqual(explained["unresolved"], [])
        self.assertEqual((explained["paid"], explained["reconciliation"][0]["other"]), (0, 460000))

    def test_debit_note_and_closed_order(self):
        credit = invoice("DN", -1000000, -1000000, -20, -909091, is_return=True)
        result = run(orders=[order(closed=True, invoiced=200)], invoices=[invoice(), credit])
        self.assertEqual((result["lines"]["committed"], result["lines"]["payable"]), (0, 9460000))
        self.assertEqual(result["unresolved"][0]["amount"], -1000000)
        self.assertEqual(result["reconciliation"][0]["quantity_variance"], -4620000)

    def test_tax_not_determined_stays_out_of_totals(self):
        result = run(proposals=[proposal(unit_gross=None)], orders=[order()])
        self.assertEqual((result["totals"]["everything"], result["before_tax"]["projected"], result["complete"]), (None, 19110000, False))

    def test_excess_leaves_when_all_rows_are_ordered(self):
        result = run(proposals=[proposal(order_qty=D(500), required_qty=D(455), ordered_qty=D(455), links=link(455))], orders=[order(qty=455)])
        self.assertEqual(result["lines"]["projected_verified"], 0)
        self.assertEqual(result["reconciliation"][0]["status"], "Reconciled")

    def test_no_terms_is_undetermined(self):
        result = run(proposals=[proposal(terms=None)])
        self.assertEqual((result["undetermined"], result["weeks"][0]["bucket"]), (21021000, "undetermined"))

    def test_withheld_categories(self):
        result = run(proposals=None, invoices=None, payments=None, orders=[order(planned_advance=D(4158000), advance_paid=D(1000000))])
        self.assertEqual(result["lines"]["committed"], 12860000)
        self.assertEqual({result["lines"]["projected_verified"], result["lines"]["payable"], result["paid"], *result["totals"].values()}, {None})
        self.assertIsNone(result["reconciliation"])
        # Without payment rights the planned advance is not dated separately.
        self.assertEqual(self.advance_parts(result)[0], 0)

    def test_partially_invoiced_order_needs_payment_access_to_determine_commitment(self):
        po = order(invoiced=200, advance_paid=D(4158000))
        result = run(invoices=None, payments=None, orders=[po, order("PO-2")])
        self.assertEqual(result["lines"]["committed"], 13860000)
        self.assertTrue(result["incomplete_committed"])
        self.assertFalse(result["complete"])
        self.assertIsNone(result["totals"]["everything"])
        self.assertEqual([(row["document"], row["amount"]) for row in result["unresolved"]], [("PO-1", 4620000)])
        self.assertNotIn("4158000", str(result))

    def test_overdue_and_later(self):
        result = run(invoices=[invoice()], orders=[order()], today=date(2027, 2, 4), last=date(2027, 2, 4))
        self.assertEqual({w["bucket"] for w in result["weeks"]}, {"overdue"})
        result = run(invoices=[invoice()], last=date(2027, 1, 31))
        self.assertEqual([w["bucket"] for w in result["weeks"]], ["later"])

    def test_paid_period_and_multiple_receipts(self):
        result = run(invoices=[invoice(outstanding=0)], payments=[payment(9460000, "Purchase Invoice", "PI-1", day=date(2026, 11, 1))], paid_from=TODAY)
        self.assertEqual(result["paid"], 0)
        self.assertEqual(result["unresolved"], [])
        po = order()
        po["rows"] = [{**po["rows"][0], "name": n, "qty": D(q), "receipt_date": d} for n, q, d in
                      (("a", 100, date(2027, 1, 4)), ("b", 200, date(2027, 2, 1)))]
        result = run(orders=[{**po, "advance_paid": D(1)}], payments=[payment(1)])
        self.assertEqual(sum(e["amount"] for e in result["entries"]), 13859999)

    def test_plain_output(self):
        self.assertEqual(plain({"a": [D("1.50"), TODAY, None]}), {"a": ["1.5", "2026-12-21", None]})


if __name__ == "__main__":
    unittest.main()
