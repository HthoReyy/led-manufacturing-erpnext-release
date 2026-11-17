import unittest
from decimal import Decimal
from led_planning.engine.explosion import PlanningError
from led_planning.engine.mts_time_phased import calculate, daily_demand_identity


def fixture(**kwargs):
    base={'as_of_date':'2026-11-01','protection_end':'2026-11-04','required_receipt_date':'2026-11-02',
          'eligible_on_hand':0,'safety_stock':0,'order_multiple':1,
          'forecasts':[{'date':f'2026-11-0{i}','origin':'2026-11-01','version':'A','qty':q}
                       for i,q in [(2,0),(3,22),(4,0)]],
          'commitments':[],'firm_receipts':[],'draft_coverage':[], 'submitted_coverage':[]}
    base.update(kwargs);return base


class TimePhasedTests(unittest.TestCase):
    def test_daily_identity_survives_revision_and_distinguishes_scope_and_owner(self):
        scope={'company':'C','item':'FG','warehouse':'W','scenario':'baseline'}
        identity=daily_demand_identity(scope,'forecast','forecast','2026-11-03')
        self.assertEqual(identity,daily_demand_identity(dict(scope),'forecast','forecast','2026-11-03'))
        for key in scope:
            other=dict(scope);other[key]+='-other'
            self.assertNotEqual(identity,daily_demand_identity(other,'forecast','forecast','2026-11-03'))
        self.assertNotEqual(daily_demand_identity(scope,'confirmed','SO:1','2026-11-03'),
                            daily_demand_identity(scope,'confirmed','SO:2','2026-11-03'))
        with self.assertRaises(PlanningError):
            daily_demand_identity({**scope,'scenario':''},'forecast','forecast','2026-11-03')

    def test_daily_trace_revisions_and_confirmed_consumption(self):
        scope={'company':'C','item':'FG','warehouse':'W','scenario':'baseline'}
        first=fixture(daily_identity_scope=scope,
            commitments=[{'source':'SO:1','date':'2026-11-03','qty':2}])
        a=calculate(first)['daily_obligations']
        self.assertEqual([(r['kind'],Decimal(r['qty'])) for r in a], [('confirmed',Decimal(2)),('forecast',Decimal(20))])
        revised=fixture(daily_identity_scope=scope,as_of_date='2026-11-02',
            forecasts=[{'date':'2026-11-03','origin':'2026-11-02','version':'B','qty':25},
                       {'date':'2026-11-04','origin':'2026-11-02','version':'B','qty':0}],
            commitments=[{'source':'SO:1','date':'2026-11-03','qty':2}])
        b=calculate(revised)['daily_obligations']
        self.assertEqual([r['identity'] for r in a],[r['identity'] for r in b])
        self.assertEqual(Decimal(b[1]['qty']),23)
        self.assertEqual(b[1]['forecast_version'],'B')

    def test_submitted_coverage_delta_and_lot(self):
        entry=fixture(submitted_coverage=[{'source':'MR-1','date':'2026-11-02','qty':15}])
        self.assertEqual(Decimal(calculate(entry)['additional_qty']),7)
        entry['order_multiple']=5
        self.assertEqual(Decimal(calculate(entry)['additional_qty']),10)

    def test_late_receipt_cannot_meet_earlier_demand(self):
        x=fixture(forecasts=[{'date':f'2026-11-0{i}','origin':'2026-11-01','version':'A','qty':q}
                             for i,q in [(2,10),(3,0),(4,0)]],
                  firm_receipts=[{'source':'WO-1','date':'2026-11-04','qty':10}])
        r=calculate(x)
        self.assertEqual(Decimal(r['additional_qty']),10)
        self.assertEqual(Decimal(r['buckets'][-1]['projected_balance']),0)

    def test_forecast_revision_replaces_same_dated_demand(self):
        x=fixture(as_of_date='2026-11-02',protection_end='2026-11-04',required_receipt_date='2026-11-02',
                  forecasts=[{'date':'2026-11-03','origin':'2026-11-01','version':'A','qty':10},
                             {'date':'2026-11-03','origin':'2026-11-02','version':'B','qty':6},
                             {'date':'2026-11-04','origin':'2026-11-01','version':'A','qty':4}],
                  draft_coverage=[{'source':'MR-1','date':'2026-11-02','qty':7}])
        r=calculate(x);self.assertEqual(Decimal(r['additional_qty']),3)
        self.assertEqual(r['buckets'][1]['forecast_version'],'B')
        x['forecasts'].append({'date':'2026-11-03','origin':'2026-11-02','version':'C','qty':6})
        with self.assertRaises(PlanningError):calculate(x)

    def test_reduction_reports_excess_and_owner_is_unique(self):
        x=fixture(forecasts=[{'date':f'2026-11-0{i}','origin':'2026-11-01','version':'A','qty':q}
                             for i,q in [(2,0),(3,14),(4,0)]],
                  submitted_coverage=[{'source':'MR-1','date':'2026-11-02','qty':20}])
        r=calculate(x);self.assertEqual(Decimal(r['excess_planning_coverage_at_end']),6)
        self.assertEqual(Decimal(r['additional_qty']),0)
        x['firm_receipts']=[{'source':'MR-1','date':'2026-11-02','qty':20}]
        with self.assertRaises(PlanningError):calculate(x)

    def test_late_firm_supply_does_not_make_earlier_used_claim_excess(self):
        x=fixture(forecasts=[{'date':f'2026-11-0{i}','origin':'2026-11-01','version':'A','qty':q}
                             for i,q in [(2,10),(3,0),(4,0)]],
                  draft_coverage=[{'source':'MR-1','date':'2026-11-02','qty':10}],
                  firm_receipts=[{'source':'WO-1','date':'2026-11-04','qty':10}])
        r=calculate(x)
        self.assertEqual(Decimal(r['buckets'][-1]['projected_balance']),10)
        self.assertEqual(Decimal(r['excess_planning_coverage_at_end']),0)

    def test_confirmed_consumes_forecast_once(self):
        x=fixture(forecasts=[{'date':f'2026-11-0{i}','origin':'2026-11-01','version':'A','qty':q}
                             for i,q in [(2,0),(3,10),(4,0)]],
                  commitments=[{'source':'SO-1','date':'2026-11-03','qty':7,'forecast_consumption_qty':10}])
        r=calculate(x);self.assertEqual(Decimal(r['additional_qty']),7)

    def test_outside_window_commitment_does_not_consume_inside_forecast(self):
        x=fixture(forecasts=[{'date':f'2026-11-0{i}','origin':'2026-11-01','version':'A','qty':q}
                             for i,q in [(2,0),(3,0),(4,10)]],
                  commitments=[{'source':'SO-future','date':'2026-11-04','qty':15,'consumes_forecast':False}])
        r=calculate(x)
        self.assertEqual(Decimal(r['additional_qty']),25)
        self.assertEqual(Decimal(r['buckets'][-1]['forecast_consumed']),0)
