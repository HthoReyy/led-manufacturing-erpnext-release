"""Measure bounded Feature 004 computation with synthetic data and no site."""
import argparse
from collections import Counter
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import platform
from random import Random
from statistics import median
import subprocess
from time import perf_counter, process_time
import tracemalloc

from led_planning.engine import forecast_evaluation, forecast_recommendation, operational_forecast
from led_planning.engine.historical_dataset import days, digest

METHODS = ("seasonal_naive", "weekday_mean", "ols", "wls", "ppc_wls")
SETTINGS = {"delta": 0.05, "review_days": 7, "lead_days": 7}
START = date(2024, 1, 1)


def synthetic(items, count, seed):
    rng = Random(seed)
    return [{"item_code": item, "demand_date": str(START + timedelta(days=index)),
             "quantity": str(12 + 3 * offset + 2 * (index % 7) + rng.randrange(4))}
            for offset, item in enumerate(items) for index in range(count)]


def generation(rows, origin, horizon, method):
    last = origin + timedelta(days=horizon)
    # Up to 16 bridge days exercise the difference between the requested span and coverage.
    first = origin + timedelta(days=min(17, horizon))
    projection = operational_forecast.generate_projection(rows, origin, last, method, **SETTINGS)
    diagnostics = projection["metadata"]["diagnostics"]
    return {"rows": len(projection["rows"]), "requested_days": (last - first).days + 1,
            "coverage_days": horizon, "solver_status": dict(Counter(
                row.get("solver_status", "reconciled") for row in diagnostics))}


def evaluation(rows, items, first, length, gap, methods):
    last = first + timedelta(days=length * 2 - 1)
    periods, excluded, detail, combined = forecast_evaluation.evaluate(
        rows, items, first, last, length, methods, SETTINGS, gap_days=gap)
    provenance = {"start": str(first), "end": str(last), "observed_through": str(last),
                  "period_mode": "fixed", "gap_days": gap, "lead_profiles": [[gap + 1, length]], "horizon": gap + length,
                  "items": items, "methods": methods, "algorithm": operational_forecast.ALGORITHM, "schema": 1,
                  "periods": [[p["origin"], p["input_hash"], p["target_hash"], p["start"], p["end"]]
                              for p in periods]}
    if periods:
        summary = {"periods": periods, "excluded_periods": excluded, "valid_period_count": len(periods),
                   "provenance": provenance, "item_metrics": {
                       method: {item: forecast_evaluation.metrics(combined[method, item]) for item in items}
                       for method in methods}}
        result = forecast_recommendation.derive_recommendation({"summary": summary, "detail": detail},
                                                                digest(provenance))
    else:
        result = forecast_recommendation.insufficient_recommendation(items, excluded)
    return {"rows": len(detail), "valid_periods": len(periods), "excluded_periods": excluded,
            "target_days": length, "full_coverage_days": gap + length,
            "recommendation_states": {item: row["status"] for item, row in result["items"].items()}}


def measure(action):
    samples = []
    for _ in range(3):
        tracemalloc.start()
        wall, cpu = perf_counter(), process_time()
        try:
            outcome = {"result": action()}
        except operational_forecast.ForecastFailure as exc:
            outcome = {"failure": exc.reason, "item": exc.item, "block_origin": exc.block_origin}
        except (ArithmeticError, ValueError) as exc:
            outcome = {"error": type(exc).__name__, "message": str(exc)}
        finally:
            wall_elapsed, cpu_elapsed = perf_counter() - wall, process_time() - cpu
            peak = tracemalloc.get_traced_memory()[1]
            tracemalloc.stop()
        samples.append({"wall_seconds": wall_elapsed, "cpu_seconds": cpu_elapsed,
                        "peak_traced_bytes": peak, **outcome})
    aggregates = {key: {"median": median(sample[key] for sample in samples),
                        "max": max(sample[key] for sample in samples)}
                  for key in ("wall_seconds", "cpu_seconds", "peak_traced_bytes")}
    return {"samples": samples, "aggregates": aggregates}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=20270101)
    parser.add_argument("--items", default="1,3")
    parser.add_argument("--methods", default=",".join(METHODS))
    parser.add_argument("--horizons", default="1,28,90,366")
    parser.add_argument("--profile-cases", default="1:0,45:16,90:0,366:0")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    counts = sorted(set(map(int, args.items.split(","))))
    methods = sorted(set(args.methods.split(",")))
    horizons = sorted(set(map(int, args.horizons.split(","))))
    profiles = [tuple(map(int, case.split(":"))) for case in args.profile_cases.split(",")]
    if not (set(counts) <= {1, 2, 3} and set(methods) <= set(METHODS)
            and all(1 <= h <= 366 for h in horizons)
            and all(1 <= n <= 366 - g and g >= 0 for n, g in profiles)):
        parser.error("Matrix exceeds approved feature bounds")
    hashes = {Path(module.__file__).name: hashlib.sha256(Path(module.__file__).read_bytes()).hexdigest()
              for module in (forecast_evaluation, forecast_recommendation, operational_forecast)}
    report = {"started_utc": datetime.now(timezone.utc).isoformat(), "python": platform.python_version(), "platform": platform.platform(),
              "git_head": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
              "source_sha256": hashes, "seed": args.seed, "settings": SETTINGS,
              "algorithm": operational_forecast.ALGORITHM, "policy": forecast_recommendation.POLICY,
              "conditions": "Synthetic daily histories, traced Python allocations, three samples per case, site-free.",
              "generation": [], "evaluation": []}
    origin = START + timedelta(days=399)
    for count in counts:
        items = [f"ITEM-{i}" for i in range(count)]
        rows = synthetic(items, 400, args.seed)
        for method in methods:
            for horizon in horizons:
                result = measure(lambda: generation(rows, origin, horizon, method))
                report["generation"].append({"items": count, "method": method, "horizon": horizon, **result})
                print(f"generation {count} {method} {horizon}", flush=True)
        for length, gap in profiles:
            first = origin + timedelta(days=gap + 1)
            rows = synthetic(items, 400 + gap + 2 * length, args.seed)
            for selected in (["seasonal_naive"], methods):
                result = measure(lambda: evaluation(rows, items, first, length, gap, selected))
                report["evaluation"].append({"items": count, "methods": selected, "target_days": length,
                                             "gap_days": gap, **result})
                print(f"evaluation {count} {len(selected)} {length}:{gap}", flush=True)
    report["finished_utc"] = datetime.now(timezone.utc).isoformat()
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    return int(any("error" in sample or "failure" in sample for case in report["generation"]
                   for sample in case["samples"]))


if __name__ == "__main__":
    raise SystemExit(main())
