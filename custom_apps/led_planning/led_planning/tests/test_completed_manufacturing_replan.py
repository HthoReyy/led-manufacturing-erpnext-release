"""A completed managed MR is history, not another stock or supply lot."""
import copy
import unittest
from types import SimpleNamespace
from unittest.mock import patch
import frappe
from led_planning.adapters import mts, mts_lineage
from led_planning.engine.explosion import PlanningError
from led_planning.tests import test_mts09_lineage as fixtures


class CompletedManufacturingReplanTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.CompletedLineageTests(); self.fixture.setUp()
        f = self.fixture
        f.line.stock_qty = f.line.ordered_qty = f.claim.covered_qty = 5
        f.claim.action = 'Manufacture'
        f.doc.status = 'Ordered'
        f.wo.update(docstatus=1, material_request='MR')
        self.claims = ['CL']
        self.snapshot = {'warehouses':['WH'],'boms':{'FG':{'name':'BOM'}},
                         'available_stock':{'FG':'0'},'supplies':[],'demands':[]}

    def get_doc(self,doctype,name,**kwargs):
        return {'Material Request':self.fixture.doc, 'LED Replenishment Claim':self.fixture.claim,
                'LED MRP Run':self.fixture.source}[doctype]

    def get_all(self,doctype,**kwargs):
        if doctype == 'LED Replenishment Claim': return self.claims
        return self.fixture.rows(doctype,**kwargs)

    def reconcile(self):
        with patch.object(mts_lineage.frappe,'get_doc',side_effect=self.get_doc), \
             patch.object(mts_lineage.frappe,'get_all',side_effect=self.get_all):
            return mts_lineage.reconcile_completed_request('MR','C',self.snapshot)

    def test_completed_subassembly_is_verified_without_recreating_consumed_stock(self):
        before=copy.deepcopy(self.snapshot)
        trace=self.reconcile()
        self.assertEqual(trace['completed_qty'],'5')
        self.assertEqual(trace['additional_supply_qty'],'0')
        self.assertEqual(trace['unconverted_coverage'],'0')
        self.assertEqual(self.snapshot,before)

    def test_repeated_previews_are_identical_and_preserve_claim_and_request(self):
        f=self.fixture
        before=(copy.deepcopy(f.line),copy.deepcopy(f.claim),copy.deepcopy(self.snapshot))
        first=self.reconcile();second=self.reconcile()
        self.assertEqual(first,second)
        self.assertEqual(before,(f.line,f.claim,self.snapshot))

    def test_ordered_100_percent_is_not_proof_of_completed_production(self):
        self.fixture.wo.status='Not Started';self.fixture.wo.produced_qty=0
        with self.assertRaisesRegex(PlanningError,'open or partial Work Order'):self.reconcile()

    def test_partial_production_remains_guarded(self):
        self.fixture.wo.status='In Process';self.fixture.wo.produced_qty=3
        with self.assertRaisesRegex(PlanningError,'open or partial Work Order'):self.reconcile()

    def test_partial_conversion_remains_guarded_even_when_one_wo_completed(self):
        self.fixture.line.stock_qty=self.fixture.claim.covered_qty=20
        with self.assertRaisesRegex(PlanningError,'remains open or partially fulfilled'):self.reconcile()

    def test_unmanaged_request_and_multiple_claims_remain_guarded(self):
        for claims in ([],['CL','OTHER']):
            self.claims=claims
            with self.assertRaisesRegex(PlanningError,'unmanaged or ambiguous'):self.reconcile()

    def test_unlinked_or_draft_work_orders_remain_guarded(self):
        for changes in ({'material_request_item':'OTHER'},{'docstatus':0},{'material_request':'OTHER'}):
            with patch.dict(self.fixture.wo,changes):
                with self.assertRaisesRegex(PlanningError,'ambiguous Work Order linkage'):self.reconcile()

    def test_missing_or_incorrect_receipt_still_blocks(self):
        self.fixture.sle_qty=4
        with self.assertRaisesRegex(PlanningError,'Stock Ledger Entry mismatch'):self.reconcile()

    def test_completed_manufacturing_requests_are_audited_separately_from_fg_claims(self):
        request=SimpleNamespace(name='MR',docstatus=1,item_code='SFG',material_request_type='Manufacture')
        fake=SimpleNamespace(db=SimpleNamespace(sql=lambda *a,**kw:[request]))
        snapshot={'supplies':[], 'available_stock':{'SFG':'0'}}
        trace={'completed_qty':'5','additional_supply_qty':'0'}
        with patch.object(mts, 'frappe', fake), patch.object(mts, 'is_limited_planner', return_value=False), \
             patch.object(mts_lineage, 'reconcile_completed_request', return_value=trace) as reconcile:
            purchases=mts._validate_open_obligations('C',['FG'],'WH',set(),['FG','SFG'],['WH'],snapshot)
        reconcile.assert_called_once_with('MR','C',snapshot,authorize_source=None)
        self.assertEqual(purchases,[])
        self.assertEqual(snapshot['completed_manufacturing_requests'],[trace])
        self.assertEqual(snapshot['supplies'],[])
        self.assertEqual(snapshot['available_stock'],{'SFG':'0'})
