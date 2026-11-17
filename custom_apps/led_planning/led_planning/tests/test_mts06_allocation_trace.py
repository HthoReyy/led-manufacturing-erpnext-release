"""Daily allocation trace: pure calculations, not claim-writer acceptance."""
import unittest
from decimal import Decimal
from led_planning.engine.mts_time_phased import calculate
from led_planning.tests.test_mts_time_phased import fixture


class AllocationTraceTests(unittest.TestCase):
    def test_planning_coverage_does_not_inflate_physical_projection(self):
        result = calculate(fixture(submitted_coverage=[{'source':'MR-1','date':'2026-11-02','qty':15}]))
        self.assertEqual(Decimal(result['buckets'][-1]['physical_projected_balance']), -22)
        self.assertEqual(Decimal(result['buckets'][-1]['projected_balance']), -7)
        self.assertEqual(result['allocations'][0]['source'], 'MR-1')
        self.assertEqual(result['allocations'][0]['demand_date'], '2026-11-03')
        self.assertFalse(result['allocations'][0]['late'])
        self.assertEqual(Decimal(result['uncovered_obligations'][0]['qty']), 7)

    def test_late_coverage_is_traced_against_original_demand_date(self):
        result = calculate(fixture(draft_coverage=[{'source':'MR-late','date':'2026-11-04','qty':15}]))
        row = result['allocations'][0]
        self.assertEqual((row['source'], row['demand_date'], row['allocated_on'], row['late']),
                         ('MR-late','2026-11-03','2026-11-04',True))
        self.assertEqual(Decimal(result['additional_qty']),22)
        self.assertEqual(Decimal(result['uncovered_obligations'][0]['qty']),7)

    def test_confirmed_owner_and_overdue_date_are_preserved(self):
        result = calculate(fixture(eligible_on_hand=3, commitments=[
            {'source':'Sales Order:SO-1:LINE-1','date':'2026-10-31','qty':3}]))
        row = result['allocations'][0]
        self.assertEqual(row['demand_owner'], 'Sales Order:SO-1:LINE-1')
        self.assertEqual(row['demand_date'], '2026-10-31')
        self.assertTrue(row['late'])

    def test_sources_are_allocated_once_in_chronological_order(self):
        result = calculate(fixture(eligible_on_hand=4,
            forecasts=[{'date':'2026-11-02','origin':'2026-11-01','version':'A','qty':8},
                       {'date':'2026-11-03','origin':'2026-11-01','version':'A','qty':6},
                       {'date':'2026-11-04','origin':'2026-11-01','version':'A','qty':0}],
            firm_receipts=[{'source':'WO','date':'2026-11-03','qty':3}],
            draft_coverage=[{'source':'MR','date':'2026-11-02','qty':10}]))
        totals = {}
        for row in result['allocations']:
            totals[row['source']] = totals.get(row['source'],Decimal(0)) + Decimal(row['qty'])
        self.assertEqual(totals, {'opening':Decimal(4), 'MR':Decimal(7), 'WO':Decimal(3)})
        self.assertEqual(Decimal(result['excess_planning_coverage_at_end']),3)
        self.assertEqual(result['uncovered_obligations'],[])


if __name__ == '__main__':
    unittest.main()
