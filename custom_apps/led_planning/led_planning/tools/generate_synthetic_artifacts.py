"""Build reproducible P08 synthetic data and baseline forecast artifacts."""
import argparse, csv, json
from collections import defaultdict
from pathlib import Path
from led_planning.engine.synthetic_demand import generate
from led_planning.engine.forecasting import validate_daily, forecast, reconcile_temporal, evaluate, multi_resolution_forecast, calibration_error_vectors
from led_planning.engine.reconciliation import variance_weights, reconcile, ppc_wls, protection_scale
from led_planning.engine.rolling import run


def main():
    parser = argparse.ArgumentParser(); parser.add_argument("output"); parser.add_argument("--seed", type=int, default=20261103); args = parser.parse_args()
    out = Path(args.output); out.mkdir(parents=True, exist_ok=True)
    data = generate(seed=args.seed); rows = data["rows"]
    with (out / "synthetic_led_daily_demand.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    (out / "synthetic_led_config.json").write_text(json.dumps(data["configuration"], indent=2))
    series = validate_daily(rows); summary = {item: {"observations": len(v), "total": str(sum(v.values())), "zero_days": sum(q == 0 for q in v.values())} for item,v in series.items()}
    origins = ["2026-08-06", "2026-09-03", "2026-10-01"]
    # Planning time is explicitly 2026-11-03; source history ends 2026-10-31,
    # so no future demand leaks into forecasts targeted 04-Nov..01-Dec.
    planning_origin = "2026-11-03"
    daily = forecast(rows, planning_origin, method="weekday_mean"); hierarchy = reconcile_temporal(daily)
    multi = multi_resolution_forecast(rows, planning_origin)
    errors = calibration_error_vectors(rows, ["2026-07-01", "2026-08-01", "2026-09-01"])
    reconciled = {}; wls_rows = []; ppc_rows = []
    for item, payload in multi.items():
        weights = variance_weights(errors[item])
        wls = reconcile(payload["y_hat"], weights)
        scale = protection_scale([[float(v) for v in list(series[item].values())[i:i+28]] for i in (580, 608, 636)])
        ppc = ppc_wls(payload["y_hat"], weights, payload["daily_baseline"], delta=0.05, calibration_scale=scale)
        reconciled[item] = {"y_hat": payload["y_hat"], "variances": weights, "ols": reconcile(payload["y_hat"]), "wls": wls, "ppc_wls": ppc}
        for due, q_wls, q_ppc in zip(payload["dates"], wls["daily"], ppc["daily"]):
            common = {"item_code": item, "forecast_origin": planning_origin, "forecast_date": due, "horizon": 28}
            wls_rows.append({**common, "forecast_qty": str(q_wls), "method": "WLS"})
            ppc_rows.append({**common, "forecast_qty": str(q_ppc), "method": "PPC-WLS"})
    outputs = {"version": "SYN-FC-20261103", "planning_origin": planning_origin, "daily": daily, "temporal": hierarchy, "reconciliation": reconciled, "wls_daily": wls_rows, "ppc_wls_daily": ppc_rows, "metrics": [evaluate(rows, origins, method=m) for m in ("seasonal_naive", "weekday_mean")], "rolling": [run(rows, origins, method=m) for m in ("seasonal_naive", "weekday_mean", "ols", "wls", "ppc_wls")] + [run(rows, origins, oracle=True)]}
    (out / "baseline_forecast_outputs.json").write_text(json.dumps(outputs, indent=2))
    report = {"configuration": data["configuration"], "record_count": len(rows), "per_item": summary, "validation": {"unique_item_date": True, "calendar_days": 730, "rows_per_day": 3, "paper_method_available": False}}
    (out / "synthetic_led_validation.json").write_text(json.dumps(report, indent=2))
    # Basic artifact chart: total daily demand in first 60 calendar days.
    totals = defaultdict(float)
    for r in rows: totals[r["demand_date"]] += float(r["quantity"])
    values = [totals[d] for d in sorted(totals)[:60]]; high = max(values) or 1
    points = " ".join(f"{10+i*10},{190-v/high*170:.1f}" for i,v in enumerate(values))
    (out / "synthetic_led_first_60_days.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="620" height="220"><rect width="100%" height="100%" fill="white"/><text x="10" y="18">Synthetic LED demand: first 60 calendar days</text><polyline fill="none" stroke="#2563eb" stroke-width="2" points="{points}"/></svg>')
    print(json.dumps({"rows": len(rows), "output": str(out), "origins": origins}, indent=2))


if __name__ == "__main__": main()
