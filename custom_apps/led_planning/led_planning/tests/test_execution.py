import unittest
from led_planning.engine.execution import summarize, replenishment_obligation
from led_planning.engine.scenario import simulate


class ExecutionTests(unittest.TestCase):
    def snapshot(self, transferred=0, consumed=0, produced=0):
        return {"as_of_date": "2026-11-03", "bins": [{"item_code": "DRV", "warehouse": "Stores", "actual_qty": 2}], "work_orders": [{"name": "WO-1", "production_item": "LED", "qty": 10, "produced_qty": produced, "status": "In Process", "wip_warehouse": "WIP", "required_items": [{"item_code": "DRV", "required_qty": 10, "transferred_qty": transferred, "consumed_qty": consumed, "source_warehouse": "Stores"}]}]}

    def test_partial_transfer_is_owned_wip_not_free_stock(self):
        data = summarize(self.snapshot(transferred=6))
        m = data["work_orders"][0]["materials"][0]
        self.assertEqual("6", m["wip_held_qty"])
        self.assertEqual("4", m["outstanding_qty"])
        self.assertEqual("2", m["shortage_qty"])

    def test_replenishment_obligation_counts_wip_or_consumption_once(self):
        self.assertEqual(4, replenishment_obligation({"required_qty": 10, "transferred_qty": 6, "consumed_qty": 4}))
        self.assertEqual(6, replenishment_obligation({"required_qty": 10, "transferred_qty": 0, "consumed_qty": 4}))
        with self.assertRaisesRegex(ValueError, "reversal"):
            replenishment_obligation({"required_qty": 10, "returned_qty": 1})

    def test_consumption_does_not_reappear_as_requirement(self):
        m = summarize(self.snapshot(transferred=6, consumed=4))["work_orders"][0]["materials"][0]
        self.assertEqual("2", m["wip_held_qty"])
        self.assertEqual("4", m["outstanding_qty"])

    def test_completed_output_not_remaining(self):
        wo = summarize(self.snapshot(produced=10))["work_orders"][0]
        self.assertEqual("0", wo["remaining_qty"])
        self.assertEqual("Ready", wo["material_readiness"])

    def test_unreconciled_movement_remains_needs_review_even_if_overdue(self):
        snapshot = self.snapshot(transferred=6)
        snapshot["work_orders"][0].update({"needs_review_reason": "ledger mismatch", "planned_end_date": "2026-10-01"})
        row = summarize(snapshot)["work_orders"][0]
        self.assertEqual("Needs Review", row["material_readiness"])
        self.assertEqual("ledger mismatch", row["needs_review_reason"])

    def test_scenario_is_overlay_only(self):
        baseline = summarize(self.snapshot(transferred=6))
        out = simulate(baseline, {"supplier_delay_days": 3, "component_shortage": {"DRV": 1}, "capacity_factor": "0.5"})
        self.assertEqual("10", baseline["work_orders"][0]["remaining_qty"])
        self.assertEqual("10", out["late_quantity"])
        self.assertEqual("3", out["affected_work_orders"][0]["material_shortage_qty"])
        self.assertEqual("10", out["baseline_metrics"]["demand_quantity"])
        self.assertEqual("10", out["scenario_metrics"]["late_production_quantity"])

    def test_emergency_supply_reduces_overlay_shortage(self):
        out = simulate(summarize(self.snapshot(transferred=6)), {"emergency_supply": {"DRV": 2}})
        self.assertEqual([], out["affected_work_orders"])
        self.assertEqual("0", out["late_quantity"])

    def test_demand_and_capacity_overlay_marks_affected_quantity(self):
        out = simulate(summarize(self.snapshot(transferred=10)), {"demand_factor": "1.5", "capacity_factor": "0.7"})
        self.assertEqual("15.0", out["late_quantity"])
        self.assertEqual("0", out["affected_work_orders"][0]["material_shortage_qty"])
