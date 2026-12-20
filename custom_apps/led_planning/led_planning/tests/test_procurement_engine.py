import unittest
from datetime import date
from decimal import Decimal as D

from led_planning.engine import procurement as p
from led_planning.engine.explosion import PlanningError

TODAY = date(2026, 12, 21)
CHIPS = [("2027-01-04", 102), ("2027-01-11", 64), ("2027-01-18", 558), ("2027-01-25", 564), ("2027-02-01", 558), ("2027-02-08", 84)]


def rows(pairs=CHIPS, **extra):
    return [{"item": "Chip", "warehouse": "Stores", "uom": "Nos", "base_key": f"k{i}", "seq": i, "required_date": d,
             "qty": str(q), "past": False, **extra} for i, (d, q) in enumerate(pairs)]


def deliver(*lines):
    return [{"order_date": date.fromisoformat(o), "receipt_date": date.fromisoformat(r), "qty": D(q), "purchase_qty": D(q)}
            for o, r, q in lines]


def option(key, net, *, eligible=True, feasible=True, releasable=False, excess=0, gross=None, receipt="2026-12-30"):
    return {"key": key, "supplier": key, "eligible": eligible, "feasible": feasible, "releasable": releasable,
            "net_amount": D(net), "gross_amount": gross and D(gross), "excess": D(excess), "first_receipt": date.fromisoformat(receipt),
            "blocks": ["Quotation has expired."], "reasons": ["Short 102 from 2027-01-04."]}


class RequirementTests(unittest.TestCase):
    def test_rows_add_up_and_stay_traceable(self):
        result = p.consolidate(rows())
        self.assertEqual((result["required_qty"], len(result["rows"])), ("1930", 6))
        self.assertEqual((result["first_required_date"], result["last_required_date"]), ("2027-01-04", "2027-02-08"))

    def test_window_blocked_and_past_rows(self):
        source = rows()
        source[0].update(past=True)
        source[2].update(blocked=True, warnings=["Review open request."])
        result = p.consolidate(source, "2027-01-04", "2027-01-25")
        self.assertEqual(result["required_qty"], "730")
        self.assertEqual(result["excluded"], [{"required_date": "2027-01-18", "qty": "558", "reasons": ["Review open request."]}])
        self.assertTrue(result["rows"][0]["past"])

    def test_scope_and_repeated_identity_are_refused(self):
        mixed = rows()
        mixed[1]["warehouse"] = "Other"
        repeated = rows()
        repeated[1]["base_key"] = "k0"
        for source in (mixed, repeated):
            with self.assertRaises(PlanningError):
                p.consolidate(source)
        with self.assertRaises(PlanningError):
            p.consolidate(rows(), "2027-02-01", "2027-01-01")

    def test_digest_follows_identity_not_row_order(self):
        saved = p.consolidate(rows())["rows"]
        digest = p.requirement_digest("C", "Stores", "Chip", "Nos", saved)
        self.assertEqual(digest, p.requirement_digest("C", "Stores", "Chip", "Nos", saved[::-1]))
        self.assertNotEqual(digest, p.requirement_digest("C", "Stores", "Chip", "Nos", [{**r, "base_key": "new" + r["base_key"]} for r in saved]))


class ExecutionTests(unittest.TestCase):
    def test_each_unit_has_one_stage(self):
        self.assertEqual(p.quantity_stages(1000, 1000, 1000, 600),
                         {"not_requested": 0, "requested": 0, "on_order": 400, "received": 600})
        self.assertEqual(p.quantity_stages(455, 400, 300), {"not_requested": 55, "requested": 100, "on_order": 300, "received": 0})
        for broken in ((1000, 1000, 1001, 0), (1000, 900, 900, 901), (1000, 1001, 0, 0)):
            with self.assertRaises(PlanningError):
                p.quantity_stages(*broken)

    def check(self, current, **own):
        saved = rows([("2027-01-04", 600), ("2027-01-11", 400)])
        expected = p.expected_outstanding(saved, today=TODAY, **own)
        fresh = [{**r, "qty": str(q)} for r, q in zip(saved, current) if q]
        return p.differences(saved, expected, fresh)

    def test_own_documents_do_not_make_a_proposal_changed(self):
        requested = [{"base_key": "k0", "required_date": "2027-01-04", "qty": 600}]
        self.assertEqual(self.check((600, 400)), [])
        self.assertEqual(self.check((0, 400), requests=requested), [])
        self.assertEqual(self.check((0, 400), on_order=[("2027-01-02", 600)]), [])
        # 1,000 requested and ordered, 600 received: nothing is open and nothing is added twice.
        for _ in range(3):
            self.assertEqual(self.check((0, 0), received=600, on_order=[("2027-01-02", 400)]), [])

    def test_supply_is_pooled_by_date_like_the_mrp(self):
        # Goods bought for the second row arrive early and serve the first need.
        self.assertEqual(self.check((200, 400), received=400), [])
        # An order that arrives after the first need cannot cover it.
        self.assertEqual(self.check((600, 0), on_order=[("2027-01-10", 400)]), [])

    def test_real_changes_stay_visible(self):
        self.assertEqual(self.check((400, 400)), [{"required_date": "2027-01-04", "expected": "600", "current": "400"}])
        # A cancelled receipt returns the need.
        self.assertTrue(self.check((600, 400), received=600))
        saved = rows([("2027-01-04", 600)])
        added = saved + [{**saved[0], "base_key": "new", "required_date": "2027-02-01", "qty": "5"}]
        self.assertEqual(p.differences(saved, {"k0": D(600)}, added), [{"required_date": "2027-02-01", "expected": "0", "current": "5"}])


class QuantityTests(unittest.TestCase):
    def test_minimum_then_packing(self):
        for need, want in ((499, 500), (500, 500), (501, 1000)):
            self.assertEqual(p.order_quantity(need, minimum=500, multiple=500)["stock_qty"], want)
        large = p.order_quantity(1930, minimum=5000, multiple=1000)
        self.assertEqual((large["stock_qty"], large["excess"], large["minimum_adjustment"], large["packing_adjustment"]), (5000, 3070, 3070, 0))
        exact = p.order_quantity(1930, minimum=200, multiple=10)
        self.assertEqual((exact["stock_qty"], exact["excess"]), (1930, 0))
        self.assertEqual(p.order_quantity(120, item_minimum=300)["stock_qty"], 300)

    def test_uom_conversion(self):
        box = p.order_quantity(1930, minimum=2, multiple=1, factor=500)
        self.assertEqual((box["purchase_qty"], box["stock_qty"], box["excess"]), (4, 2000, 70))
        with self.assertRaises(PlanningError):
            p.order_quantity(10, multiple=1, factor="0.333")
        with self.assertRaises(PlanningError):
            p.order_quantity(0)

    def test_minimum_per_order_and_packing_per_line(self):
        together = deliver(("2026-12-21", "2026-12-30", 300), ("2026-12-21", "2027-01-25", 300))
        apart = deliver(("2026-12-21", "2026-12-30", 300), ("2027-01-16", "2027-01-25", 300))
        self.assertEqual(p.quantity_problems(together, minimum=500), [])
        self.assertEqual(len(p.quantity_problems(apart, minimum=500)), 2)
        self.assertEqual(len(p.quantity_problems(together, multiple=200)), 2)
        self.assertEqual(len(p.quantity_problems(together, item_minimum=700)), 1)


class DeliveryTests(unittest.TestCase):
    def test_single_deliveries_of_the_three_suppliers(self):
        a = p.evaluate(rows(), deliver(("2026-12-21", "2026-12-30", 2000)), today=TODAY, lead_days=9)
        self.assertEqual((a["delivery_fit"], a["delay_days"], a["excess"], a["release_fit"]), ("Feasible", 5, 70, "Advisory only"))
        self.assertEqual(a["latest_order_dates"], [date(2026, 12, 26)])
        b = p.evaluate(rows(), deliver(("2026-12-21", "2027-01-14", 5000)), today=TODAY, lead_days=24)
        self.assertEqual(b["shortages"], [{"from": date(2027, 1, 4), "to": date(2027, 1, 10), "qty": 102},
                                          {"from": date(2027, 1, 11), "to": date(2027, 1, 13), "qty": 166}])
        self.assertEqual(sum(((s["to"] - s["from"]).days + 1) * s["qty"] for s in b["shortages"]), 1212)
        self.assertEqual((b["feasible"], b["delay_days"], b["largest_shortage"]), (False, None, 166))
        c = p.evaluate(rows(), deliver(("2026-12-21", "2026-12-25", 1930)), today=TODAY, lead_days=4)
        self.assertEqual((c["feasible"], c["releasable"], c["latest_order_dates"]), (True, True, [date(2026, 12, 31)]))

    def test_split_deliveries(self):
        good = p.evaluate(rows(), deliver(("2026-12-21", "2026-12-30", 1000), ("2027-01-16", "2027-01-25", 1000)), today=TODAY, lead_days=9)
        self.assertTrue(good["feasible"])
        self.assertEqual(good["latest_order_dates"][1], date(2027, 1, 16))
        bad = p.evaluate(rows(), deliver(("2026-12-21", "2026-12-30", 500), ("2027-01-16", "2027-01-25", 1500)), today=TODAY, lead_days=9)
        self.assertEqual(bad["shortages"], [{"from": date(2027, 1, 18), "to": date(2027, 1, 24), "qty": 224}])
        self.assertFalse(bad["feasible"])

    def test_receipt_on_the_required_day_counts(self):
        need = rows([("2027-01-04", 100)])
        self.assertTrue(p.evaluate(need, deliver(("2026-12-26", "2027-01-04", 100)), today=TODAY)["feasible"])
        late = p.evaluate(need, deliver(("2026-12-27", "2027-01-05", 100)), today=TODAY)
        self.assertEqual(late["shortages"], [{"from": date(2027, 1, 4), "to": date(2027, 1, 4), "qty": 100}])

    def test_releasable_is_not_feasible(self):
        need = rows([*CHIPS, ("2027-02-15", 300)])
        part = p.evaluate(need, deliver(("2026-12-21", "2026-12-30", 2000)), today=TODAY, lead_days=9)
        self.assertEqual((part["releasable"], part["feasible"], part["open_qty"], part["open_from"]), (True, False, 230, date(2027, 2, 15)))
        full = p.evaluate(need, deliver(("2026-12-21", "2026-12-30", 2000), ("2027-01-20", "2027-02-10", 230)), today=TODAY, lead_days=9)
        self.assertEqual((full["releasable"], full["feasible"]), (True, True))

    def test_unknown_lead_time_past_order_and_past_need(self):
        unknown = deliver(("2026-12-21", "2026-12-30", 1930))
        unknown[0]["receipt_date"] = None
        self.assertEqual(p.evaluate(rows(), unknown, today=TODAY)["delivery_fit"], "Not confirmed")
        self.assertEqual(p.evaluate(rows(), deliver(("2026-12-20", "2026-12-30", 1930)), today=TODAY)["delivery_fit"], "Not feasible")
        past = p.evaluate(rows([("2026-12-20", 5)], past=True), deliver(("2026-12-21", "2026-12-22", 5)), today=TODAY)
        self.assertEqual((past["feasible"], past["releasable"]), (False, False))


class RankingTests(unittest.TestCase):
    def test_late_cheap_supplier_is_never_recommended(self):
        result = p.rank([option("A", 4800000, excess=70), option("B", 100, feasible=False), option("C", 5100000, excess=70),
                         option("D", 1, eligible=False)])
        self.assertEqual((result["recommended"], result["recommended_releasable"]), ("A", None))
        self.assertIn("Short 102", result["reasons"]["B"])
        self.assertIn("300000 more", result["reasons"]["C"])
        self.assertIn("expired", result["reasons"]["D"])

    def test_best_releasable_is_named_without_changing_the_ranking(self):
        result = p.rank([option("A", 4800000, excess=70), option("C", 4921500, releasable=True)])
        self.assertEqual((result["recommended"], result["recommended_releasable"], result["releasable_difference"]), ("A", "C", 121500))

    def test_fixed_tie_break_and_no_candidate(self):
        tied = [option("Z", 10, excess=1), option("Y", 10, excess=1, receipt="2026-12-29"), option("X", 10, excess=2)]
        self.assertEqual({p.rank(order)["recommended"] for order in (tied, tied[::-1])}, {"Y"})
        self.assertIsNone(p.rank([option("B", 1, feasible=False)])["recommended"])

    def test_tax_warnings(self):
        self.assertIn("change the order", p.rank([option("A", 100, gross=130), option("B", 110, gross=120)])["warnings"][0])
        self.assertIn("not determined for B", p.rank([option("A", 100, gross=110), option("B", 110)])["warnings"][0])


if __name__ == "__main__":
    unittest.main()
