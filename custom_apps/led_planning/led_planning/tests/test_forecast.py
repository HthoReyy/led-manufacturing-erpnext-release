import json
import unittest

from led_planning.engine.explosion import PlanningError
from led_planning.engine.forecast import consume_confirmed, from_csv, from_json
from led_planning.engine.synthetic_demand import generate
from led_planning.engine.forecasting import validate_daily, forecast as daily_forecast, reconcile_temporal, evaluate, to_mrp_demands, seasonal_naive
from datetime import date, timedelta
from decimal import Decimal
from led_planning.engine.rolling import run as rolling_run
from led_planning.engine.manufacturing_simulator import _predictions


VERSION = {"id": "F-RAW-01", "variant": "Raw", "method": "Example", "generation_date": "2026-11-01"}
CSV = "item,period_start,period_end,qty\nLED-DOWNLIGHT-9W,2026-11-01,2026-11-30,20\nLED-DOWNLIGHT-12W,2026-11-01,2026-11-30,8\n"


class ForecastTests(unittest.TestCase):

    def test_seasonal_naive_repeats_each_weekday_for_full_horizon(self):
        origin = date(2026, 1, 7)
        history = {origin - timedelta(days=6-i): Decimal(i+1) for i in range(7)}
        self.assertEqual([qty for _, qty in seasonal_naive(history, origin, 28)], list(history.values()) * 4)
        del history[origin - timedelta(days=2)]
        history[origin - timedelta(days=7)] = Decimal(99)
        with self.assertRaisesRegex(ValueError, "seven most recent"):
            seasonal_naive(history, origin)

    def test_deployable_methods_ignore_modified_future_observations(self):
        rows = generate(seed=42)["rows"]
        origin = "2026-09-03"
        altered = [dict(row, quantity="999999") if row["demand_date"] > origin else row for row in rows]
        for method in ("seasonal_naive", "weekday_mean", "independent_daily", "ols", "wls", "ppc_wls"):
            with self.subTest(method=method):
                self.assertEqual(_predictions(rows, origin, method), _predictions(altered, origin, method))

    def test_forecast_demand_is_unique_finite_and_consumed_once_per_item_date(self):
        rows = [{"item_code": "LED-9W", "forecast_date": "2026-11-06", "forecast_qty": "10.2"},
                {"item_code": "LED-12W", "forecast_date": "2026-11-06", "forecast_qty": "3"}]
        actual = to_mrp_demands(rows, "F", [{"id": "SO-1", "item": "LED-9W", "date": "2026-11-06", "qty": 4}, {"id": "SO-2", "item": "LED-12W", "date": "2026-11-06", "qty": 5}])
        self.assertEqual([(r["item"], r["qty"]) for r in actual], [("LED-9W", "7")])
        with self.assertRaisesRegex(PlanningError, "Duplicate forecast"):
            to_mrp_demands(rows + [dict(rows[0])], "F")
        with self.assertRaises(PlanningError):
            to_mrp_demands([dict(rows[0], forecast_qty="NaN")], "F")
        with self.assertRaises(PlanningError):
            to_mrp_demands(rows, "F", [{"item": "LED-9W", "date": "2026-11-06", "qty": -1}])

    def test_seeded_synthetic_led_dataset_is_reproducible_and_24_months(self):
        first = generate(seed=42)
        self.assertEqual(first, generate(seed=42))
        self.assertEqual(len(first["rows"]), 3 * 730)
        self.assertEqual(first["configuration"]["end"], "2026-10-31")
        self.assertEqual({r["item_code"] for r in first["rows"]}, {"LED-DOWNLIGHT-9W", "LED-DOWNLIGHT-12W", "LED-INDUSTRIAL-CUSTOM"})

    def test_daily_baselines_are_leakage_safe_coherent_and_convert_to_mrp(self):
        rows = generate(seed=42)["rows"]
        series = validate_daily(rows); self.assertEqual(len(series["LED-DOWNLIGHT-9W"]), 730)
        daily = daily_forecast(rows, "2026-09-30", method="seasonal_naive")
        self.assertEqual(len(daily), 84)
        hierarchy = reconcile_temporal(daily)
        self.assertEqual(sum(float(x["forecast_qty"]) for x in hierarchy["weekly"] if x["item_code"] == "LED-DOWNLIGHT-9W"), sum(float(x["forecast_qty"]) for x in daily if x["item_code"] == "LED-DOWNLIGHT-9W"))
        demands = to_mrp_demands(daily, "F-TEST", [{"item":"LED-DOWNLIGHT-9W", "date":"2026-10-01", "qty":999}])
        self.assertFalse(any(d["item"] == "LED-DOWNLIGHT-9W" and d["date"] == "2026-10-01" for d in demands))
        self.assertEqual(evaluate(rows, ["2026-09-02"], method="weekday_mean")["observations"], 84)
        first = rolling_run(rows, ["2026-09-02"], method="seasonal_naive")
        self.assertEqual(first, rolling_run(rows, ["2026-09-02"], method="seasonal_naive"))
    def test_csv_and_json_are_equivalent(self):
        snapshot = from_csv(VERSION, CSV)
        self.assertEqual(snapshot, from_json(json.dumps(snapshot)))
        reconciled = dict(VERSION, id="F-REC-01", variant="Reconciled")
        self.assertEqual(from_csv(reconciled, CSV)["version"]["variant"], "Reconciled")

    def test_confirmed_consumes_forecast_only_in_same_period(self):
        confirmed = [{"id": "SO-1", "item": "LED-DOWNLIGHT-9W", "date": "2026-11-10", "qty": 12},
                     {"id": "SO-2", "item": "LED-DOWNLIGHT-12W", "date": "2026-11-15", "qty": 10},
                     {"id": "SO-3", "item": "LED-DOWNLIGHT-9W", "date": "2026-12-01", "qty": 100}]
        before = json.dumps(confirmed, sort_keys=True)
        rows = {r["item"]: r for r in consume_confirmed(from_csv(VERSION, CSV), confirmed)["rows"]}
        self.assertEqual(rows["LED-DOWNLIGHT-9W"]["residual_forecast"], "8")
        self.assertEqual(rows["LED-DOWNLIGHT-9W"]["confirmed_in_period"], "12")
        self.assertEqual(rows["LED-DOWNLIGHT-12W"]["residual_forecast"], "0")
        self.assertEqual(rows["LED-DOWNLIGHT-12W"]["confirmed_in_period"], "10")
        self.assertEqual(json.dumps(confirmed, sort_keys=True), before)

    def test_overlap_duplicate_and_bad_values_rejected(self):
        with self.assertRaisesRegex(PlanningError, "Overlapping"):
            from_csv(VERSION, CSV + "LED-DOWNLIGHT-9W,2026-11-30,2026-12-31,3\n")
        with self.assertRaises(PlanningError):
            from_csv(VERSION, CSV.replace(",20\n", ",-1\n"))
        with self.assertRaises(PlanningError):
            from_csv(VERSION, "qty,item\n1,A\n")
        demand = {"id": "x", "item": "LED-DOWNLIGHT-9W", "date": "2026-11-02", "qty": 1}
        with self.assertRaisesRegex(PlanningError, "unique"):
            consume_confirmed(from_csv(VERSION, CSV), [demand, demand])


if __name__ == "__main__":
    unittest.main()
