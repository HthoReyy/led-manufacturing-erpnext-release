"""Reproduce RESUME-09 from saved synthetic data and a frozen master; no Frappe required."""
import argparse
import csv
import gzip
import hashlib
import json
from collections import Counter
from copy import deepcopy
from decimal import Decimal, ROUND_CEILING
from pathlib import Path

from led_planning.engine.forecasting import forecast, reconciled_forecast
from led_planning.engine.manufacturing_simulator import run_experiment, scenario_definitions
from led_planning.engine.synthetic_demand import generate

ROOT = Path(__file__).resolve().parents[1] / "research_data"
METHODS = ["oracle", "seasonal_naive", "weekday_mean", "independent_daily", "ols", "wls", "ppc_wls"]
ORIGINS = ["2026-08-06", "2026-08-13", "2026-08-20", "2026-08-27", "2026-09-03", "2026-09-10", "2026-09-17", "2026-09-24", "2026-10-01"]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def scenarios(master):
    normal = scenario_definitions(master)["S1_normal"]
    cases = {}
    for factor in ("0.25", "1", "2"):
        case = deepcopy(normal)
        case["opening_inventory"] = {k: str(Decimal(v) * Decimal(factor)) for k, v in normal["opening_inventory"].items()}
        cases[f"inventory_{factor}"] = (case, 0.05)
    for delay in (0, 7, 14):
        case = deepcopy(normal)
        case["purchase_delay_by_item"] = {k: delay for k, bom in master["boms"].items() if bom is None}
        cases[f"purchase_delay_{delay}"] = (case, 0.05)
    for factor in ("0.10", "0.50", "1"):
        case = deepcopy(normal)
        case["capacity_multiplier_by_workstation"] = {master["bottleneck_workstation"]: factor}
        cases[f"capacity_{factor}"] = (case, 0.05)
    for delta in (0, 0.025, 0.05, 0.1):
        cases[f"delta_{delta}"] = (deepcopy(normal), delta)
    return cases


def quantity_by_item(records):
    out = Counter()
    for record in records:
        out[record["item"]] += Decimal(record["qty"])
    return out


def compare(wls, ppc):
    result = {}
    for label, key in (("manufacturing_jobs", "jobs"), ("purchase_receipts", "purchases")):
        left, right = quantity_by_item(wls[key]), quantity_by_item(ppc[key])
        diff = {item: str(right[item] - left[item]) for item in sorted(left.keys() | right.keys()) if right[item] != left[item]}
        result[label + "_quantity_delta_ppc_minus_wls"] = diff
        result[label + "_count_wls_ppc"] = [len(wls[key]), len(ppc[key])]
    for key in ("backlog_unit_days", "on_time_finished_goods_completion_rate", "urgent_replenishment_count", "late_production_qty"):
        result[key + "_wls_ppc"] = [wls["manufacturing_metrics"][key], ppc["manufacturing_metrics"][key]]
    return result


def forecast_comparison(rows, delta):
    result = []
    for origin in ORIGINS:
        a = reconciled_forecast(rows, origin, "wls")
        b = reconciled_forecast(rows, origin, "ppc_wls", delta=delta)
        assert [(r["item_code"], r["forecast_date"]) for r in a] == [(r["item_code"], r["forecast_date"]) for r in b]
        for x, y in zip(a, b):
            wx, py = Decimal(x["forecast_qty"]), Decimal(y["forecast_qty"])
            result.append({"origin": origin, "item": x["item_code"], "date": x["forecast_date"],
                           "wls": str(wx), "ppc": str(py),
                           "rounded_wls": int(wx.quantize(Decimal(1), rounding=ROUND_CEILING)),
                           "rounded_ppc": int(py.quantize(Decimal(1), rounding=ROUND_CEILING))})
    return result


def main(output):
    output.mkdir(parents=True, exist_ok=True)
    master_path = ROOT / "P08-RESUME-08/master_snapshot.json"
    data_path = ROOT / "P08-RESUME-06-forecast/synthetic_led_daily_demand.csv"
    master = json.loads(master_path.read_text())
    with data_path.open(newline="") as file:
        rows = list(csv.DictReader(file))
    assert rows == generate(seed=20261103)["rows"], "Saved CSV differs from seed-locked generator"
    normal_cases, sensitivity = scenario_definitions(master), scenarios(master)
    config = {"seed": 20261103, "origins": ORIGINS, "horizon_days": 28, "review_days": 7,
              "methods": METHODS, "baseline_scenarios": normal_cases,
              "sensitivity": {k: {"scenario": v[0], "delta": v[1]} for k, v in sensitivity.items()},
              "snapshot_sha256": digest(master_path), "dataset_sha256": digest(data_path),
              "source_sha256": {name: digest(Path(__file__).resolve().parents[1] / "engine" / name) for name in ("manufacturing_simulator.py", "forecasting.py", "reconciliation.py", "synthetic_demand.py")},
              "note": "One factor at a time; lot-for-lot, no costs. Oracle uses actual future demand."}
    (output / "config.json").write_text(json.dumps(config, indent=2) + "\n")
    base = [run_experiment(master, rows, ORIGINS, method, name, case)
            for name, case in normal_cases.items() for method in METHODS]
    raw_sensitivity, comparisons = {}, {}
    for name, (case, delta) in sensitivity.items():
        a = run_experiment(master, rows, ORIGINS, "wls", name, case)
        b = run_experiment(master, rows, ORIGINS, "ppc_wls", name, case, delta=delta)
        raw_sensitivity[name] = {"wls": a, "ppc_wls": b}
        comparisons[name] = compare(a, b)
        print(name, flush=True)
    forecast_paths = {str(delta): forecast_comparison(rows, delta) for delta in (0, 0.025, 0.05, 0.1)}
    summary = {key: {"daily_rows_different": sum(abs(Decimal(r["wls"]) - Decimal(r["ppc"])) > Decimal("0.000001") for r in values),
                     "rounded_rows_different": sum(r["rounded_wls"] != r["rounded_ppc"] for r in values), "rows": len(values)}
               for key, values in forecast_paths.items()}
    raw = json.dumps({"baseline": base, "sensitivity": raw_sensitivity}, sort_keys=True, separators=(",", ":")).encode()
    with (output / "raw_results.json.gz").open("wb") as file:
        with gzip.GzipFile(filename="", mode="wb", fileobj=file, mtime=0) as zipped:
            zipped.write(raw)
    (output / "sensitivity_results.json").write_text(json.dumps({"operational": comparisons, "forecast": summary}, indent=2) + "\n")
    (output / "forecast_comparison.json").write_text(json.dumps(forecast_paths, indent=2) + "\n")
    with (output / "baseline_metrics.csv").open("w", newline="") as file:
        fields = ["scenario", "method", "mae", "rmse", "wape", "protection_period_mae", "backlog_unit_days", "on_time_finished_goods_completion_rate", "urgent_replenishment_count"]
        writer = csv.DictWriter(file, fieldnames=fields); writer.writeheader()
        for row in base:
            writer.writerow({k: (row.get(k) if k in row else row["forecast_metrics"].get(k, row["manufacturing_metrics"].get(k))) for k in fields})
    (output / "run_manifest.json").write_text(json.dumps({"raw_sha256": hashlib.sha256(raw).hexdigest(), "config_sha256": digest(output / "config.json"), "baseline_runs": len(base), "sensitivity_runs": 2 * len(sensitivity), "forecast_comparison": summary}, indent=2) + "\n")
    print(json.dumps({"raw_sha256": hashlib.sha256(raw).hexdigest(), "forecast_comparison": summary}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    main(parser.parse_args().output)
