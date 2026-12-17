"""Native construction seams: defaults/mutations must not change approved units.

No site is initialized; native lifecycle behavior is simulated explicitly. Real
native API/rollback acceptance belongs to the independently guarded site suite.
"""
from decimal import Decimal
import json
from types import SimpleNamespace as NS
import unittest
from unittest.mock import Mock, patch

from led_planning.engine.explosion import PlanningError
from led_planning.services import stock_quantity, replenishment, mts_delta
from led_planning.led_planning.doctype.led_mrp_run import led_mrp_run


class NativeDraft(NS):
    def __init__(self, payload, mutate=None, precision=3):
        super().__init__(**{k:v for k,v in payload.items() if k!='items'})
        self.name=None; self.docstatus=0; self.status='Draft'; self.amended_from=None
        self.items=[NS(**payload['items'][0])]
        self.items[0].precision=lambda _: precision
        self.mutate=mutate; self.inserted=False
    def is_new(self):return not self.inserted
    def reload(self):return self
    def insert(self):
        self.inserted=True; self.name='MR-1'
        line=self.items[0]
        line.name='MRI-1'; line.parent=self.name; line.parenttype='Material Request'; line.parentfield='items'
        if self.mutate:self.mutate(self)
        return self


class QuantityCreationIntegrationTests(unittest.TestCase):
    def setUp(self):
        admitted = patch('led_planning.services.release_sources.require_creation', return_value=NS())
        admitted.start(); self.addCleanup(admitted.stop)
        self.mutate=None; self.precision=3; self.whole=1; self.drafts=[]
        self.claim=NS(name='CL-1', native_name=None, native_doctype=None, covered_qty=5,
                      insert=Mock(),save=Mock(),db_set=Mock())
        self.rec={'item':'RM','qty':'5','date':'2027-01-10','demand_id':'D','action':'Purchase'}
        self.reviews={'0':{'status':'Approved','history':[]}}
        self.run=NS(company='C',name='RUN',review_json='{}',_save_internal=Mock())
        self.env=NS(session=NS(user='planner'),get_doc=self.get_doc,as_json=json.dumps,utils=NS(now=lambda:'2027-01-01'),
                    db=NS(sql=lambda *a,**k:[],get_value=lambda dt,*a,**k:'Nos' if dt=='Item' else self.whole))
        for mod in (led_mrp_run,mts_delta,stock_quantity):
            p=patch.object(mod,'frappe',self.env);p.start();self.addCleanup(p.stop)
        p=patch.object(replenishment,'claim_existing_or_create',return_value=(self.claim,Decimal(5),False,[]));p.start();self.addCleanup(p.stop)
    def get_doc(self,payload):
        if payload['doctype']=='LED Replenishment Claim':
            for k,v in payload.items():setattr(self.claim,k,v)
            return self.claim
        doc=NativeDraft(payload,self.mutate,self.precision);self.drafts.append(doc);return doc
    def store(self):
        return led_mrp_run.LEDMRPRun._store_recommendation_draft(self.run,self.rec,'0',self.reviews,'Stores')
    def delta(self):
        rec={**self.rec,'action':'Manufacture'}
        decision={'demand_id':'D','input':{'on_hand':'0','order_multiple':'1','draft_claims':[]}}
        with patch.object(mts_delta,'_validate_scope',return_value=(NS(),{'qty':'5'},[])), \
             patch.object(mts_delta,'_require_current_allocations'), \
             patch.object(mts_delta,'_persist_coverage',return_value=[]):
            return mts_delta.create_draft(self.run,rec,'0',self.reviews,'Stores',decision)
    def test_generic_purchase_and_manufacture_always_pin_canonical_units(self):
        for action in ('Purchase','Manufacture'):
            with self.subTest(action=action):
                self.rec['action']=action;self.store();line=self.drafts[-1].items[0]
                self.assertEqual((line.uom,line.stock_uom,line.conversion_factor,line.qty,line.stock_qty),('Nos','Nos',1,5,5))
                self.assertTrue(self.claim.db_set.called)
    def test_generic_native_default_conversion_mutation_is_rejected_before_linkage(self):
        self.mutate=lambda doc:setattr(doc.items[0],'stock_qty',50)
        with self.assertRaises(PlanningError):self.store()
        self.claim.db_set.assert_not_called();self.run._save_internal.assert_not_called()
    def test_generic_native_child_reparent_mutation_is_rejected(self):
        self.mutate=lambda doc:setattr(doc.items[0],'parent','OTHER-MR')
        with self.assertRaises(PlanningError):self.store()
        self.claim.db_set.assert_not_called()
    def test_persisted_native_rounding_is_rechecked_before_claim_linkage(self):
        def persisted(doc):
            def reload():
                doc.items[0].stock_qty=4.999
                return doc
            doc.reload=reload
        self.mutate=persisted
        with self.assertRaises(PlanningError):self.store()
        self.claim.db_set.assert_not_called();self.run._save_internal.assert_not_called()
    def test_unrepresentable_native_stock_quantity_never_reaches_insert(self):
        self.rec['qty']='0.125';self.whole=0;self.precision=2
        with patch.object(replenishment,'claim_existing_or_create',return_value=(self.claim,Decimal('.125'),False,[])):
            with self.assertRaises(PlanningError):self.store()
        self.assertFalse(self.drafts[0].inserted);self.claim.db_set.assert_not_called()
    def test_mts_delta_pins_canonical_units_and_exact_child(self):
        self.delta();line=self.drafts[0].items[0]
        self.assertEqual((line.uom,line.stock_uom,line.conversion_factor,line.stock_qty,line.parent),('Nos','Nos',1,5,'MR-1'))
        self.claim.save.assert_called_once();self.run._save_internal.assert_called_once()
    def test_mts_delta_native_mutation_stops_link_history_and_allocations(self):
        self.mutate=lambda doc:setattr(doc.items[0],'conversion_factor',10)
        with self.assertRaises(PlanningError):self.delta()
        self.claim.save.assert_not_called();self.run._save_internal.assert_not_called()
        self.assertNotIn('draft',self.reviews['0'])

if __name__=='__main__':unittest.main()
