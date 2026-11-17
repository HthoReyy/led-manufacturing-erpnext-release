"""35-node temporal OLS/WLS/PPC-WLS reconciliation from the provided paper.

Pure Python keeps the thesis app reproducible in the supplied Bench. PPC uses a
projected-gradient solver for the stated convex diagonal-WLS quadratic; it is an
adaptation, not the paper's original LightGBM training implementation.
"""
from statistics import median
from math import isfinite

HORIZON = 28


def summing_matrix():
    """Rows: 28-day total, 2 biweekly, 4 weekly, 28 daily = 35 × 28."""
    rows = [[1.0] * 28]
    rows += [[1.0 if 14 * j <= i < 14 * (j + 1) else 0.0 for i in range(28)] for j in range(2)]
    rows += [[1.0 if 7 * j <= i < 7 * (j + 1) else 0.0 for i in range(28)] for j in range(4)]
    rows += [[1.0 if i == j else 0.0 for i in range(28)] for j in range(28)]
    return rows


S = summing_matrix()


def aggregate(daily):
    if len(daily) != HORIZON: raise ValueError("daily path must have 28 values")
    return [sum(row[i] * float(daily[i]) for i in range(HORIZON)) for row in S]


def _solve(a, b):
    """Gaussian elimination with a small diagonal ridge for stable normal equations."""
    n = len(b); x = [list(row) + [float(b[i])] for i, row in enumerate(a)]
    for i in range(n):
        pivot = max(range(i, n), key=lambda r: abs(x[r][i]))
        if abs(x[pivot][i]) < 1e-10: raise ValueError("singular reconciliation normal equation")
        x[i], x[pivot] = x[pivot], x[i]
        scale = x[i][i]; x[i] = [v / scale for v in x[i]]
        for r in range(n):
            if r != i:
                factor = x[r][i]
                if factor: x[r] = [x[r][c] - factor * x[i][c] for c in range(n + 1)]
    return [x[i][-1] for i in range(n)]


def _normal(y_hat, variances):
    if len(y_hat) != 35 or len(variances) != 35: raise ValueError("35 node forecasts and variances required")
    if any(not isfinite(float(v)) for v in y_hat) or any(not isfinite(float(v)) or float(v) <= 0 for v in variances):
        raise ValueError("forecasts must be finite and variances positive and finite")
    a = [[0.0] * 28 for _ in range(28)]; b = [0.0] * 28
    for r, row in enumerate(S):
        weight = 1.0 / max(float(variances[r]), 1e-8)
        for i in range(28):
            b[i] += weight * row[i] * float(y_hat[r])
            for j in range(28): a[i][j] += weight * row[i] * row[j]
    for i in range(28): a[i][i] += 1e-10
    return a, b


def reconcile(y_hat, variances=None, nonnegative=True):
    """OLS when variances omitted, diagonal WLS otherwise; returns coherent path."""
    variances = [1.0] * 35 if variances is None else variances
    a, b = _normal(y_hat, variances); daily = _solve(a, b)
    if nonnegative: daily = [max(0.0, x) for x in daily]
    return {"daily": daily, "nodes": aggregate(daily), "method": "OLS" if all(float(x) == 1.0 for x in variances) else "WLS"}


def variance_weights(calibration_errors, floor=1e-4):
    """Sample variance by node, with a positive relative and absolute floor."""
    if len(calibration_errors) < 2: raise ValueError("at least two calibration errors required")
    if any(len(e) != 35 for e in calibration_errors): raise ValueError("each calibration error vector must have 35 nodes")
    if not isfinite(float(floor)) or float(floor) <= 0 or any(not isfinite(float(v)) for row in calibration_errors for v in row):
        raise ValueError("calibration errors and positive variance floor must be finite")
    n = len(calibration_errors)
    variances = []
    for r in range(35):
        values = [float(e[r]) for e in calibration_errors]
        mean = sum(values) / n
        variances.append(sum((value - mean) ** 2 for value in values) / (n - 1))
    positives = [value for value in variances if value > 0]
    effective_floor = max(float(floor), median(positives) * 1e-3 if positives else 0.0)
    return [max(effective_floor, value) for value in variances]


def protection_scale(calibration_actual_daily, protection=14, floor=1.0):
    """Calibration-only nonzero scale for intermittent near-zero baseline bands."""
    if not calibration_actual_daily: return floor
    totals = [sum(max(0.0, float(x)) for x in path[:protection]) for path in calibration_actual_daily]
    positive = [x for x in totals if x > 0]
    return max(floor, median(positive) if positive else floor)


def _project(daily, lower, upper, protection):
    """Euclidean projection onto b>=0 and a bounded prefix sum.

    If clipping violates either prefix bound, project the *original* prefix
    onto the corresponding nonnegative simplex. Clipping before a lower-bound
    projection loses the ordering of negative coordinates and is not the
    Euclidean projection.
    """
    raw = [float(x) for x in daily]
    b = [max(0.0, x) for x in raw]
    current = sum(b[:protection])
    if current > upper or current < lower:
        target = upper if current > upper else lower
        if target <= 0:
            b[:protection] = [0.0] * protection
            return b
        # Find theta such that sum(max(raw_i-theta, 0)) == target.
        prefix = raw[:protection]
        ordered = sorted(prefix, reverse=True)
        running = 0.0
        theta = 0.0
        for index, value in enumerate(ordered, 1):
            running += value
            candidate = (running - target) / index
            following = ordered[index] if index < len(ordered) else None
            if following is None or candidate >= following:
                theta = candidate
                break
        b[:protection] = [max(0.0, value - theta) for value in prefix]
    return b


def weighted_objective(daily, y_hat, variances):
    """Unscaled diagonal-WLS reconciliation objective, for audit/validation."""
    nodes = aggregate(daily)
    return sum((nodes[i] - float(y_hat[i])) ** 2 / max(float(variances[i]), 1e-8) for i in range(35))


def ppc_wls(y_hat, variances, daily_baseline, delta=0.05, review_days=7, lead_days=7, calibration_scale=1.0, max_iter=4000, tolerance=1e-8):
    """Constrained WLS: b≥0 and PPC band over P=R+L; fallback is baseline."""
    if delta not in (0, 0.025, 0.05, 0.10): raise ValueError("delta must be one of 0, .025, .05, .10")
    p = review_days + lead_days
    if len(daily_baseline) != 28 or p < 1 or p > 28: raise ValueError("invalid baseline or protection period")
    if any(not isfinite(float(x)) for x in daily_baseline) or not isfinite(float(calibration_scale)):
        raise ValueError("baseline and calibration scale must be finite")
    base = sum(max(0.0, float(x)) for x in daily_baseline[:p])
    scale = max(float(calibration_scale), 1e-8)
    protected = base if base > 1e-8 else scale
    # With zero baseline the reference uses the calibration scale only for
    # the upper band; it does not force artificial positive demand.
    lower, upper = ((1 - delta) * base, (1 + delta) * base) if base > 1e-8 else (0.0, delta * scale)
    a, rhs = _normal(y_hat, variances)
    # Conservative Lipschitz bound for grad 2(A b-rhs): twice max row-sum.
    step = 1.0 / max(1e-8, 2 * max(sum(abs(v) for v in row) for row in a))
    try:
        start = reconcile(y_hat, variances)["daily"]
        b = _project(start, lower, upper, p)
        converged = False
        iterations = 0
        for iterations in range(1, max_iter + 1):
            grad = [2 * (sum(a[i][j] * b[j] for j in range(28)) - rhs[i]) for i in range(28)]
            nxt = _project([b[i] - step * grad[i] for i in range(28)], lower, upper, p)
            if max(abs(nxt[i] - b[i]) for i in range(28)) < tolerance:
                b = nxt; converged = True; break
            b = nxt
        if not converged:
            raise ValueError("PPC optimizer did not converge within the configured iteration limit")
        if min(b) < -1e-7 or not lower - 1e-6 <= sum(b[:p]) <= upper + 1e-6:
            raise ValueError("PPC optimizer infeasible")
        return {"daily": b, "nodes": aggregate(b), "method": "PPC-WLS", "fallback": False,
                "solver_status": "optimal_within_tolerance", "iterations": iterations,
                "objective": weighted_objective(b, y_hat, variances), "protection_period": p,
                "base_protection": base, "effective_protection": protected, "lower": lower,
                "upper": upper, "protection_sum": sum(b[:p])}
    except (ArithmeticError, ValueError):
        b = [max(0.0, float(x)) for x in daily_baseline]
        return {"daily": b, "nodes": aggregate(b), "method": "PPC-WLS", "fallback": True,
                "solver_status": "fallback_daily_baseline", "iterations": 0,
                "objective": weighted_objective(b, y_hat, variances), "protection_period": p,
                "base_protection": base, "effective_protection": protected, "lower": lower,
                "upper": upper, "protection_sum": sum(b[:p])}
