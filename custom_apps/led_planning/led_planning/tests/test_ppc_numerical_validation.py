"""Independent numerical checks for the constrained PPC-WLS implementation.

The reference calculation below deliberately does not call the production
normal-equation or solver helpers.  For fixtures whose nonnegativity bounds
are inactive, it solves the equality-constrained KKT system independently and
compares the full 28-day production result.
"""
import unittest

from led_planning.engine.reconciliation import S, aggregate, ppc_wls, reconcile, weighted_objective, variance_weights, _project


def _solve(matrix, vector):
    """Small independent Gauss-Jordan solver used only by this test."""
    n = len(vector)
    augmented = [list(map(float, row)) + [float(vector[i])] for i, row in enumerate(matrix)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda row: abs(augmented[row][col]))
        if abs(augmented[pivot][col]) < 1e-12:
            raise AssertionError("validation fixture is singular")
        augmented[col], augmented[pivot] = augmented[pivot], augmented[col]
        scale = augmented[col][col]
        augmented[col] = [value / scale for value in augmented[col]]
        for row in range(n):
            if row == col:
                continue
            factor = augmented[row][col]
            augmented[row] = [augmented[row][j] - factor * augmented[col][j] for j in range(n + 1)]
    return [augmented[i][-1] for i in range(n)]


def _normal_independent(y_hat, variances):
    a = [[0.0] * 28 for _ in range(28)]
    rhs = [0.0] * 28
    for row_number, row in enumerate(S):
        weight = 1.0 / variances[row_number]
        for i in range(28):
            rhs[i] += weight * row[i] * y_hat[row_number]
            for j in range(28):
                a[i][j] += weight * row[i] * row[j]
    return a, rhs


def _kkt_prefix_solution(y_hat, variances, protection, target):
    """Exact equality-bound solution when all daily lower bounds are inactive."""
    a, rhs = _normal_independent(y_hat, variances)
    unconstrained = _solve(a, rhs)
    prefix = [1.0 if i < protection else 0.0 for i in range(28)]
    direction = _solve(a, prefix)
    multiplier = (sum(unconstrained[:protection]) - target) / sum(direction[:protection])
    return [unconstrained[i] - multiplier * direction[i] for i in range(28)]


class PPCNumericalValidationTests(unittest.TestCase):
    def test_calibration_uses_centered_sample_variance(self):
        # Three biased errors 8,10,12 have sample variance 4; mean square is 104.
        weights = variance_weights([[8.0] * 35, [10.0] * 35, [12.0] * 35])
        self.assertEqual(weights, [4.0] * 35)
        with self.assertRaisesRegex(ValueError, "at least two"):
            variance_weights([[1.0] * 35])
        with self.assertRaisesRegex(ValueError, "finite"):
            variance_weights([[1.0] * 35, [float("nan")] * 35])
        with self.assertRaisesRegex(ValueError, "finite"):
            ppc_wls([float("nan")] * 35, [1.0] * 35, [1.0] * 28)

    def test_lower_projection_handles_negative_active_coordinates(self):
        # Independent analytic solution: min ||x-(-100,1)||² subject to
        # x>=0 and x0+x1>=10 is (0,10), not (4.5,5.5).
        actual = _project([-100.0, 1.0] + [0.0] * 26, 10.0, 100.0, 2)
        self.assertEqual(actual[:2], [0.0, 10.0])

    def test_zero_baseline_uses_scale_only_for_upper_band(self):
        result = ppc_wls(aggregate([1.0] * 28), [1.0] * 35, [0.0] * 28, delta=.05, calibration_scale=20)
        self.assertEqual(result["lower"], 0.0)
        self.assertEqual(result["upper"], 1.0)
        self.assertFalse(result["fallback"])
        self.assertLessEqual(result["protection_sum"], 1.000001)
        fixed = ppc_wls(aggregate([1.0] * 28), [1.0] * 35, [0.0] * 28, delta=0, calibration_scale=20)
        self.assertEqual(fixed["upper"], 0.0)
        self.assertAlmostEqual(fixed["protection_sum"], 0.0)

    def test_ppc_matches_independent_kkt_lower_and_upper_fixtures(self):
        baseline, variances = [10.0] * 28, [1.0] * 35
        for total, expected_bound in ((0.0, 133.0), (500.0, 147.0)):
            y_hat = aggregate(baseline)
            y_hat[0] = total
            actual = ppc_wls(y_hat, variances, baseline, delta=.05)
            expected = _kkt_prefix_solution(y_hat, variances, 14, expected_bound)
            self.assertFalse(actual["fallback"])
            self.assertEqual(actual["solver_status"], "optimal_within_tolerance")
            self.assertGreater(min(expected), 0.0)  # KKT fixture has no active b>=0 bounds.
            self.assertAlmostEqual(sum(actual["daily"][:14]), expected_bound, places=6)
            self.assertLess(max(abs(left - right) for left, right in zip(actual["daily"], expected)), 2e-6)
            self.assertAlmostEqual(actual["objective"], weighted_objective(expected, y_hat, variances), places=5)
            self.assertEqual(aggregate(actual["daily"]), actual["nodes"])

    def test_ols_wls_stationarity_supported_deltas_and_fallback(self):
        baseline, variances = [10.0] * 28, [1.0] * 35
        y_hat = aggregate(baseline)
        y_hat[0] = 500.0
        wls = reconcile(y_hat, variances)
        a, rhs = _normal_independent(y_hat, variances)
        residual = [sum(a[i][j] * wls["daily"][j] for j in range(28)) - rhs[i] for i in range(28)]
        self.assertLess(max(abs(value) for value in residual), 1e-7)
        for delta in (0, .025, .05, .10):
            output = ppc_wls(y_hat, variances, baseline, delta=delta)
            self.assertFalse(output["fallback"])
            self.assertLessEqual(output["lower"] - 1e-6, output["protection_sum"])
            self.assertLessEqual(output["protection_sum"], output["upper"] + 1e-6)
        fallback = ppc_wls(y_hat, variances, baseline, max_iter=0)
        self.assertTrue(fallback["fallback"])
        self.assertEqual(fallback["solver_status"], "fallback_daily_baseline")

