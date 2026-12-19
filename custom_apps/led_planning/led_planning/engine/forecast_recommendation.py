"""Versioned, advisory ranking of immutable operational evaluation evidence."""
from calendar import monthrange
from collections import defaultdict
from datetime import date
from decimal import Decimal, ROUND_HALF_EVEN, localcontext
from math import isclose
import re

from led_planning.engine.historical_dataset import days, digest
from led_planning.engine.operational_forecast import MAX_COVERAGE, METHODS, RECONCILED

POLICY = "forecast-recommendation-v1"
# v2 confirms invalid/fallback/non-converged projections cannot be retained as successes.
_SUPPORTED_ALGORITHM = "operational-forecast-v2"
_HASH = re.compile(r"[0-9a-f]{64}\Z")
_TIE_PRECISION = Decimal("0.00000001")


def _result(fingerprint, items):
    payload = {"policy": POLICY, "items": items}
    return {**payload, "digest": digest({**payload, "evaluation_fingerprint": fingerprint})}


def _empty_item(status, reason, periods=0, pairs=0, eligible=(), excluded=None, scores=None):
    return {"status": status, "reason": reason, "winner": None, "metric": None,
            "score": None, "rmse": None, "bias": None, "common_periods": periods,
            "pairs": pairs, "tie_break": None, "eligible_methods": sorted(eligible),
            "excluded_methods": dict(excluded or {}), "scores": dict(scores or {})}


def insufficient_recommendation(items, excluded_periods):
    """No eligible evaluator period and consequently no stored evaluation fingerprint."""
    excluded = _failed_methods(excluded_periods)
    return _result(None, {item: _empty_item("insufficient_evidence", "NO_VALID_PERIOD",
                                           excluded=excluded) for item in sorted(items)})


def _failed_methods(excluded_periods):
    failures = defaultdict(set)
    for period in excluded_periods:
        method = period.get("method")
        if method in METHODS:
            failures[method].add(period["reason"])
    return {method: sorted(reasons)[0] for method, reasons in sorted(failures.items())}


def _day(value):
    parsed = date.fromisoformat(value)
    if parsed.isoformat() != value:
        raise ValueError("Noncanonical date")
    return parsed


def _number(value):
    if type(value) not in (str, int, float):
        raise ValueError("Invalid historical quantity")
    parsed = Decimal(str(value))
    if not parsed.is_finite() or parsed < 0:
        raise ValueError("Invalid historical quantity")
    return parsed


def _period_matches_schedule(start, end, first, provenance):
    mode = provenance["period_mode"]
    if mode == "fixed":
        span = provenance["horizon"] - provenance["gap_days"]
        return span > 0 and (end - start).days + 1 == span and (start - first).days % span == 0
    if mode == "calendar":
        return (start == first or start.day == 1) and end == start.replace(
            day=monthrange(start.year, start.month)[1]
        )
    return False


def _cohort(summary, provenance, items):
    """Recover the exact daily keys for each retained period and validate its identity."""
    first, last = _day(provenance["start"]), _day(provenance["end"])
    observed = _day(provenance["observed_through"])
    periods = {}
    references, profiles = [], set()
    previous_end = None
    for period in summary["periods"]:
        start, end, origin = (_day(period[key]) for key in ("start", "end", "origin"))
        target_days = (end - start).days + 1
        first_lead = (start - origin).days
        if not (first <= start <= end <= min(last, observed) and 0 < first_lead
                and first_lead + target_days - 1 <= MAX_COVERAGE
                and first_lead == period["first_lead"] == provenance["gap_days"] + 1
                and target_days == period["target_days"]
                and _period_matches_schedule(start, end, first, provenance)
                and (previous_end is None or previous_end < start)
                and _HASH.fullmatch(period["input_hash"]) and _HASH.fullmatch(period["target_hash"])):
            raise ValueError("Inconsistent retained period")
        origin_key = period["origin"]
        periods[origin_key] = {(item, str(day)) for item in items for day in days(start, end)}
        references.append([origin_key, period["input_hash"], period["target_hash"],
                           period["start"], period["end"]])
        profiles.add((first_lead, target_days))
        previous_end = end
    if (not periods or summary["valid_period_count"] != len(periods)
            or provenance["periods"] != references
            or provenance["lead_profiles"] != [list(profile) for profile in sorted(profiles)]
            or provenance["horizon"] != max(lead + count - 1 for lead, count in profiles)):
        raise ValueError("Missing or inconsistent period provenance")
    return periods


def _observations(detail, periods, methods, summary):
    """Read comparable rows without narrowing the retained cohort for any candidate."""
    actual = defaultdict(dict)
    predictions = defaultdict(dict)
    invalid = defaultdict(set)
    for row in detail:
        origin, method = row["forecast_origin"], row["requested_method"]
        item, due = key = (row["item_code"], row["forecast_date"])
        if method not in methods or key not in periods.get(origin, ()):
            raise ValueError("Unexpected forecast observation")
        actual_value = row["actual"]
        _number(actual_value)
        if actual[origin].setdefault(key, actual_value) != actual_value:
            raise ValueError("Methods have different actual targets")
        candidate = predictions[origin, method]
        if key in candidate:
            raise ValueError("Duplicate forecast observation")
        expected_phase = "reconciled" if method in RECONCILED else "direct"
        if (row["method"] != method or row["phase"] != expected_phase
                or row.get("fallback_reason") or row.get("fallback")):
            invalid[method].add("METHOD_FAILED")
        try:
            candidate[key] = _number(row["forecast_qty"])
        except (ArithmeticError, ValueError):
            invalid[method].add("METHOD_FAILED")
            candidate[key] = None
    for period in summary["periods"]:
        origin = period["origin"]
        expected = periods[origin]
        if (actual[origin].keys() != expected or
                digest([[*key, value] for key, value in sorted(actual[origin].items())]) != period["target_hash"]
                or any(predictions[origin, method].keys() != expected for method in methods)):
            raise ValueError("Incomplete or incompatible retained cohort")
    return actual, predictions, invalid


def _metrics(errors, total_actual):
    count = len(errors)
    absolute = sum(map(abs, errors))
    return {"wape": 100 * absolute / total_actual if total_actual else None,
            "mae": absolute / count,
            "rmse": (sum(error * error for error in errors) / count).sqrt(),
            "bias": sum(errors) / count}


def _check_metrics(scores, stored, count):
    """Detect contradictory summaries while keeping rounding out of ranking."""
    if count != stored["count"]:
        raise ValueError("Retained metric count disagrees with daily evidence")
    for metric, score in scores.items():
        value = stored[metric]
        if score is None and value is None:
            continue
        if score is None or value is None or not isclose(float(score), float(value), rel_tol=1e-12, abs_tol=1e-12):
            raise ValueError("Retained metric disagrees with daily evidence")


def _quantized(value):
    # Extra digits allow quantization of valid large quantities without changing metric precision.
    with localcontext() as ctx:
        ctx.prec = max(ctx.prec, value.adjusted() + 10)
        return value.quantize(_TIE_PRECISION, rounding=ROUND_HALF_EVEN)


def _rank(scores, primary):
    keys = {method: (_quantized(values[primary]), _quantized(values["rmse"]),
                     _quantized(values["bias"].copy_abs()), method) for method, values in scores.items()}
    ordered = sorted(keys, key=keys.__getitem__)
    winner, runner_up = ordered[:2]
    winner_key, runner_key = keys[winner], keys[runner_up]
    tie_break = next((label for idx, label in enumerate((None, "rmse", "absolute_bias", "method_id"))
                      if winner_key[idx] != runner_key[idx]), None)
    return winner, tie_break


def _item(item, methods, excluded, periods, actual, predictions, summary):
    actuals = {(origin, key): _number(actual[origin][key]) for origin, keys in periods.items()
               for key in sorted(keys) if key[0] == item}
    eligible = set(methods) - excluded.keys()
    total_actual = sum(actuals.values())
    count = len(actuals)
    scores = {}
    for method in sorted(eligible):
        values = _metrics([predictions[origin, method][key] - value
                           for (origin, key), value in actuals.items()], total_actual)
        _check_metrics(values, summary["item_metrics"][method][item], count)
        scores[method] = values
    serialized = {method: {key: str(value) if value is not None else None
                           for key, value in values.items()} for method, values in scores.items()}
    if len(periods) < 2 or len(eligible) < 2:
        reason = "INSUFFICIENT_COMMON_PERIODS" if len(periods) < 2 else "INSUFFICIENT_ELIGIBLE_METHODS"
        return _empty_item("insufficient_evidence", reason, len(periods), count, eligible, excluded, serialized)
    primary = "wape" if total_actual else "mae"
    winner, tie_break = _rank(scores, primary)
    status = _empty_item("recommended", "LOWEST_COMPARABLE_ERROR", len(periods), count,
                         eligible, excluded, serialized)
    return {**status, "winner": winner, "metric": primary, "score": serialized[winner][primary],
            "rmse": serialized[winner]["rmse"], "bias": serialized[winner]["bias"], "tie_break": tie_break}


def derive_recommendation(record, fingerprint):
    """Rank complete common retained pairs, or report that the evidence is unavailable.

    Callers own current document permission checks. This function is pure and never
    alters the evaluation, its fingerprint or the cohort used by the evaluator.
    """
    items = []
    try:
        summary = record["summary"]
        provenance = summary["provenance"]
        candidate_items = provenance["items"]
        if (not isinstance(candidate_items, list) or not 1 <= len(candidate_items) <= 3
                or not all(isinstance(item, str) and item for item in candidate_items)
                or len(set(candidate_items)) != len(candidate_items)):
            raise ValueError("Invalid evaluation item scope")
        items = sorted(candidate_items)
        methods = provenance["methods"]
        if (not isinstance(methods, list) or not methods or len(methods) != len(set(methods))
                or not set(methods) <= METHODS or provenance["algorithm"] != _SUPPORTED_ALGORITHM
                or provenance["schema"] != 1 or fingerprint != digest(provenance)):
            raise ValueError("Unsupported or inconsistent evidence provenance")
        retained = _cohort(summary, provenance, items)
        excluded = _failed_methods(summary["excluded_periods"])
        actual, predictions, invalid = _observations(record["detail"], retained, methods, summary)
        for method, reasons in invalid.items():
            excluded.setdefault(method, sorted(reasons)[0])
        with localcontext() as ctx:
            ctx.prec = 50
            ctx.rounding = ROUND_HALF_EVEN
            results = {item: _item(item, methods, excluded, retained, actual, predictions, summary)
                       for item in items}
    except (ArithmeticError, AttributeError, KeyError, TypeError, ValueError):
        results = {item: _empty_item("unavailable", "EVIDENCE_UNAVAILABLE") for item in items}
    return _result(fingerprint, results)
