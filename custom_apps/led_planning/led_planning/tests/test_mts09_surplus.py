"""Lot surplus stays planning coverage and is consumed before new lots."""
import unittest
from decimal import Decimal
from led_planning.engine.mts_time_phased import calculate


def calculate_case(forecast):
    return calculate({'as_of_date':'2026-11-10','protection_end':'2026-11-12',
        'required_receipt_date':'2026-11-11','eligible_on_hand':5,'safety_stock':0,'order_multiple':5,
        'forecasts':[{'date':'2026-11-11','origin':'2026-11-10','version':'V','qty':0},
                     {'date':'2026-11-12','origin':'2026-11-10','version':'V','qty':forecast}],
        'submitted_coverage':[{'source':'MR-source','date':'2026-11-11','qty':15}],
        'draft_coverage':[{'source':'MR-delta','date':'2026-11-11','qty':10}]})


class SurplusTests(unittest.TestCase):
    def test_existing_lot_supplies_increment_before_new_order(self):
        for qty,used,extra,surplus in [(27,7,0,3),(29,9,0,1),(31,10,5,0)]:
            with self.subTest(forecast=qty):
                result=calculate_case(qty)
                allocated=sum(Decimal(x['qty']) for x in result['allocations'] if x['source']=='MR-delta')
                self.assertEqual(allocated,used)
                self.assertEqual(Decimal(result['additional_qty']),extra)
                self.assertEqual(Decimal(result['excess_planning_coverage_at_end']),surplus)
                self.assertEqual(Decimal(result['buckets'][-1]['physical_projected_balance']),5-qty)

    def test_forecast_reduction_does_not_cancel_or_turn_plan_into_stock(self):
        result=calculate_case(15)
        self.assertEqual(Decimal(result['additional_qty']),0)
        self.assertEqual(Decimal(result['excess_planning_coverage_at_end']),15)
        self.assertEqual(Decimal(result['buckets'][-1]['physical_projected_balance']),-10)


if __name__=='__main__':unittest.main()
