"""Compare operational forecasts on complete, common historical targets."""
from calendar import monthrange
from collections import defaultdict
from datetime import timedelta
from decimal import Decimal

from led_planning.engine.historical_dataset import days, digest
from led_planning.engine.operational_forecast import (
    MAX_COVERAGE, METHODS, MIN_HISTORY, MIN_RECONCILED_HISTORY, RECONCILED,
    ForecastFailure, generate_projection,
)


def metrics(pairs):
    errors = [forecast - actual for forecast, actual in pairs]
    count = len(errors)
    total = sum(actual for _, actual in pairs)
    absolute = sum(map(abs, errors))
    return dict(count=count, mae=float(absolute / count),
                rmse=float((sum(x*x for x in errors) / count).sqrt()),
                wape=float(100 * absolute / total) if total else None,
                bias=float(sum(errors) / count))


def compatible_uom_metrics(pairs_by_item, stock_uom):
    groups = defaultdict(list)
    for item, pairs in pairs_by_item.items():
        groups[stock_uom[item]].append(pairs)
    return {uom: metrics([pair for item_pairs in members for pair in item_pairs])
            for uom, members in groups.items() if len(members) > 1}


def behavior(row, method, metadata):
    kind = row["projection_kind"]
    if kind == "reconciled":
        return "reconciled", None
    if kind == "recursive_weekday_mean":
        return "recursive_extension", None
    if kind == "native_28_day" and method in RECONCILED:
        if row["method"] != method:
            return "fallback", metadata["diagnostics"].get("reason", "Item fallback")
        return "native_reconciliation", None
    return "direct", None


def _periods(start, end, horizon):
    first = start
    while first <= end:
        last = (first + timedelta(days=horizon - 1) if horizon else
                first.replace(day=monthrange(first.year, first.month)[1]))
        yield first, last
        first = last + timedelta(days=1)


def evaluate(rows, items, start, end, horizon, methods, settings, *, gap_days=0):
    actual = {(row["item_code"], row["demand_date"]): row["quantity"] for row in rows}
    combined = defaultdict(list)
    periods, excluded, detail = [], [], []
    minimum = MIN_RECONCILED_HISTORY if RECONCILED.intersection(methods) else MIN_HISTORY
    for first, last in _periods(start, end, horizon):
        origin = first - timedelta(days=gap_days + 1)
        period = {"start": str(first), "end": str(min(last, end)), "origin": str(origin),
                  "first_lead": (first - origin).days, "target_days": (last - first).days + 1}
        targets = {(item, str(day)) for item in items for day in days(first, last)}
        past = [r for r in rows if r["demand_date"] <= str(origin)]
        counts = defaultdict(int)
        for row in past:
            counts[row["item_code"]] += 1
        reason = None
        if last > end:
            reason = "PARTIAL_TARGET"
        elif (last - origin).days > MAX_COVERAGE:
            reason = "LEAD_OUTSIDE_COVERAGE"
        elif not targets.issubset(actual):
            reason = "UNVERIFIED_TARGET"
        elif any(counts[item] < minimum or (item, str(origin)) not in actual for item in items):
            reason = "INSUFFICIENT_HISTORY"
        if reason:
            excluded.append({**period, "reason": reason})
            continue

        staged = {}
        failure = None
        for method in methods:
            try:
                projection = generate_projection(past, origin, last, method, **settings)
            except ForecastFailure as exc:
                failure = {**period, "reason": exc.reason, "method": method}
                break
            relevant = [r for r in projection["rows"] if str(first) <= r["forecast_date"] <= str(last)]
            keys = {(r["item_code"], r["forecast_date"]) for r in relevant}
            if len(relevant) != len(targets) or keys != targets or any(r["method"] != method for r in relevant):
                failure = {**period, "reason": "METHOD_FAILED", "method": method}
                break
            staged[method] = relevant
        if failure:
            excluded.append(failure)
            continue

        period["input_hash"] = digest(past)
        period["target_hash"] = digest([[*key, actual[key]] for key in sorted(targets)])
        period["metrics"] = {}
        for method, relevant in staged.items():
            pairs = defaultdict(list)
            for row in relevant:
                key = row["item_code"], row["forecast_date"]
                phase, fallback_reason = behavior(row, method, {})
                pair = Decimal(row["forecast_qty"]), Decimal(actual[key])
                pairs[key[0]].append(pair)
                combined[method, key[0]].append(pair)
                detail.append({**row, "requested_method": method, "actual": actual[key],
                               "phase": phase, "fallback_reason": fallback_reason})
            period["metrics"][method] = {item: metrics(values) for item, values in pairs.items()}
        periods.append(period)
    return periods, excluded, detail, combined
