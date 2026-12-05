"""Evaluate the existing projection on complete common historical targets."""
from collections import defaultdict
from datetime import timedelta
from decimal import Decimal

from led_planning.engine.historical_dataset import days, digest
from led_planning.engine.operational_forecast import generate_projection

METHODS = frozenset(("seasonal_naive", "weekday_mean", "ols", "wls", "ppc_wls"))
RECONCILED = frozenset(("ols", "wls", "ppc_wls"))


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
    diagnostic = metadata["diagnostics"]
    if row["projection_kind"] == "recursive_weekday_mean":
        return "recursive_extension", None
    if method in RECONCILED:
        if row["method"] != method:
            return "fallback", diagnostic.get("reason", "Item fallback")
        return "native_reconciliation", None
    return "direct", None


def evaluate(rows, items, start, end, horizon, methods, settings):
    actual = {(row["item_code"], row["demand_date"]): row["quantity"] for row in rows}
    combined = defaultdict(list)
    periods, excluded, detail = [], [], []
    for offset in range(0, (end - start).days + 1, horizon):
        first = start + timedelta(days=offset)
        last = first + timedelta(days=horizon - 1)
        origin = first - timedelta(days=1)
        period = {"start": str(first), "end": str(min(last, end)), "origin": str(origin)}
        past = [r for r in rows if r["demand_date"] <= str(origin)]
        targets = [(item, str(day)) for item in items for day in days(first, last)]
        minimum = 308 if RECONCILED.intersection(methods) else 7
        counts = {item: 0 for item in items}
        for row in past:
            counts[row["item_code"]] += 1
        reason = None
        if last > end:
            reason = "PARTIAL_TARGET"
        elif any(key not in actual for key in targets):
            reason = "UNVERIFIED_TARGET"
        elif min(counts.values()) < minimum:
            reason = "INSUFFICIENT_HISTORY"
        if reason:
            excluded.append({**period, "reason": reason})
            continue
        period["input_hash"] = digest(past)
        period["target_hash"] = digest([[*key, actual[key]] for key in targets])
        period["metrics"] = {}
        for method in methods:
            projection = generate_projection(past, origin, last, method, **settings)
            pairs = defaultdict(list)
            for row in projection["rows"]:
                key = row["item_code"], row["forecast_date"]
                phase, fallback_reason = behavior(row, method, projection["metadata"])
                pair = Decimal(row["forecast_qty"]), Decimal(actual[key])
                pairs[key[0]].append(pair)
                combined[method, key[0]].append(pair)
                detail.append({**row, "requested_method": method, "actual": actual[key],
                               "phase": phase, "fallback_reason": fallback_reason})
            period["metrics"][method] = {item: metrics(values) for item, values in pairs.items()}
        periods.append(period)
    return periods, excluded, detail, combined
