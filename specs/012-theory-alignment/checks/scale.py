"""NFR-001 with the rules of Feature 012: one plan with 200 products and 91 days is calculated in less than 120 seconds. No site is needed.

    /workspace/development/lmd-bench/env/bin/python specs/012-theory-alignment/checks/scale.py

The products are synthetic: 140 downlight-like and 60 project-like luminaires with the demand rules of the demo data, three years of
history each. Every product uses two of twelve machines and three of forty materials. The script times the engine steps the page runs
when a plan is calculated: forecast with PPC-WLS (the errors of both methods at eleven weekly reviews and the protection-period errors
at twelve calibration origins), safety stock by equation (5) with groups of the same demand pattern, lots, levelling limited by holding
cost against overtime, and material needs.
"""
import json
import sys
import time
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "custom_apps/led_planning"))

import numpy as np  # noqa: E402

from led_planning.demo import synthetic_demand  # noqa: E402
from led_planning.engine import forecasting, production, purchasing  # noqa: E402

PRODUCTS, HORIZON, LIMIT = 200, 91, 120.0


def products(random):
    result = {}
    for index in range(PRODUCTS):
        if index < 140:
            result[f"P{index:03d}"] = {"level": float(random.uniform(2, 40)), "growth": float(random.uniform(-0.05, 0.25)),
                                       "shape": float(random.uniform(3, 8)), "large": 0.02}
        else:
            result[f"P{index:03d}"] = {"project": float(random.uniform(0.05, 0.4)), "median": float(random.uniform(4, 20)), "spread": 0.9,
                                       "smallest": 2, "largest": 120, "growth": 0.05}
    return result


def main():
    random = np.random.default_rng(11)
    data = json.loads((ROOT / "custom_apps/led_planning/led_planning/demo/master_data.json").read_text())
    holidays = sorted(date.fromisoformat(d) for d in data["holidays"])
    started = time.perf_counter()
    found = synthetic_demand.generate("2024-01-01", 36, 11, data["tet"], holidays, products(random))
    history = {}
    for row in found["rows"]:
        history.setdefault(row["item_code"], []).append(row["quantity"])
    first, last = date(2024, 1, 1), date.fromisoformat(found["end"])
    times = {"data": time.perf_counter() - started}

    started = time.perf_counter()
    result = forecasting.run(history, first, HORIZON, "PPC-WLS", holidays)
    times["forecast"] = time.perf_counter() - started

    started = time.perf_counter()
    closed = set(holidays)
    is_working = lambda day: day.weekday() != 6 and day not in closed
    begin = last + timedelta(days=1)
    lots, groups = [], {}
    for item in history:
        groups.setdefault(result["pattern"][item]["pattern"], []).extend(result["residuals"][item]["PPC-WLS"] or [])
    for item, path in result["daily"].items():
        demand = [(begin + timedelta(days=i), float(q)) for i, q in enumerate(path)]
        average = sum(q for _, q in demand) / len(demand)
        safety = production.safety_stock("Service level", 95, result["residuals"][item]["PPC-WLS"], groups[result["pattern"][item]["pattern"]], average, 3)
        for lot in production.plan_lots(demand, 0.0, safety["qty"], 1, is_working):
            lot.update({"name": f"{item}-{lot['sale_date']}", "lot": f"{item}-{lot['sale_date']}", "item": item})
            lots.append(lot)
    times["lots"] = time.perf_counter() - started

    started = time.perf_counter()
    minutes = {item: {f"M{(n + k * 5) % 12:02d}": float(random.uniform(2, 8)) for k in range(2)} for n, item in enumerate(history)}
    # Each machine works 115% of its average daily load: busy weeks still have to move work earlier.
    load = production.machine_load(lots, minutes)
    open_days = sum(is_working(begin + timedelta(days=i)) for i in range(HORIZON))
    hours = {machine: 1.15 * sum(days.values()) / open_days for machine, days in load.items()}
    capacity = lambda machine, day: hours[machine] if is_working(day) else 0.0
    # Unit costs and machine rates of the demo's order of size; 20% a year to hold, 50% more per overtime hour.
    reach = production.reach(minutes, {item: float(random.uniform(150_000, 400_000)) for item in history}, {f"M{i:02d}": 90_000.0 for i in range(12)}, 50, 20)
    short, moved = production.level(lots, minutes, capacity, last - timedelta(days=30), is_working, None, reach)
    times["levelling"] = time.perf_counter() - started

    started = time.perf_counter()
    boms = {item: {"name": f"BOM-{item}", "output_qty": "1", "components": [{"item": f"RM{(n + k * 7) % 40:02d}", "stock_qty": str(round(random.uniform(1, 6), 2))}
                                                                            for k in range(3)]} for n, item in enumerate(history)}
    boms.update({f"RM{i:02d}": None for i in range(40)})
    needs = purchasing.requirements(lots, boms, {f"RM{i:02d}": 500.0 for i in range(40)}, 1, "Monthly", {f"RM{i:02d}": 100.0 for i in range(40)})
    times["materials"] = time.perf_counter() - started

    total = sum(times.values())
    patterns = {}
    for item in history:
        patterns[result["pattern"][item]["pattern"]] = patterns.get(result["pattern"][item]["pattern"], 0) + 1
    print(json.dumps({"products": len(history), "patterns": patterns, "history_days": len(next(iter(history.values()))), "horizon": HORIZON, "lots": len(lots),
                      "material_rows": len(needs), "moved_units": sum(moved.values()), "short_hours": round(sum(short.values()) / 60, 1),
                      "seconds": {k: round(v, 1) for k, v in times.items()}, "total": round(total, 1), "limit": LIMIT}, indent=1))
    print("SCALE OK" if total < LIMIT else "SCALE TOO SLOW")
    return total < LIMIT


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
