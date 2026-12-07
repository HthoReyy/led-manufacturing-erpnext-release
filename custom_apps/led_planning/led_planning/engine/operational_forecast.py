"""Daily operational forecasts with actual-only calibration at the original origin."""
from calendar import monthrange
from datetime import date, timedelta
import hashlib
import json
import math

from led_planning.engine.forecasting import (
    calibration_error_vectors, forecast, multi_resolution_forecast, validate_daily,
)
from led_planning.engine.reconciliation import (
    HORIZON, aggregate, ppc_wls, protection_scale, reconcile, variance_weights,
)

ALGORITHM = "operational-forecast-v2"
MAX_COVERAGE = 366
MIN_HISTORY = 7
MIN_RECONCILED_HISTORY = 308
RECONCILED = frozenset(("ols", "wls", "ppc_wls"))
METHODS = RECONCILED | {"seasonal_naive", "weekday_mean"}


class ForecastFailure(ValueError):
    def __init__(self, reason, item=None, block_origin=None):
        super().__init__(reason)
        self.reason = reason
        self.item = item
        self.block_origin = block_origin


def month_bounds(value):
    """Return the first and last dates for a canonical YYYY-MM month."""
    if not isinstance(value, str) or len(value) != 7:
        raise ValueError("Select a year and month")
    first = date.fromisoformat(value + "-01")
    if str(first)[:7] != value:
        raise ValueError("Select a year and month")
    return first, first.replace(day=monthrange(first.year, first.month)[1])


def _calibrate(past, series, origin, method, protection):
    if method == "ols":
        return {}
    anchors = [origin - timedelta(days=n) for n in (84, 56, 28)]
    errors = calibration_error_vectors(past, anchors)
    calibration = {}
    for item, actuals in series.items():
        entry = {"origins": list(map(str, anchors)), "variances": variance_weights(errors[item])}
        if method == "ppc_wls":
            protection_actuals = [
                [float(actuals[anchor + timedelta(days=step)]) for step in range(1, HORIZON + 1)]
                for anchor in anchors
            ]
            entry["protection_scale"] = protection_scale(protection_actuals, protection)
        calibration[item] = entry
    return calibration


def _valid_result(result):
    daily = result["daily"]
    if result.get("fallback") or len(daily) != HORIZON or any(
        not math.isfinite(qty) or qty < 0 for qty in daily
    ):
        return False
    nodes = result["nodes"]
    return len(nodes) == 35 and all(
        math.isclose(node, total, rel_tol=1e-12, abs_tol=1e-9)
        for node, total in zip(nodes, aggregate(daily))
    )


def generate_projection(history, origin, coverage_end, method="weekday_mean",
                        delta=0.05, review_days=7, lead_days=7):
    origin = date.fromisoformat(str(origin))
    end = date.fromisoformat(str(coverage_end))
    horizon = (end - origin).days
    if not 1 <= horizon <= MAX_COVERAGE:
        raise ValueError(f"Coverage must be 1–{MAX_COVERAGE} future days")
    if method not in METHODS:
        raise ValueError("Unsupported forecast method")
    if (delta not in (0, .025, .05, .10) or type(review_days) is not int
            or type(lead_days) is not int or min(review_days, lead_days) < 0
            or not 1 <= review_days + lead_days <= HORIZON):
        raise ValueError("Invalid PPC width or protection period (1–28 days)")

    past = [dict(row) for row in history if date.fromisoformat(row["demand_date"]) <= origin]
    try:
        series = validate_daily(past)
        if any(not qty.is_finite() or qty < 0 for days in series.values() for qty in days.values()):
            raise ValueError("Invalid quantity")
    except (ArithmeticError, ValueError) as exc:
        raise ForecastFailure("INVALID_HISTORY") from exc
    minimum = MIN_RECONCILED_HISTORY if method in RECONCILED else MIN_HISTORY
    if not series or any(max(days) != origin or len(days) < minimum for days in series.values()):
        raise ForecastFailure("INSUFFICIENT_HISTORY")

    metadata = {
        "algorithm": ALGORITHM, "input_hash": hashlib.sha256(json.dumps(past, sort_keys=True).encode()).hexdigest(),
        "cutoff": str(origin), "coverage_end": str(end), "requested_method": method,
        "native_horizon": HORIZON, "delta": delta, "review_days": review_days, "lead_days": lead_days,
        "diagnostics": [], "calibration": {},
    }
    if method not in RECONCILED:
        try:
            rows = forecast(past, origin, horizon, method)
            for row in rows:
                quantity = float(row["forecast_qty"])
                if not math.isfinite(quantity) or quantity < 0:
                    raise ValueError("Invalid direct forecast quantity")
                row["projection_kind"] = "direct"
        except (ArithmeticError, ValueError, KeyError) as exc:
            raise ForecastFailure("METHOD_FAILED", block_origin=str(origin)) from exc
        return {"rows": rows, "metadata": metadata}

    try:
        calibration = _calibrate(past, series, origin, method, review_days + lead_days)
    except (ArithmeticError, ValueError, KeyError) as exc:
        raise ForecastFailure("METHOD_FAILED", block_origin=str(origin)) from exc
    metadata["calibration"] = calibration
    working_history = list(past)
    rows = []
    block_origin = origin
    while block_origin < end:
        try:
            forecasts = multi_resolution_forecast(working_history, block_origin)
        except (ArithmeticError, ValueError, KeyError) as exc:
            raise ForecastFailure("METHOD_FAILED", block_origin=str(block_origin)) from exc
        for item, base in forecasts.items():
            options = calibration.get(item, {})
            try:
                if method == "ppc_wls":
                    if block_origin == origin:
                        options["protection_baseline"] = base["daily_baseline"]
                    result = ppc_wls(base["y_hat"], options["variances"], options["protection_baseline"],
                                     delta, review_days, lead_days, options["protection_scale"])
                    if (result.get("fallback") or result.get("solver_status") != "optimal_within_tolerance"
                            or not result["lower"] - 1e-6 <= result["protection_sum"] <= result["upper"] + 1e-6):
                        raise ValueError("PPC solver failed")
                else:
                    result = reconcile(base["y_hat"], options.get("variances"))
                if not _valid_result(result):
                    raise ValueError("Invalid reconciled quantities")
            except (ArithmeticError, ValueError, KeyError) as exc:
                raise ForecastFailure("METHOD_FAILED", item, str(block_origin)) from exc
            metadata["diagnostics"].append({
                **result, "item_code": item, "block_origin": str(block_origin), "method": method,
            })
            for target, quantity in zip(base["dates"], result["daily"]):
                if target > str(end):
                    break
                rows.append({
                    "item_code": item, "forecast_origin": str(origin), "forecast_date": target,
                    "forecast_qty": str(quantity), "method": method, "horizon": horizon,
                    "projection_kind": "reconciled", "block_origin": str(block_origin),
                })
                working_history.append({"item_code": item, "demand_date": target, "quantity": str(quantity)})
        block_origin += timedelta(days=HORIZON)
    return {"rows": rows, "metadata": metadata}
