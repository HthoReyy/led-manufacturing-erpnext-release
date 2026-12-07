import json
import math
import unittest
from datetime import date, timedelta
from types import SimpleNamespace
from unittest.mock import patch

from led_planning.adapters import forecast as adapter
from led_planning.engine import operational_forecast as operational
from led_planning.engine.forecasting import forecast, reconciled_forecast
from led_planning.engine.reconciliation import aggregate
from led_planning.engine.synthetic_demand import generate


class OperationalForecastTests(unittest.TestCase):
    origin = date(2026, 11, 16)

    @classmethod
    def setUpClass(cls):
        cls.rows = [r for r in generate(start="2024-11-01", months=25)["rows"]
                    if r["item_code"] == "LED-DOWNLIGHT-9W"]

    def test_first_block_matches_prior_successful_methods(self):
        end = self.origin + timedelta(days=28)
        for method in sorted(operational.METHODS):
            with self.subTest(method=method):
                baseline = (reconciled_forecast(self.rows, self.origin, method)
                            if method in operational.RECONCILED else forecast(self.rows, self.origin, 28, method))
                revised = operational.generate_projection(self.rows, self.origin, end, method)["rows"]
                self.assertEqual(len(revised), 28)
                for old, new in zip(baseline, revised, strict=True):
                    self.assertEqual(old["forecast_date"], new["forecast_date"])
                    self.assertAlmostEqual(float(old["forecast_qty"]), float(new["forecast_qty"]), delta=1e-8)

    def test_reconciled_methods_execute_each_block_with_original_calibration(self):
        end = self.origin + timedelta(days=87)
        for method in sorted(operational.RECONCILED):
            with (
                self.subTest(method=method),
                patch.object(operational, "calibration_error_vectors", wraps=operational.calibration_error_vectors) as fit,
                patch.object(operational, "reconcile", wraps=operational.reconcile) as solve,
                patch.object(operational, "ppc_wls", wraps=operational.ppc_wls) as ppc,
            ):
                result = operational.generate_projection(self.rows, self.origin, end, method)
                self.assertEqual(len(result["rows"]), 87)
                self.assertEqual({r["method"] for r in result["rows"]}, {method})
                self.assertEqual({r["projection_kind"] for r in result["rows"]}, {"reconciled"})
                calls = ppc.call_args_list if method == "ppc_wls" else solve.call_args_list
                self.assertEqual(len(calls), 4)
                self.assertNotEqual(calls[0].args[0], calls[1].args[0])
                self.assertTrue(all(call.args[1] == calls[0].args[1] for call in calls))
                if method == "ols":
                    fit.assert_not_called()
                    self.assertIsNone(calls[0].args[1])
                else:
                    fit.assert_called_once()
                    actuals, anchors = fit.call_args.args
                    self.assertEqual(max(r["demand_date"] for r in actuals), str(self.origin))
                    self.assertEqual([self.origin - timedelta(days=n) for n in (84, 56, 28)], anchors)
                if method == "ppc_wls":
                    self.assertTrue(all(call.args[2:] == calls[0].args[2:] for call in calls))
                for block in result["metadata"]["diagnostics"]:
                    self.assertEqual(len(block["daily"]), 28)
                    self.assertEqual(aggregate(block["daily"]), block["nodes"])
                    self.assertTrue(all(math.isfinite(v) and v >= 0 for v in block["daily"]))
                    if method == "ppc_wls":
                        self.assertFalse(block["fallback"])
                        self.assertLessEqual(block["protection_sum"], block["upper"] + 1e-6)
                        self.assertGreaterEqual(block["protection_sum"], block["lower"] - 1e-6)

    def test_future_actuals_and_partial_block_do_not_change_shared_forecasts(self):
        end = self.origin + timedelta(days=89)
        altered = [dict(r, quantity="999999") if r["demand_date"] > str(self.origin) else r for r in self.rows]
        for method in operational.METHODS:
            with self.subTest(method=method):
                result = operational.generate_projection(self.rows, self.origin, end, method)
                self.assertEqual(result, operational.generate_projection(altered, self.origin, end, method))
                extended = operational.generate_projection(self.rows, self.origin, end + timedelta(days=28), method)
                self.assertEqual(result["rows"], [dict(row, horizon=89) for row in extended["rows"][:89]])
                self.assertEqual([str(self.origin + timedelta(days=n)) for n in range(1, 90)],
                                 [r["forecast_date"] for r in result["rows"]])
                self.assertEqual(result["metadata"]["calibration"], extended["metadata"]["calibration"])

    def test_baseline_methods_follow_distinct_weekday_patterns_for_distant_months(self):
        start = self.origin - timedelta(days=55)
        history = [{"item_code": "A", "demand_date": str(start + timedelta(days=i)),
                    "quantity": str(i % 7 + 8 * (i // 7))} for i in range(56)]
        for method, offset in (("seasonal_naive", 56), ("weekday_mean", 28)):
            with self.subTest(method=method):
                result = operational.generate_projection(history, self.origin, self.origin + timedelta(days=150), method)
                self.assertEqual([float(r["forecast_qty"]) for r in result["rows"]], [offset + i % 7 for i in range(150)])
                self.assertEqual({r["method"] for r in result["rows"]}, {method})

    def test_28_29_30_and_31_day_months_keep_full_continuous_coverage(self):
        for month, length in (("2026-12", 31), ("2027-02", 28), ("2027-04", 30), ("2028-02", 29)):
            with self.subTest(month=month):
                first, last = operational.month_bounds(month)
                offset = timedelta(days=365) if month == "2028-02" else timedelta(0)
                history = [dict(r, demand_date=str(date.fromisoformat(r["demand_date"]) + offset)) for r in self.rows]
                origin = self.origin + offset
                result = operational.generate_projection(history, origin, last, "wls")
                self.assertEqual(len(result["rows"]), (last - origin).days)
                self.assertEqual(len([r for r in result["rows"] if r["forecast_date"] >= str(first)]), length)
                self.assertEqual({r["method"] for r in result["rows"]}, {"wls"})
        last = self.origin + timedelta(days=366)
        self.assertEqual(len(operational.generate_projection(self.rows, self.origin, last, "wls")["rows"]), 366)
        with self.assertRaisesRegex(ValueError, "Coverage"):
            operational.generate_projection(self.rows, self.origin, last + timedelta(days=1), "wls")

    def test_insufficient_missing_or_bad_history_fails(self):
        recent = [r for r in self.rows if "2026-11-01" <= r["demand_date"] <= str(self.origin)]
        with self.assertRaisesRegex(operational.ForecastFailure, "INSUFFICIENT_HISTORY"):
            operational.generate_projection(recent, self.origin, "2026-12-14", "ppc_wls")
        for rows in (recent[:4] + recent[5:], [*recent[:-1], dict(recent[-1], quantity="NaN")]):
            with self.assertRaisesRegex(operational.ForecastFailure, "INVALID_HISTORY"):
                operational.generate_projection(rows, self.origin, "2026-12-14", "weekday_mean")
        for rows, method in (([], "weekday_mean"), (self.rows, "invalid")):
            with self.assertRaises(ValueError):
                operational.generate_projection(rows, self.origin, "2026-12-14", method)

    def test_solver_failure_cannot_be_returned_as_a_selected_method(self):
        with patch.object(operational, "reconcile", side_effect=ValueError("failed solve")):
            with self.assertRaisesRegex(operational.ForecastFailure, "METHOD_FAILED"):
                operational.generate_projection(self.rows, self.origin, "2026-12-14", "wls")
        with patch.object(operational, "ppc_wls", return_value={
            "method": "PPC-WLS", "daily": [2.0] * 28, "fallback": True,
        }):
            with self.assertRaisesRegex(operational.ForecastFailure, "METHOD_FAILED"):
                operational.generate_projection(self.rows, self.origin, "2026-12-14", "ppc_wls")

    def test_stale_explicit_policy_and_future_rejection(self):
        rows = [{
            "item_code": "FG", "forecast_origin": "2026-11-13",
            "forecast_date": str(date(2026, 11, 14) + timedelta(days=n)),
            "forecast_qty": "1", "method": "weekday_mean", "horizon": 28,
        } for n in range(28)]
        doc = SimpleNamespace(company="C", status="Approved", forecast_origin="2026-11-13", planning_horizon=28,
                              forecast_json=json.dumps(rows), name="F", method="weekday_mean", variant="Raw",
                              data_source="test", check_permission=lambda _: None)
        with patch.object(adapter.frappe, "get_doc", return_value=doc):
            with self.assertRaises(ValueError):
                adapter.demands_from_version("F", "C", "2026-11-16")
            demands, meta = adapter.demands_from_version("F", "C", "2026-11-16", stale_policy="drop_past_targets")
            self.assertEqual(meta["dropped_historical_targets"], 2)
            self.assertEqual(len(demands), 26)
            with self.assertRaises(ValueError):
                adapter.demands_from_version("F", "C", "2026-11-12", stale_policy="drop_past_targets")
