"""Feature 007 acceptance cases that need no site. Expected demo numbers were worked out by hand in the script."""
import copy
import unittest

from led_planning.engine import production_replan as replan
from led_planning.engine.capacity_schedule import compare
from led_planning.tests.test_production_readiness import material, order, partly_made, plus, receipt, snapshot

BENCH = "Electrical Test Bench"


def routed(target, days=0, minutes=None):
    """Three native operations on the start day of the order; 0.75 minutes a unit at the bench."""
    target["operations"] = [{"name": f"{target['name']}-{i}", "workstation": w, "minutes": minutes or target["qty"] * rate, "completed": 0,
        "start": plus(days) + " 08:00:00", "end": plus(days) + " 12:00:00"} for i, (w, rate) in
        enumerate((("Assembly", 0.5), (BENCH, 0.75), ("Packaging", 0.25)))]
    target["cards"] = [{"name": f"JC-{o['name']}", "operation_id": o["name"], "workstation": o["workstation"], "status": "Open", "docstatus": 0,
        "qty": target["qty"], "completed": 0, "recorded": 0, "expected_start": o["start"], "minutes": o["minutes"]} for o in target["operations"]]
    return target


def running():
    """200 ordered, 80 passed the bench, 120 left: 1.5 hours. ERPNext gives the new card no date and no time."""
    target = routed(partly_made())
    for step in target["operations"]:
        step["completed"] = 80
    for card in target["cards"]:
        card.update(expected_start=None, minutes=0, qty=120)
    return target


def demo(po=3, due_b=8, stock=500):
    a = routed(order("A", 400, 3, start=3, due=12), 3)
    b = routed(order("B", 320, 5, start=5, due=due_b), 5)
    return snapshot(a, b, running(), stock=stock, receipts=[receipt(220, po)] if po is not None else [])


def rows(result):
    return {r["name"]: r for r in result["rows"]}


class DemoTests(unittest.TestCase):
    def test_kept_order_is_five_days_late(self):
        result = rows(replan.calculate(demo(9, 4), BENCH, 8))
        self.assertEqual((result["A"]["before"]["end"], result["A"]["before"]["late_days"]), (plus(0), 0))
        self.assertEqual((result["B"]["before"]["end"], result["B"]["before"]["late_days"]), (plus(9), 5))
        self.assertEqual(result["B"]["before"]["missing"][0]["qty"], "220")

    def test_ac02_proposal_moves_the_shortage_and_does_not_create_stock(self):
        result = replan.calculate(demo(9, 4), BENCH, 8, ["B", "A"])
        found = rows(result)
        self.assertEqual((found["B"]["after"]["end"], found["B"]["after"]["material_state"]), (plus(0), "Ready"))
        self.assertEqual((found["A"]["after"]["can_make_now"], found["A"]["after"]["missing"][0]["qty"], found["A"]["after"]["end"],
                          found["A"]["after"]["late_days"]), ("180", "220", plus(9), 0))
        self.assertEqual(result["before"], {"late_orders": 1, "late_days": 5, "short_lines": 1, "unscheduled": 0})
        self.assertEqual(result["after"], {"late_orders": 0, "late_days": 0, "short_lines": 1, "unscheduled": 0})

    def test_overdue_purchase_leaves_no_date(self):
        result = replan.calculate(demo(-1, 4), BENCH, 8, ["B", "A"])
        a = rows(result)["A"]["after"]
        self.assertEqual((a["start"], a["end"], a["late_days"], a["missing"][0]["no_date"]), (None, None, None, True))
        self.assertEqual(result["after"]["unscheduled"], 1)

    def test_after_receipt_the_bench_is_shared_over_two_days(self):
        found = rows(replan.calculate(demo(None, 4, stock=720), BENCH, 8, ["B", "A"]))
        self.assertEqual((found["B"]["after"]["bench_end"], found["A"]["after"]["bench_start"], found["A"]["after"]["bench_end"]),
                         (plus(0), plus(0), plus(1)))


class RuleTests(unittest.TestCase):
    def test_ac01_later_supply_moves_the_projection(self):
        self.assertEqual([rows(replan.calculate(demo(d), BENCH, 8))["B"]["before"]["end"] for d in (3, 9)], [plus(3), plus(9)])

    def test_ac03_lateness_follows_the_customer_date_then_the_plan(self):
        self.assertEqual([rows(replan.calculate(demo(9, d), BENCH, 8))["B"]["before"]["late_days"] for d in (8, 4)], [1, 5])
        data = demo(9)
        for target in data["orders"]:
            target["customer_date"] = None
        self.assertEqual(rows(replan.calculate(data, BENCH, 8))["B"]["before"]["late_days"], 4)

    def test_ac04_running_work_uses_the_bench_first(self):
        data = demo(None, stock=720)
        self.assertEqual(rows(replan.calculate(data, BENCH, 8))["B"]["before"]["bench_end"], plus(1))
        load = replan.committed_load([o for o in data["orders"] if o["name"] == "C"], BENCH, replan.day(plus(0)), replan.number(8))
        self.assertEqual({str(k): float(v) for k, v in load.items()}, {plus(0): 1.5})

    def test_ac05_orders_that_keep_their_place(self):
        data = demo()
        draft = routed(order("D", docstatus=0, status="Draft"))
        stopped = routed(order("S", status="Stopped"))
        worked = routed(order("W"))
        worked["cards"][0]["recorded"] = 5
        none = order("N", cards=[])
        double = routed(order("X"))
        double["operations"].append(dict(double["operations"][1], name="again"))
        data["orders"] += [draft, stopped, worked, none, double]
        result = replan.calculate(data, BENCH, 8)
        self.assertEqual(result["default"], ["A", "B"])
        reasons = {u["name"]: u["reason"] for u in result["unchanged"]}
        self.assertEqual(sorted(reasons), ["C", "D", "N", "S", "W", "X"])
        for name, word in (("C", "Running"), ("D", "Draft"), ("S", "stopped"), ("W", "Running"), ("N", "no operation"), ("X", "exactly one")):
            self.assertIn(word, reasons[name])

    def test_ac06_a_worse_proposal_is_shown(self):
        result = replan.calculate(demo(13, 20), BENCH, 8, ["B", "A"])
        self.assertEqual((result["before"]["late_days"], result["after"]["late_days"]), (0, 1))

    def test_other_orders_that_lose_material_are_listed(self):
        data = demo(3)
        data["orders"].append(routed(order("D", 100, 4, docstatus=0, status="Draft")))
        data["receipts"][0]["qty"] = 320
        for priority in ([], ["D"]):
            data["priority"] = priority
            result = replan.calculate(data, BENCH, 8, ["B", "A"])
            self.assertEqual([(r["name"], r["before"], r["after"]) for r in result["affected"]], [("D", "Ready", "Awaiting Receipt")])
            self.assertEqual(replan.calculate(data, BENCH, 8, result["default"])["default"], result["default"])

    def test_ac15_load_above_the_daily_hours_moves_forward(self):
        late = routed(order("R", 1280, -2, status="In Process"), -2)  # 16 hours, started two days ago
        data = snapshot(late, routed(order("A", 10, 3), 3), stock=5000)
        found = rows(replan.calculate(data, BENCH, 8))
        self.assertEqual(found["A"]["before"]["bench_start"], plus(2))

    def test_waiting_order_does_not_block_the_bench(self):
        found = rows(replan.calculate(demo(9, 4), BENCH, 8, ["A", "B"]))
        self.assertEqual(found["A"]["after"]["bench_start"], plus(0))
        data = demo(9, 4, stock=320)
        found = rows(replan.calculate(data, BENCH, 8, ["A", "B"]))
        self.assertEqual((found["A"]["after"]["end"], found["B"]["after"]["material_state"]), (plus(9), "Shortage"))

    def test_sequence_must_match_the_current_orders(self):
        for sequence in (["A"], ["A", "B", "C"], ["A", "A"], []):
            with self.subTest(sequence=sequence), self.assertRaises(ValueError):
                replan.calculate(demo(), BENCH, 8, sequence)

    def test_no_movable_order_is_an_answer(self):
        self.assertEqual(replan.calculate(snapshot(running()), BENCH, 8)["rows"], [])

    def test_inputs_are_not_changed(self):
        data = demo()
        before = copy.deepcopy(data)
        replan.calculate(data, BENCH, 8, ["B", "A"])
        self.assertEqual(data, before)


class FreshnessTests(unittest.TestCase):
    def test_each_relevant_change_is_named(self):
        facts = lambda data, hours=8: replan.source_facts(data, BENCH, hours)
        saved = facts(demo())
        self.assertEqual(replan.changes(saved, facts(demo())), [])
        self.assertEqual(replan.changes(saved, facts(demo(9))), ["Purchase Order PO-1"])
        self.assertEqual(replan.changes(saved, facts(demo(due_b=4))), ["Work Order B"])
        self.assertEqual(replan.changes(saved, facts(demo(stock=499))), ["Stock of SINK in Stores"])
        self.assertEqual(replan.changes(saved, facts(demo(), 7)), [f"Workstation {BENCH}"])
        data = demo()
        data["orders"][2]["cards"][1]["completed"] = 1
        self.assertEqual(replan.changes(saved, facts(data)), ["Work Order C"])
        data = demo()
        data["orders"].append(routed(order("N")))
        self.assertEqual(replan.changes(saved, facts(data)), ["Work Order N"])

    def test_equal_numbers_of_different_types_are_equal(self):
        one, two = demo(), demo()
        two["orders"][0]["qty"] = 400.0
        self.assertEqual(replan.source_facts(one, BENCH, 8), replan.source_facts(two, BENCH, 8.0))


class FollowUpTests(unittest.TestCase):
    def test_ac12_native_dates_decide(self):
        saved = replan.calculate(demo(9, 4), BENCH, 8, ["B", "A"])["rows"]
        native = {"A": {"planned_start": plus(3), "planned_end": plus(3), "status": "Not Started", "docstatus": 1, "started": False},
                  "B": {"planned_start": plus(0) + " 08:00", "planned_end": plus(0), "status": "Not Started", "docstatus": 1, "started": False}}
        result = replan.follow_up(saved, native)
        self.assertEqual({r["name"]: r["state"] for r in result["rows"]}, {"B": "Updated", "A": "Not changed"})
        self.assertFalse(result["carried_out"])
        native["A"]["planned_end"] = plus(5)
        self.assertEqual(replan.follow_up(saved, native)["rows"][1]["state"], "Changed differently")
        native["A"].update(planned_start=plus(9), planned_end=plus(9))
        self.assertTrue(replan.follow_up(saved, native)["carried_out"])
        native["A"]["started"] = True
        native["B"]["status"] = "Completed"
        self.assertEqual([r["state"] for r in replan.follow_up(saved, native)["rows"]], ["Closed", "Started"])


class SequenceRegressionTests(unittest.TestCase):
    def test_schedule_without_sequence_is_unchanged(self):
        jobs = [{"name": n, "qty": 10, "hours": 5, "due": d} for n, d in (("A", plus(3)), ("B", plus(1)))]
        plain = compare(jobs, plus(0), 8)
        self.assertEqual([r["name"] for r in plain["rows"]], ["B", "A"])
        self.assertEqual(plain, compare(jobs, plus(0), 8, sequence=["B", "A"]))
        self.assertEqual([b["work_order"] for b in compare(jobs, plus(0), 8, sequence=["A", "B"])["batches"]], ["A", "B"])
        with self.assertRaises(ValueError):
            compare(jobs, plus(0), 8, sequence=["A"])


if __name__ == "__main__":
    unittest.main()
