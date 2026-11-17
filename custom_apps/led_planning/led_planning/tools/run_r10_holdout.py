"""Frozen LED model: disjoint fit/calibration and untouched synthetic holdout."""
import argparse
import csv
import gzip
import hashlib
import json
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from led_planning.engine.synthetic_demand import generate
from led_planning.engine.forecasting import validate_daily, weekday_mean, seasonal_naive, _independent_block_forecast
from led_planning.engine.reconciliation import aggregate, variance_weights, protection_scale, reconcile, ppc_wls
from led_planning.engine.manufacturing_simulator import ManufacturingSimulator, scenario_definitions

ROOT = Path(__file__).resolve().parents[1] / "research_data"
TRAIN_END = date(2026, 6, 13)
CAL_ORIGINS = [date(2026, 6, 13), date(2026, 7, 11), date(2026, 8, 8)]
TEST_ORIGINS = [date(2026, 9, 5) + timedelta(days=7 * i) for i in range(5)]
TEST_END = date(2026, 10, 31)
METHODS = ("oracle", "seasonal_naive", "weekday_mean", "independent_daily", "ols", "wls", "ppc_wls")


def _frozen_models(series):
    models = {}
    for item, values in sorted(series.items()):
        history = {d: q for d, q in values.items() if d <= TRAIN_END}
        daily = {d.weekday(): float(q) for d, q in weekday_mean(history, TRAIN_END, 7)}
        seasonal = {d.weekday(): float(q) for d, q in seasonal_naive(history, TRAIN_END, 7)}
        native = [float(_independent_block_forecast(history, TRAIN_END, 28, 1)[0])]
        native += [float(v) for v in _independent_block_forecast(history, TRAIN_END, 14, 2)]
        native += [float(v) for v in _independent_block_forecast(history, TRAIN_END, 7, 4)]
        recent = sum(float(history[TRAIN_END - timedelta(days=i)]) for i in range(28)) / 28
        models[item] = {"weekday": daily, "seasonal": seasonal, "native_nodes": native, "independent_daily": recent}
    return models


def _base(model, origin):
    days = [origin + timedelta(days=i) for i in range(1, 29)]
    daily = [model["weekday"][day.weekday()] for day in days]
    return days, daily, model["native_nodes"] + daily


def _calibrate(series, models):
    output = {}
    for item, model in models.items():
        errors, actual_paths = [], []
        for origin in CAL_ORIGINS:
            days, _, nodes = _base(model, origin)
            actual = [float(series[item][day]) for day in days]
            errors.append([nodes[i] - y for i, y in enumerate(aggregate(actual))])
            actual_paths.append(actual)
        output[item] = {"variances": variance_weights(errors), "protection_scale": protection_scale(actual_paths)}
    return output


def _predictions(series, models, calibration, origin, method):
    result = []
    for item, model in models.items():
        days, daily, nodes = _base(model, origin)
        if method == "oracle": path = [float(series[item][day]) for day in days]
        elif method == "seasonal_naive": path = [model["seasonal"][day.weekday()] for day in days]
        elif method == "weekday_mean": path = daily
        elif method == "independent_daily": path = [model["independent_daily"]] * 28
        elif method == "ols": path = reconcile(nodes)["daily"]
        elif method == "wls": path = reconcile(nodes, calibration[item]["variances"])["daily"]
        elif method == "ppc_wls": path = ppc_wls(nodes, calibration[item]["variances"], daily, delta=.05, calibration_scale=calibration[item]["protection_scale"])["daily"]
        else: raise ValueError(method)
        result.extend({"item_code": item, "forecast_date": d.isoformat(), "forecast_qty": str(q)} for d, q in zip(days, path))
    return result


def _simulate(master, scenario, scenario_name, series, forecasts, method):
    sim = ManufacturingSimulator(master, scenario, TEST_ORIGINS[0])
    day = TEST_ORIGINS[0]
    while day < TEST_END:
        if day in TEST_ORIGINS:
            rows = forecasts[day.isoformat()]
            sim.plan(day, rows)
            protection = defaultdict(lambda: [Decimal(0), Decimal(0)])
            for row in rows:
                target = date.fromisoformat(row["forecast_date"])
                item, predicted = row["item_code"], Decimal(row["forecast_qty"])
                actual = series[item][target]
                sim.forecast_errors.append((predicted, actual))
                sim.forecast_errors_by_item[item].append((predicted, actual))
                if (target - day).days <= 14:
                    protection[item][0] += predicted
                    protection[item][1] += actual
            for item, (predicted, actual) in protection.items():
                error = abs(predicted - actual)
                sim.protection_errors.append(error)
                sim.protection_errors_by_item[item].append(error)
        day += timedelta(days=1)
        sim.advance(day, {item: values[day] for item, values in series.items()})
    result = sim.result(method, scenario_name, TEST_ORIGINS)
    result["invariants"]["future_demand_not_used_for_forecast"] = method != "oracle"
    return result


def main(output):
    output.mkdir(parents=True, exist_ok=True)
    dataset = generate(seed=20261110)
    series = validate_daily(dataset["rows"])
    master_path = ROOT / "P08-RESUME-08/master_snapshot.json"
    master = json.loads(master_path.read_text())
    assert CAL_ORIGINS[-1] + timedelta(days=28) == TEST_ORIGINS[0]
    assert TEST_ORIGINS[-1] + timedelta(days=28) == TEST_END
    models, calibration = _frozen_models(series), _calibrate(series, _frozen_models(series))
    forecasts = {m: {str(o): _predictions(series, models, calibration, o, m) for o in TEST_ORIGINS} for m in METHODS}
    # Metamorphic leakage check: alter every held-out actual without refitting.
    mutated = {item: {d: (q + Decimal(1000) if d > TEST_ORIGINS[0] else q) for d, q in values.items()} for item, values in series.items()}
    models2, cal2 = _frozen_models(mutated), _calibrate(mutated, _frozen_models(mutated))
    assert models == models2 and calibration == cal2
    for method in METHODS[1:]:
        assert forecasts[method] == {str(o): _predictions(mutated, models2, cal2, o, method) for o in TEST_ORIGINS}
    scenarios = scenario_definitions(master)
    config = {"seed": 20261110, "dataset": dataset["configuration"], "fit_end": str(TRAIN_END), "calibration_origins": [str(d) for d in CAL_ORIGINS], "calibration_end": str(TEST_ORIGINS[0]), "test_start": str(TEST_ORIGINS[0] + timedelta(days=1)), "test_end": str(TEST_END), "test_origins": [str(d) for d in TEST_ORIGINS], "horizon_days": 28, "delta": .05, "methods": METHODS, "scenarios": scenarios, "selection": "none; settings frozen before scoring", "forecast_model": "weekday/native-block parameters fitted only through fit_end; no refit during calibration or test", "note": "Oracle uses future test values solely as a non-deployable reference; overlapping horizons are not independent samples."}
    (output / "config.json").write_text(json.dumps(config, indent=2) + "\n")
    with (output / "synthetic_led_daily.csv").open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(dataset["rows"][0])); writer.writeheader(); writer.writerows(dataset["rows"])
    (output / "forecast_paths.json").write_text(json.dumps(forecasts, indent=2) + "\n")
    result = [_simulate(master, case, name, series, forecasts[method], method) for name, case in scenarios.items() for method in METHODS]
    raw = json.dumps(result, sort_keys=True, separators=(",", ":")).encode()
    with (output / "raw_results.json.gz").open("wb") as file:
        with gzip.GzipFile(filename="", mode="wb", fileobj=file, mtime=0) as stream: stream.write(raw)
    metrics = []
    for row in result:
        f, m = row["forecast_metrics"], row["manufacturing_metrics"]
        metrics.append({"scenario": row["scenario"], "method": row["method"], "mae": f["mae"], "wape": f["wape"], "protection_period_mae": f["protection_period_mae"], "ending_backlog": str(sum(Decimal(x) for x in m["finished_goods_unmet_by_item"].values())), "backlog_unit_days": m["backlog_unit_days"], "on_time_rate": m["on_time_finished_goods_completion_rate"], "urgent": m["urgent_replenishment_count"], "purchases": len(row["purchases"]), "jobs": len(row["jobs"])})
    with (output / "metrics.csv").open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(metrics[0])); writer.writeheader(); writer.writerows(metrics)
    manifest = {"raw_sha256": hashlib.sha256(raw).hexdigest(), "dataset_sha256": hashlib.sha256((output / "synthetic_led_daily.csv").read_bytes()).hexdigest(), "forecast_sha256": hashlib.sha256((output / "forecast_paths.json").read_bytes()).hexdigest(), "metamorphic_no_test_leakage": True, "trajectory_count": len(result), "status": "PASS for deterministic frozen synthetic holdout"}
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    main(parser.parse_args().output)
