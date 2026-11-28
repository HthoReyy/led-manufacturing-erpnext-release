import unittest
from datetime import date, timedelta
from decimal import Decimal

from led_planning.engine.material_planning import allocate_request_coverage, dated_demands


class MaterialPlanningTests(unittest.TestCase):
    def test_dated_sales_order_consumption_and_whole_uom_rounding(self):
        start = date(2026, 11, 27)
        days = [start + timedelta(days=offset) for offset in range(4)]
        daily = {"Whole": dict(zip(days, map(Decimal, ["1.4", "3.8", "1.4", "1.4"]))),
                 "Fractional": dict(zip(days, map(Decimal, ["0.0006"] * 4)))}
        commitments = {"Whole": [
            {"source": "Sales Order:past:1", "date": "2026-11-26", "qty": "2"},
            {"source": "Sales Order:current:2", "date": str(days[1]), "qty": "2", "reserved_qty": "1",
             "forecast_consumption_qty": "3"},
            {"source": "Sales Order:later:3", "date": "2026-12-10", "qty": "25"},
        ]}
        demands, rows = dated_demands(daily, commitments, {"Whole": 0, "Fractional": 3}, "F1", start, days[-1])
        forecast = [row for row in demands if row["source"] == "Forecast:F1"]
        whole = [(r["date"], r["qty"]) for r in forecast if r["item"] == "Whole"]
        self.assertEqual(whole, [(str(days[0]), "2"), (str(days[1]), "1"), (str(days[2]), "1"), (str(days[3]), "1")])
        self.assertEqual(sum(Decimal(r["qty"]) for r in forecast if r["item"] == "Fractional"), Decimal("0.002"))
        self.assertEqual([r["qty"] for r in demands if r["source"].startswith("Sales Order:")], ["2", "1"])
        self.assertEqual(sum(Decimal(r["consumed_qty"]) for r in rows), Decimal("3"))

    def test_request_coverage_preserves_dates_and_does_not_double_allocate(self):
        recommendations = [
            {"action": "Purchase", "item": "Chip", "date": "2026-12-01", "demand_id": "A", "qty": "3"},
            {"action": "Purchase", "item": "Chip", "date": "2026-12-02", "demand_id": "B", "qty": "3"},
            {"action": "Purchase", "item": "Chip", "date": "2026-12-02", "demand_id": "C", "qty": "3"},
            {"action": "Purchase", "item": "Chip", "date": "2026-12-03", "demand_id": "D", "qty": "3"},
        ]
        requests = [{"name": "Draft 1", "item": "Chip", "date": "2026-12-02", "demand_id": "C", "qty": "5"},
                    {"name": "Draft 2", "item": "Chip", "date": "2026-12-04", "demand_id": "D", "qty": "7"}]
        coverage = allocate_request_coverage(recommendations, requests)
        self.assertEqual(set(coverage), {"1", "2"})
        self.assertEqual(coverage["1"]["outstanding_qty"], "1")
        self.assertEqual(coverage["2"]["outstanding_qty"], "0")
        self.assertEqual(sum(Decimal(r["qty"]) for x in coverage.values() for r in x["requests"]), Decimal("5"))
