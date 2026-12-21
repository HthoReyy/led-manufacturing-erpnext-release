"""Temporal reconciliation of 35 forecasts into one daily path: WLS and PPC-WLS.

Van, Dang and Tran, "Decision-Aware Temporal Forecast Reconciliation for Inventory
Replenishment", section 3.4. Nodes in order: one 28-day total, two 14-day, four 7-day,
28 daily values.
"""
import numpy as np
from scipy.optimize import nnls

HORIZON = 28
S = np.vstack([np.kron(np.eye(HORIZON // size), np.ones(size)) for size in (28, 14, 7, 1)])
NODES = len(S)


def variance_weights(errors, floor=1e-4):
    """Error variance of every node over the calibration origins, with a positive floor."""
    errors = np.asarray(errors, float)
    if errors.ndim != 2 or errors.shape[0] < 2 or errors.shape[1] != NODES or not np.isfinite(errors).all():
        raise ValueError("At least two finite calibration errors of 35 nodes are required")
    variance = errors.var(axis=0, ddof=1)
    positive = variance[variance > 0]
    return np.maximum(variance, max(floor, np.median(positive) * 1e-3 if positive.size else 0))


def protection_scale(actual_paths, protection):
    """Demand scale from calibration data only. It replaces a baseline volume near zero."""
    totals = np.asarray(actual_paths, float)[:, :protection].sum(axis=1)
    return max(1.0, float(np.median(totals[totals > 0])) if (totals > 0).any() else 1.0)


def ppc_wls(y_hat, variance, baseline, delta=0.05, protection=14, scale=1.0):
    """Minimise (Sb - y)' W^-1 (Sb - y), b >= 0, with the first P days within (1 +- delta) of the baseline.

    The problem is convex. When the nonnegative optimum breaks one bound, that bound is active and
    its multiplier is found by bisection, because the protected volume falls as the multiplier grows.
    An invalid solution returns the daily baseline and says so.
    """
    y_hat, variance, baseline = (np.asarray(v, float) for v in (y_hat, variance, baseline))
    if y_hat.shape != (NODES,) or variance.shape != (NODES,) or baseline.shape != (HORIZON,) or not 1 <= protection <= HORIZON:
        raise ValueError("Expected 35 node forecasts, 35 variances and a 28-day baseline")
    baseline = np.maximum(baseline, 0)
    volume = float(baseline[:protection].sum())
    lower, upper = ((1 - delta) * volume, (1 + delta) * volume) if volume > 1e-8 else (0.0, delta * scale)
    weighted = S.T / variance
    root = np.linalg.cholesky(weighted @ S)
    target = weighted @ y_hat
    prefix = (np.arange(HORIZON) < protection).astype(float)

    def solve(multiplier):
        return nnls(root.T, np.linalg.solve(root, target - multiplier * prefix))[0]

    try:
        path, active = solve(0.0), "none"
        total = path @ prefix
        if not lower <= total <= upper:
            bound, sign, active = (upper, 1.0, "upper") if total > upper else (lower, -1.0, "lower")
            step = float(np.abs(target).max()) or 1.0
            while sign * (solve(sign * step) @ prefix - bound) > 0:
                step *= 2
                if step > 1e18:
                    raise ValueError("The bound cannot be reached")
            low, high = 0.0, step
            for _ in range(200):
                middle = (low + high) / 2
                low, high = (middle, high) if sign * (solve(sign * middle) @ prefix - bound) > 0 else (low, middle)
            path = solve(sign * high)
        total, slack = path @ prefix, 1e-6 * max(1.0, upper)
        if not np.isfinite(path).all() or not lower - slack <= total <= upper + slack:
            raise ValueError("The solution is outside its bounds")
        fallback = False
    except (ValueError, RuntimeError, np.linalg.LinAlgError):
        path, active, fallback = baseline, "none", True
    return {"daily": path, "fallback": fallback, "active_bound": active, "lower": lower, "upper": upper,
            "protected": float(path[:protection].sum()), "baseline": volume}
