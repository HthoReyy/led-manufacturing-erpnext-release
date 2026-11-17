"""Fail closed on incomplete or inconsistent native manufacturing evidence."""
import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch
import frappe
from led_planning.adapters import mts_lineage
from led_planning.engine.explosion import PlanningError


class CompletedLineageTests(unittest.TestCase):
    def setUp(self):
        self.line=frappe._dict(name='LINE',item_code='FG',warehouse='WH',schedule_date='2026-11-11',stock_qty=20,
                               received_qty=0,ordered_qty=5,production_plan=None,material_request_plan_item=None,
                               sales_order=None,sales_order_item=None)
        self.doc=SimpleNamespace(name='MR',docstatus=1,status='Partially Ordered',amended_from=None,
                                 company='C',material_request_type='Manufacture',items=[self.line])
        self.claim=frappe._dict(name='CL',state='Active',native_doctype='Material Request',native_name='MR',
            company='C',item_code='FG',warehouse='WH',requirement_date='2026-11-11',source_run='RUN',
            recommendation_index=0,demand_id='D',covered_qty=20)
        self.source=SimpleNamespace(company='C',status='Calculated',is_invalid=0,
            result_json=json.dumps({'recommendations':[{'item':'FG','action':'Manufacture','date':'2026-11-11','demand_id':'D','qty':20}]}),
            review_json=json.dumps({'0':{'status':'Approved','draft':'MR'}}))
        self.wo=frappe._dict(name='WO',company='C',production_item='FG',fg_warehouse='WH',qty=5,produced_qty=5,
            status='Completed',material_request_item='LINE',production_plan=None,sales_order=None,project=None,amended_from=None)
        self.sle_qty=5

    def rows(self,doctype,**kwargs):
        return {'Work Order':[self.wo], 'Stock Entry':[frappe._dict(name='SE',purpose='Manufacture',is_return=0)],
                'Stock Entry Detail':[frappe._dict(name='DETAIL',item_code='FG',transfer_qty=5,s_warehouse=None,t_warehouse='WH')],
                'Stock Ledger Entry':[frappe._dict(name='SLE',item_code='FG',warehouse='WH',actual_qty=self.sle_qty)]}[doctype]

    def test_verified_completed_receipt_leaves_15_unconverted(self):
        with patch.object(mts_lineage.frappe,'get_doc',return_value=self.source),patch.object(mts_lineage.frappe,'get_all',side_effect=self.rows):
            result=mts_lineage.reconcile_submitted_request(self.doc,self.claim)
        self.assertEqual(result['unconverted_coverage'],'15')
        self.assertEqual(result['work_orders'][0]['receipts'][0]['ledger'],'SLE')

    def test_partial_work_order_remains_guarded(self):
        self.wo.produced_qty=3;self.wo.status='In Process'
        with patch.object(mts_lineage.frappe,'get_doc',return_value=self.source),patch.object(mts_lineage.frappe,'get_all',side_effect=self.rows):
            with self.assertRaisesRegex(PlanningError,'open or partial Work Order'):
                mts_lineage.reconcile_submitted_request(self.doc,self.claim)

    def test_open_wo_only_for_explicit_coverage_reconciliation(self):
        self.wo.produced_qty=0;self.wo.status='Not Started'
        def no_receipt(doctype,**kwargs):
            if doctype=='Stock Entry': return []
            return self.rows(doctype,**kwargs)
        with patch.object(mts_lineage.frappe,'get_doc',return_value=self.source),patch.object(mts_lineage.frappe,'get_all',side_effect=no_receipt):
            with self.assertRaises(PlanningError):
                mts_lineage.reconcile_submitted_request(self.doc,self.claim)
            result=mts_lineage.reconcile_submitted_request(self.doc,self.claim,allow_open_for_reconciliation=True)
        self.assertEqual(result['unconverted_coverage'],'15')
        self.assertEqual(result['work_orders'][0]['outstanding'],'5')

    def test_open_wo_with_receipt_mismatch_still_fails_closed(self):
        self.wo.produced_qty=3;self.wo.status='In Process'
        with patch.object(mts_lineage.frappe,'get_doc',return_value=self.source),patch.object(mts_lineage.frappe,'get_all',side_effect=self.rows):
            with self.assertRaisesRegex(PlanningError,'produced quantity does not match receipts'):
                mts_lineage.reconcile_submitted_request(self.doc,self.claim,allow_open_for_reconciliation=True)

    def test_mismatched_stock_ledger_remains_guarded(self):
        self.sle_qty=4
        with patch.object(mts_lineage.frappe,'get_doc',return_value=self.source),patch.object(mts_lineage.frappe,'get_all',side_effect=self.rows):
            with self.assertRaisesRegex(PlanningError,'Stock Ledger Entry mismatch'):
                mts_lineage.reconcile_submitted_request(self.doc,self.claim)


if __name__=='__main__':unittest.main()
