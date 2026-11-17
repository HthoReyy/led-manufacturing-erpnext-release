from decimal import Decimal
import unittest
from led_planning.engine.mts import calculate
from led_planning.engine.explosion import PlanningError
from led_planning.engine.timed import plan


def case(**kwargs):
    base = {'as_of_date':'2026-01-01','review_days':2,'lead_days':2,
            'forecast':[{'date':f'2026-01-0{i}','qty':25} for i in range(2,6)],
            'on_hand':50,'reserved':0,'commitments':[],'receipts':[],
            'safety_stock':{'type':'fixed','qty':10},'order_multiple':5}
    base.update(kwargs); return base


class MTSTests(unittest.TestCase):
    def test_partial_delivery_consumes_forecast_without_double_counting_stock(self):
        before = calculate(case(on_hand=50, commitments=[{'source':'SO-1','date':'2026-01-02','qty':10}]))
        after = calculate(case(on_hand=47, reserved=4, commitments=[{'source':'SO-1','date':'2026-01-02',
            'qty':7,'reserved_qty':4,'forecast_consumption_qty':10}]))
        self.assertEqual(Decimal(after['committed_demand']), 7)
        self.assertEqual(Decimal(after['confirmed_demand_consumption']), 10)
        self.assertEqual(Decimal(after['inventory_position']), 40)
        self.assertEqual(after['inventory_position'], before['inventory_position'])
        self.assertEqual(after['target_stock'], before['target_stock'])
        self.assertEqual(after['new_replenishment_qty'], before['new_replenishment_qty'])

    def test_led_downlight_excess_draft_is_coverage_not_supply(self):
        r = calculate(case(review_days=2, lead_days=2,
            forecast=[{'date':f'2026-01-0{i}', 'qty':q} for i, q in
                      zip(range(2, 6), ('47.25', '47.25', '47.25', '47.50'))],
            on_hand=50, safety_stock={'type':'fixed','qty':10}, order_multiple=5,
            draft_claims=[{'source':'MR-200','qty':200}]))
        self.assertEqual(Decimal(r['forecast_demand']), Decimal('189.25'))
        self.assertEqual(Decimal(r['inventory_position']), 50)
        self.assertEqual(Decimal(r['scheduled_receipts']), 0)
        self.assertEqual(Decimal(r['gross_replenishment_requirement']), 150)
        self.assertEqual(Decimal(r['draft_claim_coverage']), 200)
        self.assertEqual(Decimal(r['excess_draft_coverage']), 50)
        self.assertEqual(Decimal(r['new_replenishment_qty']), 0)
        self.assertTrue(any('exceeds' in warning for warning in r['warnings']))

    def test_order_up_to_and_lot_multiple(self):
        r=calculate(case(on_hand=48,receipts=[{'source':'WO-1','date':'2026-01-03','qty':7}]))
        self.assertEqual((r['forecast_demand'],r['target_stock'],r['inventory_position'],r['new_replenishment_qty']),('100','110','55','55'))
        self.assertEqual(r['required_receipt_date'],'2026-01-03')

    def test_confirmed_consumes_forecast_and_reservation_once(self):
        r=calculate(case(on_hand=50,reserved=20,commitments=[{'source':'SO-1','date':'2026-01-02','qty':40,'reserved_qty':20}]))
        # Gross daily forecast 100; date-specific forecast overlap 25, excess 15
        # is additional confirmed demand. 100+15+10-50 = 75.
        self.assertEqual(Decimal(r['net_forecast_demand']),75)
        self.assertEqual(Decimal(r['confirmed_demand_consumption']),25)
        self.assertEqual(Decimal(r['inventory_position']),10)
        self.assertEqual(Decimal(r['new_replenishment_qty']),75)

    def test_claim_is_coverage_not_inventory_or_duplicate_order(self):
        r=calculate(case(draft_claims=[{'source':'MR-1','qty':40}]))
        self.assertEqual(r['inventory_position'],'50')
        self.assertEqual(r['total_replenishment_obligation'],'60')
        self.assertEqual(r['new_replenishment_qty'],'20')

    def test_incremental_order_respects_changed_multiple(self):
        r=calculate(case(on_hand=68, order_multiple=6, draft_claims=[{'source':'MR-old','qty':40}]))
        self.assertEqual(r['new_replenishment_qty'],'6')
        self.assertEqual(r['total_replenishment_obligation'],'46')
        r=calculate(case(on_hand=67, order_multiple=6, draft_claims=[{'source':'MR-old','qty':40}]))
        self.assertEqual(r['new_replenishment_qty'],'6')  # 46 covers unrounded 43; do not round twice.
        r=calculate(case(on_hand=67, order_multiple=6, draft_claims=[{'source':'MR-old','qty':44}]))
        self.assertEqual(r['new_replenishment_qty'],'0')

    def test_calibration_only_quantile_and_invalid_data(self):
        r=calculate(case(safety_stock={'type':'forecast_error','errors':[-5,1,2,3,4,5,6,7,8,9,10,11],'quantile':'.75'}))
        self.assertEqual(r['safety_stock'],'8')
        for policy in ({'type':'forecast_error','errors':[1,2],'quantile':'.9'}, {'type':'fixed','qty':'NaN'}):
            with self.assertRaises(PlanningError): calculate(case(safety_stock=policy))
        with self.assertRaises(PlanningError): calculate(case(reserved=51))
        with self.assertRaises(PlanningError): calculate(case(forecast=[]))
        with self.assertRaises(PlanningError): calculate(case(receipts=[{'source':'x','date':'2026-01-02','qty':1}]*2))

    def test_all_pipeline_counts_once_late_receipts_flagged_overdue_rejected(self):
        r=calculate(case(receipts=[{'source':'in','date':'2026-01-05','qty':5},{'source':'later','date':'2026-01-06','qty':100}]))
        self.assertEqual(r['scheduled_receipts'],'105')
        self.assertEqual(r['receipts_after_protection'],'100')
        self.assertEqual(r['new_replenishment_qty'],'0')
        self.assertIn('too late',r['warnings'][0])
        with self.assertRaises(PlanningError): calculate(case(receipts=[{'source':'old','date':'2025-12-31','qty':1}]))

    def test_three_mts_roots_share_component_stock_once(self):
        decision = calculate(case(forecast=[{'date':f'2026-01-0{i}','qty':2} for i in range(2,6)], on_hand=0,
                                  safety_stock={'type':'fixed','qty':2},order_multiple=1))
        boms = {name:{'name':'B-'+name,'output_qty':'1','components':[{'item':'S','stock_qty':'1'}]} for name in ('A','B','C')}
        boms['S'] = None
        snap={'as_of_date':'2026-01-01','horizon_days':28,'boms':boms,'available_stock':{'S':'10'},
              'policies':{**{name:{'action':'Manufacture','lead_days':0} for name in ('A','B','C')},'S':{'action':'Purchase','lead_days':0}},
              'demands':[{'id':'MTS-'+name,'item':name,'qty':decision['total_replenishment_obligation'],'date':'2026-01-03'} for name in ('A','B','C')]}
        rows=[r for r in plan(snap)['requirements'] if r['item']=='S']
        self.assertEqual(sum(Decimal(r['allocated_qty']) for r in rows),Decimal(10))
        self.assertEqual(sum(Decimal(r['net_qty']) for r in rows),Decimal(20))

if __name__ == '__main__': unittest.main()
