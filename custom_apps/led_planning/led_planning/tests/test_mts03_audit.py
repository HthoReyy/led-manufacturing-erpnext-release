import unittest
from datetime import date
from decimal import Decimal

from led_planning.tools.mts03_replications import AuditedSimulator


class MassBalanceAuditTests(unittest.TestCase):
    def make_simulator(self):
        master = {
            'boms': {'FG': {'output_qty': '1', 'components': [{'item': 'RM', 'stock_qty': '2'}]}, 'RM': None},
            'items': {'FG': {'category': 'FG'}, 'RM': {'category': 'RM'}},
            'manufacturing': {'FG': {'workstation': 'W', 'minutes_per_unit': '1'}},
            'capacities': {'W': {'daily_minutes': '60'}}, 'primary_workstation': 'W',
        }
        return AuditedSimulator(master, {'opening_inventory': {'FG': '0', 'RM': '6'}}, date(2026, 1, 1), 'lost_sales')

    def test_manufacture_consumes_component_and_fulfillment_reduces_output(self):
        sim = self.make_simulator()
        sim._make_job('FG', 2, date(2026, 1, 2))
        sim.advance(date(2026, 1, 2), {'FG': 1})
        self.assertEqual(sim.on_hand['RM'], Decimal(2))
        self.assertEqual(sim.on_hand['FG'], Decimal(1))
        self.assertEqual(sim.audit_days, 1)

    def test_unrecorded_inventory_gain_fails_audit(self):
        sim = self.make_simulator()
        original = sim._fulfill

        def corrupt(day, demand):
            result = original(day, demand)
            sim.on_hand['RM'] += Decimal(1)
            return result

        sim._fulfill = corrupt
        with self.assertRaisesRegex(AssertionError, 'mass balance RM'):
            sim.advance(date(2026, 1, 2), {'FG': 0})
