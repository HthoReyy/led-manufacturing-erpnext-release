"""Feature 008 rules: each one has a case that appears, one that does not, and its date boundary."""
import unittest

from led_planning.engine import production_exceptions as engine
from led_planning.engine import production_readiness as readiness
from led_planning.tests.test_production_readiness import material, order, partly_made, plus, receipt, snapshot
from led_planning.tests.test_production_replan import BENCH, demo, routed

HOURS = {BENCH: (readiness.number(8), readiness.number(1)), "Assembly": (readiness.number(8), readiness.number(2))}


def find(data, **extra):
    data.setdefault("company", "C")
    return engine.find(data, readiness.evaluate(data), HOURS, **extra)


def names(problems):
    return [(p["rule"], p["source_name"]) for p in problems]


class RuleTests(unittest.TestCase):
    def test_opening_position_has_no_problem(self):
        self.assertEqual(find(demo()), [])

    def test_ac02_short_and_late_have_two_owners(self):
        found = find(demo(9, 4))
        self.assertEqual(sorted(names(found)), [("Late order", "B"), ("Late purchase", "PO-1"), ("Material shortage", "B")])
        shortage = next(p for p in found if p["rule"] == engine.SHORTAGE)
        self.assertEqual((shortage["missing"][0]["qty"], shortage["expected"]), ("220", plus(9)))

    def test_ac03_a_late_purchase_that_nobody_waits_for_is_not_a_problem(self):
        data = demo(3)
        data["receipts"] += [receipt(50, -3, name="PO-OLD", row="x"), receipt(50, 40, item="OTHER", name="PO-X", row="y")]
        self.assertEqual(find(data), [])

    def test_purchase_boundary_is_the_start_of_the_waiting_order(self):
        self.assertEqual(find(demo(5)), [])
        self.assertIn(("Late purchase", "PO-1"), names(find(demo(6))))
        found = find(demo(-1))
        late = next(p for p in found if p["rule"] == engine.PURCHASE)
        self.assertEqual((late["overdue"], late["qty"], late["orders"]), (True, "220", ["B"]))

    def test_overdue_purchase_shared_by_two_orders_counts_once(self):
        data = snapshot(order("A", 10, 3), order("B", 10, 5), stock=0, receipts=[receipt(20, -1)])
        late = [p for p in find(data) if p["rule"] == engine.PURCHASE]
        self.assertEqual([(p["qty"], p["orders"]) for p in late], [("20", ["A", "B"])])

    def test_late_order_boundary_and_severity(self):
        self.assertEqual(find(snapshot(order("A", end=0))), [])
        late = find(snapshot(order("A", end=-1)))
        self.assertEqual([(p["rule"], p["severity"], p["state"]) for p in late], [("Late order", "Urgent", "Late")])

    def test_overload_boundary(self):
        def load(minutes):
            return [p for p in find(snapshot(routed(order("A", 10, 3), 3, minutes), stock=10)) if p["rule"] == engine.OVERLOAD]
        self.assertEqual(load(480), [])
        self.assertEqual([(p["source_name"], p["date"], p["hours"]) for p in load(481)], [(BENCH, plus(3), "8.02")])

    def test_demand_difference(self):
        line = {"sales_order": "SO-1", "row": "r1", "item": "FG", "uom": "Nos", "delivery_date": plus(4), "ordered": 10, "planned": 10.0}
        self.assertEqual(find(demo(), demand=[line]), [])
        self.assertEqual([(p["rule"], p["ordered"], p["planned"]) for p in find(demo(), demand=[{**line, "ordered": 12}])],
                         [("Demand differs from plan", "12", "10")])

    def test_ac13_approved_plan_until_it_is_carried_out(self):
        follow = {"name": "RP-1", "carried_out": False, "rows": [{"name": "B", "state": "Not changed", "target_start": plus(0)},
                                                                 {"name": "A", "state": "Updated", "target_start": plus(9)}]}
        self.assertEqual([(p["rule"], p["orders"], p["severity"]) for p in find(demo(), replan=follow)],
                         [("Approved plan not carried out", ["B"], "Urgent")])
        self.assertEqual(find(demo(), replan={**follow, "carried_out": True}), [])

    def test_review_but_not_for_a_stopped_order(self):
        broken = partly_made()
        broken["produced"] = 81
        self.assertEqual(names(find(snapshot(broken))), [("Data needs review", "C")])
        self.assertEqual(find(snapshot(order("S", status="Stopped"))), [])

    def test_ac01_seeded_list_is_found_exactly(self):
        broken = partly_made()
        broken["produced"] = 81
        data = demo(9, 4)
        data["orders"] = [o for o in data["orders"] if o["name"] != "C"] + [broken, routed(order("H", 700, 20, start=20, materials=[
            material("OTHER", 700)]), 20)]
        data["stock"]["OTHER", "Stores"] = {"actual": 700}
        line = {"sales_order": "SO-1", "row": "r1", "item": "FG", "uom": "Nos", "delivery_date": plus(4), "ordered": 12, "planned": 10}
        follow = {"name": "RP-1", "carried_out": False, "rows": [{"name": "B", "state": "Not changed", "target_start": plus(0)}]}
        found = find(data, demand=[line], replan=follow)
        self.assertEqual(sorted(names(found)), sorted([("Material shortage", "B"), ("Late order", "B"), ("Late purchase", "PO-1"), ("Overload", BENCH),
            ("Demand differs from plan", "SO-1"), ("Approved plan not carried out", "RP-1"), ("Data needs review", "C")]))
        self.assertEqual(len({p["key"] for p in found}), 7)
        self.assertEqual([p["severity"] for p in found], sorted((p["severity"] for p in found), reverse=True))


if __name__ == "__main__":
    unittest.main()
