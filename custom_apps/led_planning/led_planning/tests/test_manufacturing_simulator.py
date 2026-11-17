import unittest

from decimal import Decimal
from datetime import date, timedelta

from led_planning.engine.manufacturing_simulator import ManufacturingSimulator, run_experiment, scenario_definitions
from led_planning.engine.synthetic_demand import generate
from led_planning.engine.forecasting import forecast, validate_daily


def master_fixture():
    boms = {
        "LED-DOWNLIGHT-9W": {"name": "BOM-9W", "output_qty": "1", "components": [{"item": "DRIVER-ASSEMBLY-STANDARD", "stock_qty": "1"}, {"item": "LED-MODULE-STANDARD", "stock_qty": "1"}]},
        "LED-DOWNLIGHT-12W": {"name": "BOM-12W", "output_qty": "1", "components": [{"item": "DRIVER-ASSEMBLY-STANDARD", "stock_qty": "1"}, {"item": "LED-MODULE-STANDARD", "stock_qty": "1"}]},
        "LED-INDUSTRIAL-CUSTOM": {"name": "BOM-I", "output_qty": "1", "components": [{"item": "DRIVER-ASSEMBLY-CUSTOM", "stock_qty": "1"}, {"item": "LED-MODULE-STANDARD", "stock_qty": "1"}]},
        "DRIVER-ASSEMBLY-STANDARD": {"name": "BOM-DS", "output_qty": "1", "components": [{"item": "RM-DRIVER-PCB", "stock_qty": "1"}, {"item": "RM-CAP", "stock_qty": "2"}]},
        "DRIVER-ASSEMBLY-CUSTOM": {"name": "BOM-DC", "output_qty": "1", "components": [{"item": "RM-DRIVER-PCB", "stock_qty": "2"}, {"item": "RM-CAP", "stock_qty": "1"}]},
        "LED-MODULE-STANDARD": {"name": "BOM-MS", "output_qty": "1", "components": [{"item": "RM-LED", "stock_qty": "1"}, {"item": "RM-BOARD", "stock_qty": "1"}]},
        "RM-DRIVER-PCB": None, "RM-CAP": None, "RM-LED": None, "RM-BOARD": None,
    }
    items = {}
    for item, bom in boms.items():
        category = "RM" if bom is None else "FG" if item.startswith("LED-") and "MODULE" not in item else "SFG"
        items[item] = {"category": category, "lead_time_days": 1}
    return {"version": "unit-fixture", "boms": boms, "items": items,
            "inventory": {item: "0" for item in boms},
            "manufacturing": {item: {"workstation": "Electrical Test Bench", "minutes_per_unit": "2"} for item, bom in boms.items() if bom},
            "capacities": {"Electrical Test Bench": {"daily_minutes": "80"}},
            "primary_workstation": "Electrical Test Bench"}


class ManufacturingSimulatorTests(unittest.TestCase):
    def test_bom_capacity_simulation_is_deterministic_and_nonposting(self):
        master = master_fixture()
        rows = generate(seed=9)["rows"]
        scenario = scenario_definitions(master)["S2_material_shortage"]
        first = run_experiment(master, rows, ["2026-09-03", "2026-09-10"], "wls", "S2_material_shortage", scenario)
        second = run_experiment(master, rows, ["2026-09-03", "2026-09-10"], "wls", "S2_material_shortage", scenario)
        self.assertEqual(first, second)
        self.assertTrue(first["invariants"]["nonnegative_inventory"])
        self.assertTrue(first["invariants"]["capacity_not_exceeded"])
        self.assertTrue(first["invariants"]["non_posting"])
        self.assertIsNone(first["forecast_metrics"]["temporal_coherence_error"])
        measured = first["manufacturing_metrics"]["capacity_utilization_by_workstation"]["Electrical Test Bench"]
        self.assertEqual(Decimal(measured["available_minutes"]), Decimal(80 * len(first["daily_log"])))
        self.assertGreater(len(first["purchases"]), 0)
        self.assertGreater(len(first["jobs"]), 0)
        for row in first["capacity"]:
            self.assertLessEqual(float(row["used_minutes"]), float(row["available_minutes"]) + 1e-7)

    def test_shared_standard_driver_is_consumed_once_for_two_finished_goods(self):
        master = master_fixture()
        master["inventory"]["DRIVER-ASSEMBLY-STANDARD"] = "6"
        scenario = {"opening_inventory": dict(master["inventory"]), "capacity_multiplier": "1", "purchase_delay_by_item": {}}
        simulator = ManufacturingSimulator(master, scenario, "2026-09-03")
        simulator.plan("2026-09-03", [
            {"item_code": "LED-DOWNLIGHT-9W", "forecast_date": "2026-09-10", "forecast_qty": "10"},
            {"item_code": "LED-DOWNLIGHT-12W", "forecast_date": "2026-09-10", "forecast_qty": "5"},
        ])
        standard_jobs = [job for job in simulator.jobs.values() if job["item"] == "DRIVER-ASSEMBLY-STANDARD"]
        self.assertEqual(sum((job["qty"] for job in standard_jobs), Decimal(0)), Decimal(9))
        self.assertEqual(simulator.on_hand["DRIVER-ASSEMBLY-STANDARD"], Decimal(0))

    def test_protection_mae_uses_all_items_and_14_day_totals(self):
        rows = generate(seed=9)["rows"]
        origin = "2026-09-03"
        result = run_experiment(master_fixture(), rows, [origin], "oracle")
        self.assertEqual(Decimal(result["forecast_metrics"]["protection_period_mae"]), 0)
        self.assertEqual(len(result["forecast_metrics"]["by_item"]), 3)
        self.assertFalse(result["invariants"]["future_demand_not_used_for_forecast"])
        for metrics in result["forecast_metrics"]["by_item"].values():
            self.assertEqual(Decimal(metrics["protection_period_mae"]), 0)
        result = run_experiment(master_fixture(), rows, [origin], "weekday_mean")
        series = validate_daily(rows)
        predicted = forecast(rows, origin, method="weekday_mean")
        start = date.fromisoformat(origin)
        expected = []
        for item, actual in series.items():
            total = sum(Decimal(r["forecast_qty"]) for r in predicted if r["item_code"] == item and date.fromisoformat(r["forecast_date"]) <= start + timedelta(days=14))
            error = abs(total - sum(actual[start + timedelta(days=i)] for i in range(1, 15)))
            expected.append(error)
            self.assertAlmostEqual(float(result["forecast_metrics"]["by_item"][item]["protection_period_mae"]), float(error))
        self.assertAlmostEqual(float(result["forecast_metrics"]["protection_period_mae"]), float(sum(expected) / 3))

