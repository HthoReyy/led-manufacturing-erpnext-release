"""Site-free Feature 01 regression cases. No Frappe bootstrap."""
from datetime import date, timedelta
from decimal import Decimal
import unittest
from unittest.mock import patch

from led_planning.engine.forecast_evaluation import behavior, compatible_uom_metrics, evaluate, metrics
from led_planning.engine.operational_forecast import ForecastFailure, generate_projection
from led_planning.engine.historical_dataset import START, date_leaf, days, merkle_levels, proof_for, verify_proof
from led_planning.engine.synthetic_demand import DEFAULTS
from led_planning.tools.historical_demand_dataset import prepare


def observations(end):
    return [{"item_code": "A", "demand_date": str(day), "quantity": "10"}
            for day in days(START, end)]


class HistoricalDatasetTests(unittest.TestCase):
    def test_manifest_fixed_seed_and_full_date_bound(self):
        config = {"company": "Company", "synthetic_customer": "Synthetic", "currency": "VND",
                  "selling_price_list": "Standard Selling", "generator_version": "test",
                  "scope": {item: {"uom": "Nos", "warehouse": "FG", "rate": "1"} for item in DEFAULTS}}
        manifest, levels = prepare(config)
        again, _ = prepare(config)
        self.assertEqual(manifest, again)
        self.assertEqual(len(manifest["days"]), 1277)
        self.assertEqual(manifest["days"][-1]["date"], "2027-06-30")
        for index in (0, 500, 1276):
            payload = manifest["days"][index]
            proof = proof_for(levels, index)
            root = manifest["manifest_merkle_root"]
            self.assertEqual(len(proof), 11)
            self.assertTrue(verify_proof(date_leaf(manifest["identity"], payload), index, 1277, proof, root))
            self.assertFalse(verify_proof(date_leaf(manifest["identity"], {**payload, "date": "2025-01-01"}),
                                          index, 1277, proof, root))

    def test_odd_tree_and_malformed_proof(self):
        leaves = [date_leaf({}, {"i": i}) for i in range(5)]
        levels = merkle_levels(leaves)
        proof = proof_for(levels, 4)
        root = levels[-1][0].hex()
        self.assertTrue(verify_proof(leaves[4], 4, 5, proof, root))
        for invalid in (proof[:-1], proof + proof, ["?" * 64, *proof[1:]],
                        [leaves[3].hex(), *proof[1:]]):
            self.assertFalse(verify_proof(leaves[4], 4, 5, invalid, root))
        self.assertFalse(verify_proof(leaves[4], 3, 5, proof, root))


class EvaluationTests(unittest.TestCase):
    def test_requested_range_preserves_unverified_and_partial_periods(self):
        first = START + timedelta(days=56)
        verified = first + timedelta(days=27)
        last = first + timedelta(days=68)
        periods, excluded, rows, _ = evaluate(observations(verified), ["A"], first, last, 28,
                                              ["seasonal_naive", "weekday_mean"], {})
        self.assertEqual(len(periods), 1)
        self.assertEqual([p["reason"] for p in excluded], ["UNVERIFIED_TARGET", "PARTIAL_TARGET"])
        self.assertEqual(excluded[-1]["end"], str(last))
        self.assertEqual(len(rows), 56)
        self.assertEqual({r["requested_method"] for r in rows}, {"seasonal_naive", "weekday_mean"})

    def test_target_actuals_change_scores_without_changing_forecast(self):
        first = START + timedelta(days=310)
        last = first + timedelta(days=30)
        history = observations(last)
        amended = [dict(row, quantity="12") if row["demand_date"] >= str(first) else row for row in history]
        args = (["A"], first, last, 31, ["wls"], {})
        old, _, old_detail, _ = evaluate(history, *args)
        new, _, new_detail, _ = evaluate(amended, *args)
        self.assertEqual(old[0]["input_hash"], new[0]["input_hash"])
        self.assertNotEqual(old[0]["target_hash"], new[0]["target_hash"])
        self.assertEqual([r["forecast_qty"] for r in old_detail], [r["forecast_qty"] for r in new_detail])
        self.assertAlmostEqual(new[0]["metrics"]["wls"]["A"]["bias"], -2)
        self.assertEqual([r["phase"] for r in new_detail[-3:]], ["reconciled"] * 3)

    def test_calendar_evaluation_with_gap_scores_only_shared_target_observations(self):
        first, last, origin = date(2025, 3, 1), date(2025, 3, 31), date(2024, 12, 29)
        actual = [dict(row, quantity=str((index * 7) % 23))
                  for index, row in enumerate(observations(last))]
        methods = ["wls", "weekday_mean"]
        periods, excluded, detail, _ = evaluate(actual, ["A"], first, last, None, methods, {}, gap_days=61)
        self.assertEqual(excluded, [])
        self.assertEqual([(p["origin"], p["first_lead"], p["target_days"]) for p in periods],
                         [(str(origin), 62, 31)])
        targets = {str(d) for d in days(first, last)}
        for method in methods:
            scored = [row for row in detail if row["requested_method"] == method]
            self.assertEqual({row["forecast_date"] for row in scored}, targets)
            generated = generate_projection(actual, origin, last, method)["rows"]
            self.assertEqual([row["forecast_qty"] for row in scored],
                             [row["forecast_qty"] for row in generated if row["forecast_date"] in targets])
        changed = [dict(row, quantity="400") if row["demand_date"] > str(origin) else row for row in actual]
        new_periods, _, revised, _ = evaluate(changed, ["A"], first, last, None, methods, {}, gap_days=61)
        self.assertEqual([r["forecast_qty"] for r in detail], [r["forecast_qty"] for r in revised])
        self.assertNotEqual(periods[0]["metrics"], new_periods[0]["metrics"])

    def test_failed_method_excludes_period_without_scoring_any_method(self):
        first, last = date(2025, 2, 1), date(2025, 2, 28)

        def projection(past, origin, end, method, **settings):
            if method == "wls":
                raise ForecastFailure("METHOD_FAILED")
            return generate_projection(past, origin, end, method, **settings)

        with patch("led_planning.engine.forecast_evaluation.generate_projection", side_effect=projection):
            periods, excluded, detail, combined = evaluate(observations(last), ["A"], first, last, None,
                                                            ["weekday_mean", "wls"], {})
        self.assertEqual(periods, [])
        self.assertEqual(detail, [])
        self.assertFalse(combined)
        self.assertEqual([(p["reason"], p["method"]) for p in excluded], [("METHOD_FAILED", "wls")])

    def test_metrics_use_signed_bias_and_zero_actual_wape(self):
        self.assertEqual(metrics([(Decimal(3), Decimal(1)), (Decimal(1), Decimal(3))]),
                         dict(count=2, mae=2.0, rmse=2.0, wape=100.0, bias=0.0))
        self.assertIsNone(metrics([(Decimal(1), Decimal(0))])["wape"])

    def test_fallback_and_extension_are_distinct(self):
        diagnostic = {"diagnostics": {"fallback": True, "reason": "Unavailable"}}
        row = {"method": "weekday_mean", "projection_kind": "native_28_day"}
        self.assertEqual(behavior(row, "wls", diagnostic), ("fallback", "Unavailable"))
        row["projection_kind"] = "recursive_weekday_mean"
        self.assertEqual(behavior(row, "wls", diagnostic), ("recursive_extension", None))

    def test_pooling_recomputes_wape_and_keeps_unlike_units_separate(self):
        pairs = {"A": [(Decimal(2), Decimal(1))], "B": [(Decimal(11), Decimal(10))],
                 "C": [(Decimal(100), Decimal(0))]}
        result = compatible_uom_metrics(pairs, {"A": "Nos", "B": "Nos", "C": "kg"})
        self.assertEqual(set(result), {"Nos"})
        self.assertAlmostEqual(result["Nos"]["wape"], 200 / 11)
        self.assertEqual(result["Nos"]["count"], 2)
