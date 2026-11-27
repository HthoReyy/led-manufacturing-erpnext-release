import json
import unittest
from datetime import date
from decimal import Decimal

from led_planning.engine.forecast_explorer import aggregate, read_daily


class ForecastExplorerTests(unittest.TestCase):
    origin = "2026-12-31"
    items = [
        {"item_code": "LED-A", "item_name": "LED A", "stock_uom": "Nos"},
        {"item_code": "LED-B", "item_name": "LED B", "stock_uom": "Box"},
    ]

    def row(self, day, qty, item="LED-A"):
        return {"item_code": item, "forecast_date": day, "forecast_origin": self.origin, "forecast_qty": qty}

    def test_totals_agree_across_granularities_and_uoms_stay_separate(self):
        first = Decimal("1.200000000000000000000001")
        last = Decimal("2.300000000000000000000002")
        raw = json.dumps([self.row("2027-01-01", str(first)), self.row("2027-01-04", str(last)),
                          self.row("2027-01-03", "5", "LED-B")])
        daily = read_daily(raw, self.origin, 31)
        for mode in ("Daily", "Weekly", "Monthly"):
            with self.subTest(mode=mode):
                data = aggregate(daily, self.items, date(2027, 1, 1), date(2027, 1, 4), mode)
                self.assertEqual(data["forecast_days"], 3)
                self.assertEqual([(r["stock_uom"], Decimal(r["total"])) for r in data["summaries"]],
                                 [("Nos", first + last), ("Box", Decimal(5))])
        weekly = aggregate(daily, self.items[:1], date(2027, 1, 1), date(2027, 1, 4), "Weekly")
        self.assertEqual(weekly["rows"][0]["period"], "2026-W53")
        self.assertEqual(weekly["rows"][0]["period_start"], "2026-12-28")
        self.assertEqual(weekly["rows"][0]["period_end"], "2027-01-03")
        self.assertEqual(weekly["rows"][0]["coverage_status"], "Partial")

    def test_zero_and_missing_are_distinct(self):
        daily = read_daily(json.dumps([self.row("2027-01-01", 0)]), self.origin, 31)
        data = aggregate(daily, self.items[:1], date(2027, 1, 1), date(2027, 1, 2), "Daily")
        self.assertEqual([(r["forecast_qty"], r["coverage_status"]) for r in data["rows"]],
                         [("0", "Complete"), (None, "Missing")])

    def test_malformed_and_duplicate_rows_fail_validation(self):
        row = self.row("2027-01-01", "1")
        for raw, error in (
            ("{[", "valid JSON array"),
            (json.dumps([row, row]), "duplicate item and date"),
            (json.dumps([self.row("2027-02-01", 1)]), "match the version origin and horizon"),
            (json.dumps([self.row("2027-01-01", "NaN")]), "finite"),
        ):
            with self.subTest(raw=raw), self.assertRaisesRegex(ValueError, error):
                read_daily(raw, self.origin, 31)

    def test_range_and_granularity_are_validated(self):
        daily = read_daily(json.dumps([self.row("2027-01-01", 1)]), self.origin, 31)
        with self.assertRaisesRegex(ValueError, "From Date"):
            aggregate(daily, self.items[:1], date(2027, 1, 2), date(2027, 1, 1), "Daily")
        with self.assertRaisesRegex(ValueError, "granularity"):
            aggregate(daily, self.items[:1], date(2027, 1, 1), date(2027, 1, 2), "Quarterly")
