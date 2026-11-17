"""Aggregate the immutable R08 raw simulation JSON into reproducible thesis tables."""
import csv
import json
from decimal import Decimal
from pathlib import Path


def dec(value):
    return Decimal(str(value or 0))


def main(root):
    root = Path(root)
    source = json.loads((root / "experiment_results.json").read_text())
    metrics, per_item = [], []
    for result in source["results"]:
        forecast, manufacturing = result["forecast_metrics"], result["manufacturing_metrics"]
        inventory = manufacturing["average_inventory_by_category"]
        capacity = manufacturing["capacity_utilization_by_workstation"]
        row = {"scenario": result["scenario"], "method": result["method"],
               "mae": forecast["mae"], "rmse": forecast["rmse"], "wape": forecast["wape"],
               "protection_period_mae": forecast["protection_period_mae"],
               "temporal_coherence_error": forecast["temporal_coherence_error"],
               "raw_material_shortage_units": str(sum((dec(value) for value in manufacturing["raw_material_shortage_by_item"].values()), Decimal(0))),
               "subassembly_shortage_units": manufacturing["subassembly_shortage_units"],
               "finished_goods_unmet_units": str(sum((dec(value) for value in manufacturing["finished_goods_unmet_by_item"].values()), Decimal(0))),
               "backlog_unit_days": manufacturing["backlog_unit_days"],
               "on_time_fg_completion_rate": manufacturing["on_time_finished_goods_completion_rate"],
               "late_production_qty": manufacturing["late_production_qty"],
               "urgent_replenishment_count": manufacturing["urgent_replenishment_count"],
               "production_schedule_changes": manufacturing["production_schedule_changes"],
               "avg_inventory_rm": inventory.get("RM", "0"), "avg_inventory_sfg": inventory.get("SFG", "0"),
               "avg_inventory_fg": inventory.get("FG", "0"),
               "max_workstation_utilization": str(max((dec(value["utilization"]) for value in capacity.values()), default=Decimal(0)))}
        metrics.append(row)
        for item, values in forecast["by_item"].items():
            per_item.append({"scenario": result["scenario"], "method": result["method"], "item": item, **values,
                             "finished_goods_unmet_units": manufacturing["finished_goods_unmet_by_item"].get(item, "0")})
    fieldnames = list(metrics[0])
    with (root / "aggregated_metrics.csv").open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames); writer.writeheader(); writer.writerows(metrics)
    with (root / "per_sku_forecast_metrics.csv").open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(per_item[0])); writer.writeheader(); writer.writerows(per_item)
    summary = {"version": source["version"], "origins": source["origins"], "replanning_days": source["replanning_days"],
               "scenarios": source["scenarios"], "rows": metrics}
    (root / "aggregated_metrics.json").write_text(json.dumps(summary, indent=2))
    # Small inspectable vector chart: S4 unmet FG demand by method.
    s4 = [row for row in metrics if row["scenario"] == "S4_capacity_bottleneck"]
    values = [float(row["finished_goods_unmet_units"]) for row in s4]
    maximum = max(values) or 1
    bars = []
    for index, (row, value) in enumerate(zip(s4, values)):
        x, height = 80 + index * 115, 260 * value / maximum
        bars.append(f'<rect x="{x}" y="{310-height:.1f}" width="72" height="{height:.1f}" fill="#2563eb"/><text x="{x}" y="335" font-size="10">{row["method"]}</text><text x="{x}" y="{300-height:.1f}" font-size="10">{value:.0f}</text>')
    (root / "s4_capacity_unmet_demand.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="920" height="360"><rect width="100%" height="100%" fill="white"/>'
        '<text x="20" y="25" font-size="16">S4: Finished-goods unmet demand (units)</text><line x1="60" y1="310" x2="900" y2="310" stroke="black"/>'
        + ''.join(bars) + '</svg>')
    print(json.dumps({"runs": len(metrics), "per_sku_rows": len(per_item), "root": str(root)}, indent=2))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(); parser.add_argument("root")
    main(parser.parse_args().root)
