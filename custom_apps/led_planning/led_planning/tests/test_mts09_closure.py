"""Authorization-path safety for stale MTS allocation coverage."""
import unittest
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock, patch
import frappe
from led_planning.engine.explosion import PlanningError
from led_planning.led_planning.doctype.led_mrp_run.led_mrp_run import _mts_delta_context
from led_planning.services import mts_delta


class ClosureTests(unittest.TestCase):
    def setUp(self):
        self.decision={'single_bucket_delta_supported':True,'item':'FG','demand_id':'D','warehouse':'WH',
                       'input':{'on_hand':'5','order_multiple':'5'}}
        self.root={'item':'FG','action':'Manufacture','demand_id':'D','date':'2026-11-11','qty':'10'}
        self.child={'item':'RM','action':'Purchase','demand_id':'D','date':'2026-11-10','qty':'10'}
        self.snapshot={'mts':{'items':[self.decision]}}

    def test_child_resolves_to_same_source_but_unrelated_demand_does_not(self):
        result={'recommendations':[self.root,self.child]}
        decision,index,root=_mts_delta_context(self.snapshot,result,self.child)
        self.assertEqual((decision,index,root),(self.decision,'0',self.root))
        self.assertIsNone(_mts_delta_context(self.snapshot,result,{**self.child,'demand_id':'OTHER'}))

    def test_ambiguous_root_is_rejected(self):
        with self.assertRaisesRegex(PlanningError,'ambiguous'):
            _mts_delta_context(self.snapshot,{'recommendations':[self.root,self.root]},self.child)

    def test_stale_allocation_blocks_approval_or_draft(self):
        claim=SimpleNamespace(name='C');live=[(claim,None,Decimal(10))]
        db=SimpleNamespace(sql=Mock(return_value=[frappe._dict(name='A',allocation_owner='D',allocated_qty=15)]))
        with patch.object(mts_delta,'frappe',SimpleNamespace(db=db)):
            with self.assertRaisesRegex(PlanningError,'exceeds eligible'):
                mts_delta._require_current_allocations(live,'D')
            db.sql.return_value=[frappe._dict(name='A',allocation_owner='D',allocated_qty=10)]
            mts_delta._require_current_allocations(live,'D')

    def test_linked_root_draft_not_counted_twice_for_child_validation(self):
        live=[(SimpleNamespace(name='SOURCE'),SimpleNamespace(name='MR',docstatus=1),Decimal(15)),
              (SimpleNamespace(name='DELTA'),SimpleNamespace(name='DRAFT',docstatus=0),Decimal(10))]
        with patch.object(mts_delta,'_validate_scope',return_value=(None,{'qty':27},live)),patch.object(mts_delta,'_require_current_allocations'):
            mts_delta.validate_approval(None,self.root,'WH',self.decision,'DRAFT')
            with self.assertRaisesRegex(PlanningError,'changed'):
                mts_delta.validate_approval(None,self.root,'WH',self.decision,'MISSING')


if __name__=='__main__':unittest.main()
