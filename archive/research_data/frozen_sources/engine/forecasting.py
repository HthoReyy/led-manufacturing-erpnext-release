"""Leakage-safe baseline daily forecasting and forecast-to-MRP conversion.

This is intentionally not PPC-WLS or a reproduction of an unavailable paper.
"""
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
from math import sqrt
from led_planning.engine.reconciliation import aggregate
from led_planning.engine.explosion import PlanningError, number


def _d(v): return Decimal(str(v or 0))


def validate_daily(rows):
    grouped = defaultdict(dict)
    for r in rows:
        item, day = r["item_code"], date.fromisoformat(r["demand_date"])
        if day in grouped[item]: raise ValueError(f"duplicate daily observation: {item} {day}")
        grouped[item][day] = _d(r["quantity"])
    for item, series in grouped.items():
        days = sorted(series)
        if not days or len(days) != (days[-1] - days[0]).days + 1: raise ValueError(f"missing daily observation: {item}")
    return grouped


def seasonal_naive(history, origin, horizon=28):
    if len(history) < 7: raise ValueError("seasonal naive requires at least 7 observations")
    last_week = [origin - timedelta(days=6 - i) for i in range(7)]
    if any(day not in history for day in last_week):
        raise ValueError("seasonal naive requires the seven most recent calendar days")
    return [(origin + timedelta(days=h), history[last_week[(h - 1) % 7]]) for h in range(1, horizon + 1)]


def weekday_mean(history, origin, horizon=28, window_days=56):
    if len(history) < 7: raise ValueError("weekday mean requires at least 7 observations")
    values = defaultdict(list); start = origin - timedelta(days=window_days - 1)
    for d, q in history.items():
        if start <= d <= origin: values[d.weekday()].append(q)
    return [(origin + timedelta(days=h), sum(values[(origin + timedelta(days=h)).weekday()], Decimal(0)) / len(values[(origin + timedelta(days=h)).weekday()])) for h in range(1, horizon + 1)]


def forecast(rows, origin, horizon=28, method="weekday_mean"):
    origin_date = date.fromisoformat(origin) if isinstance(origin, str) else origin
    series = validate_daily(rows); model = weekday_mean if method == "weekday_mean" else seasonal_naive if method == "seasonal_naive" else None
    if not model: raise ValueError("supported methods: seasonal_naive, weekday_mean")
    output = []
    for item, values in sorted(series.items()):
        history = {d: q for d, q in values.items() if d <= origin_date}
        for due, qty in model(history, origin_date, horizon):
            output.append({"item_code": item, "forecast_origin": origin_date.isoformat(), "forecast_date": due.isoformat(), "forecast_qty": str(qty), "method": method, "horizon": horizon})
    return output


def _independent_block_forecast(history, origin, block_size, count, window_blocks=8):
    """Native-block mean, independently trained from the daily path model."""
    blocks = []
    for k in range(window_blocks):
        end = origin - timedelta(days=k * block_size)
        start = end - timedelta(days=block_size - 1)
        vals = [history.get(start + timedelta(days=i), Decimal(0)) for i in range(block_size)]
        if all((start + timedelta(days=i)) in history for i in range(block_size)): blocks.append(sum(vals, Decimal(0)))
    if not blocks: raise ValueError("insufficient native-block history")
    # Coarse models predict their native targets directly, rather than summing
    # the daily forecast, deliberately creating a reconciliation problem.
    value = sum(blocks, Decimal(0)) / len(blocks)
    return [value for _ in range(count)]


def multi_resolution_forecast(rows, origin, daily_method="weekday_mean"):
    """Independent 1+2+4+28=35 node forecasts for each item/origin."""
    origin_date = date.fromisoformat(origin) if isinstance(origin, str) else origin
    series = validate_daily(rows); daily_rows = forecast(rows, origin_date, 28, daily_method)
    result = {}
    for item, values in sorted(series.items()):
        history = {d: q for d, q in values.items() if d <= origin_date}
        daily = [float(_d(r["forecast_qty"])) for r in daily_rows if r["item_code"] == item]
        weekly = _independent_block_forecast(history, origin_date, 7, 4)
        biweekly = _independent_block_forecast(history, origin_date, 14, 2)
        total = _independent_block_forecast(history, origin_date, 28, 1)
        result[item] = {"daily_baseline": daily, "y_hat": [float(total[0])] + [float(x) for x in biweekly] + [float(x) for x in weekly] + daily,
                        "dates": [r["forecast_date"] for r in daily_rows if r["item_code"] == item]}
    return result


def calibration_error_vectors(rows, origins, daily_method="weekday_mean"):
    """Node forecast errors by item using calibration origins with known future."""
    series = validate_daily(rows); errors = defaultdict(list)
    for origin in origins:
        origin_date = date.fromisoformat(origin) if isinstance(origin, str) else origin
        for item, payload in multi_resolution_forecast(rows, origin_date, daily_method).items():
            actual = [float(series[item].get(origin_date + timedelta(days=h), 0)) for h in range(1, 29)]
            errors[item].append([payload["y_hat"][i] - aggregate(actual)[i] for i in range(35)])
    return errors


def reconciled_forecast(rows, origin, method="wls", delta=0.05):
    """OLS/WLS/PPC-WLS forecast using only calibration origins before origin."""
    from led_planning.engine.reconciliation import variance_weights, reconcile, ppc_wls, protection_scale
    origin_date = date.fromisoformat(origin) if isinstance(origin, str) else origin
    calibration = [origin_date - timedelta(days=d) for d in (84, 56, 28)]
    multi = multi_resolution_forecast(rows, origin_date); errors = calibration_error_vectors(rows, calibration)
    series = validate_daily(rows); result = []
    for item, payload in multi.items():
        weights = variance_weights(errors[item])
        if method == "ols": path = reconcile(payload["y_hat"])["daily"]
        elif method == "wls": path = reconcile(payload["y_hat"], weights)["daily"]
        elif method == "ppc_wls":
            actual_paths = [[float(series[item].get(c + timedelta(days=h), 0)) for h in range(1, 29)] for c in calibration]
            path = ppc_wls(payload["y_hat"], weights, payload["daily_baseline"], delta=delta, calibration_scale=protection_scale(actual_paths))["daily"]
        else: raise ValueError("supported reconciled methods: ols, wls, ppc_wls")
        for due, qty in zip(payload["dates"], path): result.append({"item_code": item, "forecast_origin": origin_date.isoformat(), "forecast_date": due, "forecast_qty": str(qty), "method": method, "horizon": 28})
    return result


def reconcile_temporal(rows):
    """Coherent weekly/14-day/28-day sums of immutable daily baseline."""
    output = {"daily": rows, "weekly": [], "days_14": [], "days_28": []}; grouped = defaultdict(list)
    for r in rows: grouped[(r["item_code"], r["forecast_origin"])].append(r)
    for (item, origin), values in grouped.items():
        values.sort(key=lambda x: x["forecast_date"])
        for size, name in ((7, "weekly"), (14, "days_14"), (28, "days_28")):
            for idx in range(0, len(values), size):
                part = values[idx:idx + size]
                if len(part) == size: output[name].append({"item_code": item, "forecast_origin": origin, "period_start": part[0]["forecast_date"], "period_end": part[-1]["forecast_date"], "forecast_qty": str(sum((_d(x["forecast_qty"]) for x in part), Decimal(0)))})
    return output


def evaluate(rows, origins, horizon=28, method="seasonal_naive"):
    series = validate_daily(rows); errors = []
    for origin in origins:
        origin = date.fromisoformat(origin) if isinstance(origin, str) else origin
        for p in forecast(rows, origin, horizon, method):
            actual = series[p["item_code"]].get(date.fromisoformat(p["forecast_date"]))
            if actual is not None: errors.append((_d(p["forecast_qty"]), actual))
    absolute = sum((abs(p-a) for p,a in errors), Decimal(0)); actual_total = sum((a for p,a in errors), Decimal(0))
    return {"method": method, "observations": len(errors), "mae": str(absolute / len(errors)) if errors else None, "rmse": str(sqrt(float(sum(((p-a)*(p-a) for p,a in errors), Decimal(0)) / len(errors)))) if errors else None, "wape": str(absolute / actual_total) if actual_total else None}


def to_mrp_demands(daily_rows, version, confirmed=None, rounding="ceil"):
    """Daily forecast residuals as dated explicit MRP demand, never posting data."""
    if rounding != "ceil":
        raise PlanningError("Only ceil forecast rounding is supported")
    if not isinstance(daily_rows, list) or (confirmed is not None and not isinstance(confirmed, list)):
        raise PlanningError("Forecast and confirmed demands must be arrays")
    confirmed_by = defaultdict(Decimal)
    confirmed_ids = set()
    for row in confirmed or []:
        if not isinstance(row, dict) or not isinstance(row.get("item"), str) or not row.get("item") or not row.get("date") or "qty" not in row:
            raise PlanningError("Confirmed demand needs item, date and quantity")
        try:
            if date.fromisoformat(str(row["date"])).isoformat() != str(row["date"]): raise ValueError()
        except ValueError:
            raise PlanningError("Confirmed demand date must be ISO YYYY-MM-DD") from None
        if row.get("id"):
            if not isinstance(row["id"], str): raise PlanningError("Confirmed demand ID must be text")
            if row["id"] in confirmed_ids: raise PlanningError("Confirmed demand IDs must be unique")
            confirmed_ids.add(row["id"])
        confirmed_by[(row["item"], str(row["date"]))] += number(row["qty"], "confirmed quantity")
    demands, seen = [], set()
    for r in daily_rows:
        if not isinstance(r, dict) or not isinstance(r.get("item_code"), str) or not r.get("item_code") or not r.get("forecast_date") or "forecast_qty" not in r:
            raise PlanningError("Forecast row needs item, date and quantity")
        try:
            if date.fromisoformat(str(r["forecast_date"])).isoformat() != str(r["forecast_date"]): raise ValueError()
        except ValueError:
            raise PlanningError("Forecast date must be ISO YYYY-MM-DD") from None
        key = (r["item_code"], str(r["forecast_date"]))
        if key in seen: raise PlanningError("Duplicate forecast item/date")
        seen.add(key)
        quantity = max(Decimal(0), number(r["forecast_qty"], "forecast quantity") - confirmed_by[key])
        if rounding == "ceil": quantity = quantity.to_integral_value(rounding="ROUND_CEILING")
        if quantity: demands.append({"id": f"Forecast:{version}:{r['item_code']}:{r['forecast_date']}", "item": r["item_code"], "qty": str(quantity), "date": r["forecast_date"], "priority": 0, "forecast_version": version, "unrounded_forecast_qty": r["forecast_qty"]})
    return demands
