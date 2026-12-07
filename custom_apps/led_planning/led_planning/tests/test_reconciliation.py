import unittest
from led_planning.engine.reconciliation import S, aggregate, reconcile, variance_weights, ppc_wls, protection_scale, _project
from led_planning.engine.synthetic_demand import generate
from led_planning.engine.forecasting import multi_resolution_forecast, calibration_error_vectors
from led_planning.engine.rolling import run as rolling_run


class ReconciliationTests(unittest.TestCase):
    def test_35_by_28_summing_matrix_maps_known_daily_path(self):
        daily = list(range(1, 29)); nodes = aggregate(daily)
        self.assertEqual((len(S), len(S[0])), (35, 28))
        self.assertEqual(nodes[0], sum(daily)); self.assertEqual(nodes[1:3], [sum(daily[:14]), sum(daily[14:])])
        self.assertEqual(nodes[3:7], [sum(daily[i:i+7]) for i in range(0, 28, 7)])
        self.assertEqual(nodes[7:], daily)

    def test_ols_wls_and_ppc_are_nonnegative_coherent_and_bound_protection(self):
        baseline = [10.0] * 28; y = aggregate(baseline)
        y[0] = 420; y[1] = 230; y[3] = 120  # deliberately incoherent independent aggregates
        ols = reconcile(y); self.assertEqual(aggregate(ols["daily"]), ols["nodes"])
        weights = variance_weights([[0.0] * 35, [1.0] * 35])
        wls = reconcile(y, weights); self.assertTrue(all(x >= 0 for x in wls["daily"]))
        ppc = ppc_wls(y, weights, baseline, delta=0, calibration_scale=1)
        self.assertFalse(ppc["fallback"]); self.assertAlmostEqual(ppc["protection_sum"], 140.0, places=5)
        self.assertTrue(all(x >= 0 for x in ppc["daily"]))

    def test_independent_symmetric_weighted_and_active_band_oracles(self):
        nodes = [336] + [168] * 2 + [84] * 4 + [10] * 28
        variances = [64] + [32] * 2 + [16] * 4 + [4] * 28
        expected = (
            (reconcile(nodes)["daily"], [11.96] * 28),
            (reconcile(nodes, variances)["daily"], [11.68] * 28),
            (reconcile(nodes, variances[:21] + [16] * 14)["daily"],
             [2990 / 257] * 14 + [3074 / 257] * 14),
        )
        for actual, oracle in expected:
            for result, value in zip(actual, oracle, strict=True):
                self.assertAlmostEqual(result, value, delta=1e-8)
        constrained = ppc_wls(nodes, variances, [10] * 28, review_days=14, lead_days=14)
        self.assertFalse(constrained["fallback"])
        self.assertAlmostEqual(constrained["protection_sum"], 294, delta=1e-8)
        for value in constrained["daily"]:
            self.assertAlmostEqual(value, 10.5, delta=1e-8)
        zero = ppc_wls(nodes, variances, [0] * 28, delta=0.05, review_days=14, lead_days=14,
                       calibration_scale=100)
        self.assertFalse(zero["fallback"])
        self.assertEqual((zero["lower"], zero["upper"]), (0, 5))
        self.assertAlmostEqual(zero["protection_sum"], zero["upper"], delta=1e-8)

    def test_ppc_prefix_projection_is_nonnegative_simplex_projection(self):
        # The closest nonnegative vector with sum 5 to [10, 1] is [5, 0].
        # Proportional scaling would incorrectly produce [4.545..., .454...].
        projected = _project([10.0, 1.0] + [0.0] * 26, 0.0, 5.0, 2)
        self.assertEqual(projected[:2], [5.0, 0.0])
        self.assertEqual(sum(projected[:2]), 5.0)

    def test_independent_multiresolution_calibration_variance(self):
        rows = generate(seed=9)["rows"]
        result = multi_resolution_forecast(rows, "2026-09-30")
        self.assertEqual(len(result["LED-DOWNLIGHT-9W"]["y_hat"]), 35)
        self.assertNotEqual(sum(result["LED-DOWNLIGHT-9W"]["daily_baseline"]), result["LED-DOWNLIGHT-9W"]["y_hat"][0])
        errors = calibration_error_vectors(rows, ["2026-07-01", "2026-08-01"])
        self.assertEqual(len(variance_weights(errors["LED-DOWNLIGHT-9W"])), 35)
        self.assertGreaterEqual(protection_scale([[0]*28, [3]*28]), 1)
        self.assertEqual(rolling_run(rows, ["2026-09-30"], method="ppc_wls")["method"], "ppc_wls")
