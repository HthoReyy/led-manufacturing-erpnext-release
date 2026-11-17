"""Scope boundaries for the submitted-MR delta writer."""
import copy
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from led_planning.adapters.mts import _single_bucket_delta_supported
from led_planning.engine.explosion import PlanningError
from led_planning.services.mts_allocation import release_cancelled_request


class DeltaScopeTests(unittest.TestCase):
    def setUp(self):
        self.entry={'as_of_date':'2026-11-09','lead_days':1,
            'forecast':[{'date':'2026-11-10','qty':0},{'date':'2026-11-11','qty':22}],
            'commitments':[],'receipts':[],'on_hand':'0','reserved':'0',
            'safety_stock':{'type':'fixed','qty':0}}
        self.claims=[{'kind':'submitted_request','lineage':{'work_orders':[]}}]

    def test_single_future_bucket_with_unconverted_source_is_supported(self):
        self.assertTrue(_single_bucket_delta_supported(self.entry,self.claims))

    def test_early_demand_and_multiple_positive_buckets_stay_guarded(self):
        earlier=copy.deepcopy(self.entry);earlier['forecast'][0]={'date':'2026-11-09','qty':1}
        earlier['forecast'][1]['qty']=0
        self.assertFalse(_single_bucket_delta_supported(earlier,self.claims))
        multiple=copy.deepcopy(self.entry);multiple['forecast'][0]['qty']=1
        self.assertFalse(_single_bucket_delta_supported(multiple,self.claims))

    def test_real_stock_commitment_receipt_or_safety_stays_guarded(self):
        for key,value in [('reserved','1'),('commitments',[{'source':'SO'}]),
                          ('receipts',[{'source':'WO'}]),('safety_stock',{'type':'fixed','qty':1})]:
            entry=copy.deepcopy(self.entry);entry[key]=value
            with self.subTest(key=key):self.assertFalse(_single_bucket_delta_supported(entry,self.claims))

    def test_proven_completed_source_is_eligible(self):
        claims=[{'kind':'submitted_request','lineage':{'work_orders':[{'work_order':'WO-1'}]}}]
        self.assertTrue(_single_bucket_delta_supported(self.entry,claims))

    def test_cancel_hook_refuses_live_document_before_any_sql(self):
        with patch('led_planning.services.mts_allocation.frappe') as fake:
            with self.assertRaises(PlanningError):release_cancelled_request(SimpleNamespace(docstatus=1))
            fake.db.sql.assert_not_called()


if __name__=='__main__':unittest.main()
