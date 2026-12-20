import unittest
from led_planning.engine.execution import replenishment_obligation


class ExecutionTests(unittest.TestCase):
    """Order readiness and progress are covered by test_production_readiness.py."""

    def test_replenishment_obligation_counts_wip_or_consumption_once(self):
        self.assertEqual(4, replenishment_obligation({"required_qty": 10, "transferred_qty": 6, "consumed_qty": 4}))
        self.assertEqual(6, replenishment_obligation({"required_qty": 10, "transferred_qty": 0, "consumed_qty": 4}))
        with self.assertRaisesRegex(ValueError, "reversal"):
            replenishment_obligation({"required_qty": 10, "returned_qty": 1})
