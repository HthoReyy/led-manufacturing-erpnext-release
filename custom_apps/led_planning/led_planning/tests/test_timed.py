import copy
import unittest
from decimal import Decimal

from led_planning.engine.explosion import PlanningError
from led_planning.engine.timed import plan


def sample():
    return {"as_of_date": "2026-11-01", "horizon_days": 60,
            "demands": [{"id": "D1", "item": "FG", "qty": 10, "date": "2026-11-20", "priority": 1},
                        {"id": "D2", "item": "FG", "qty": 5, "date": "2026-11-20", "priority": 2}],
            "boms": {"FG": {"output_qty": 1, "components": [{"item": "SFG", "stock_qty": 1}]},
                     "SFG": {"output_qty": 1, "components": [{"item": "RM", "stock_qty": 2}]}, "RM": None},
            "policies": {"FG": {"action": "Manufacture", "lead_days": 2}, "SFG": {"action": "Manufacture", "lead_days": 3},
                         "RM": {"action": "Purchase", "lead_days": 4}},
            "available_stock": {"SFG": 6, "RM": 3},
            "supplies": [{"item": "RM", "qty": 4, "date": "2026-11-14", "source": "Purchase Order:PO1:ROW1"}]}


def sum_field(result, item, field):
    return sum((Decimal(row[field]) for row in result["requirements"] if row["item"] == item), Decimal(0))


class TimedTests(unittest.TestCase):
    def test_shared_stock_dates_supply_and_peg(self):
        data = sample()
        original = copy.deepcopy(data)
        r = plan(data)
        self.assertEqual(sum_field(r, "SFG", "gross_qty"), 15)
        self.assertEqual(sum_field(r, "SFG", "allocated_qty"), 6)
        self.assertEqual(sum_field(r, "SFG", "net_qty"), 9)
        # FG due Nov 20 -> SFG Nov 18 -> RM Nov 15. RM gross 18,
        # opening 3 and PO 4 cover 7, leaving 11.
        self.assertEqual(sum_field(r, "RM", "gross_qty"), 18)
        self.assertEqual(sum_field(r, "RM", "net_qty"), 11)
        self.assertTrue(all(row["date"] == "2026-11-15" and row["release_date"] == "2026-11-11" for row in r["requirements"] if row["item"] == "RM"))
        by_id = {row["id"]: row for row in r["requirements"]}
        rm = next(row for row in r["requirements"] if row["item"] == "RM")
        self.assertEqual(by_id[rm["parent_id"]]["item"], "SFG")
        self.assertEqual(by_id[by_id[rm["parent_id"]]["parent_id"]]["item"], "FG")
        self.assertEqual(data, original)

    def test_late_and_overdue_supply_do_not_cover_need(self):
        d = sample()
        d["supplies"][0]["date"] = "2026-11-16"
        self.assertEqual(sum_field(plan(d), "RM", "net_qty"), 15)
        d["supplies"][0]["date"] = "2026-10-31"
        r = plan(d)
        self.assertEqual(sum_field(r, "RM", "net_qty"), 15)
        self.assertTrue(any("Overdue supply" in e["reason"] for e in r["exceptions"]))

    def test_conflict_duplicate_supply_and_horizon(self):
        d = sample()
        d["policies"]["SFG"]["action"] = "Purchase"
        result = plan(d)
        self.assertTrue(any(e["item"] == "SFG" for e in result["exceptions"]))
        self.assertFalse(any(row["item"] == "RM" for row in result["requirements"]))
        d = sample()
        d["supplies"].append(copy.deepcopy(d["supplies"][0]))
        with self.assertRaisesRegex(PlanningError, "Duplicate supply"):
            plan(d)
        d = sample()
        d["horizon_days"] = 1
        with self.assertRaisesRegex(PlanningError, "horizon"):
            plan(d)

    def test_distinct_paths_do_not_duplicate_recommendation(self):
        d = sample()
        d["boms"]["SFG"]["components"].append({"item": "RM", "stock_qty": 1})
        d["available_stock"] = {}
        d["supplies"] = []
        r = plan(d)
        recs = [x for x in r["recommendations"] if x["item"] == "RM" and x["demand_id"] == "D1"]
        self.assertEqual(len(recs), 1)
        self.assertEqual(Decimal(recs[0]["qty"]), 30)
        self.assertEqual(len(recs[0]["requirement_ids"]), 2)


if __name__ == "__main__":
    unittest.main()
