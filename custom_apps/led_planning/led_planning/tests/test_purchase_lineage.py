import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from frappe import _dict as D
from led_planning.adapters import purchase_lineage as p
from led_planning.engine.explosion import PlanningError
from led_planning.engine.timed import plan


class PurchaseLineageTests(unittest.TestCase):
    def setUp(self):
        self.line=D(name='MRI',item_code='PCB',warehouse='Stores',stock_qty=198,ordered_qty=198,received_qty=198,schedule_date='2026-11-16')
        self.mr=D(name='MR',company='C',docstatus=1,material_request_type='Purchase',status='Received',amended_from=None)
        self.mr['items']=[self.line]
        self.claim=D(name='CL',company='C',action='Purchase',item_code='PCB',warehouse='Stores',covered_qty=198,
                     source_run='RUN',recommendation_index=0,demand_id='D',requirement_date='2026-11-16')
        self.run=D(company='C',status='Calculated',is_invalid=0,
                   result_json=json.dumps({'recommendations':[{'item':'PCB','action':'Purchase','date':'2026-11-16','demand_id':'D','qty':'198'}]}),
                   review_json=json.dumps({'0':{'status':'Approved','draft':'MR'}}))
        self.order=D(name='POI',parent='PO',item_code='PCB',warehouse='Stores',qty=198,stock_qty=198,received_qty=198,
                     conversion_factor=1,schedule_date='2026-11-16',material_request='MR',material_request_item='MRI')
        self.po=D(name='PO',company='C',docstatus=1,status='To Bill')
        self.receipt=D(name='PRI',parent='PR',item_code='PCB',warehouse='Stores',qty=198,stock_qty=198,conversion_factor=1,
                       rejected_qty=0,purchase_order='PO',purchase_order_item='POI',material_request='MR',material_request_item='MRI')
        self.pr=D(name='PR',company='C',docstatus=1,is_return=0)
        self.ledger=D(name='SLE',item_code='PCB',warehouse='Stores',actual_qty=198)
        self.rows={'LED Replenishment Claim':[self.claim],'Purchase Order Item':[self.order],
                   'Purchase Receipt Item':[self.receipt],'Stock Ledger Entry':[self.ledger]}
        docs={'Material Request':self.mr,'LED MRP Run':self.run,'Purchase Order':self.po,'Purchase Receipt':self.pr}
        self.fake=SimpleNamespace(get_doc=lambda dt,name:docs[dt],get_all=lambda dt,**kw:self.rows[dt])
        self.snap={'as_of_date':'2026-11-16','boms':{'PCB':None},'warehouses':['Stores']}

    def reconcile(self,owners=None):
        # Frappe Documents use attribute .items for child tables; _dict doesn't.
        doc=SimpleNamespace(**self.mr);doc.items=[self.line]
        original=self.fake.get_doc
        self.fake.get_doc=lambda dt,name:doc if dt=='Material Request' else original(dt,name)
        with patch.object(p,'frappe',self.fake):
            return p.reconcile_purchase_request('MR','C',self.snap,{'D'} if owners is None else owners)

    def partial(self,received):
        self.line.received_qty=self.order.received_qty=received
        self.receipt.qty=self.receipt.stock_qty=self.ledger.actual_qty=received
        self.po.status='To Receive and Bill';self.mr.status='Ordered'
        if not received:self.rows['Purchase Receipt Item']=[]

    def test_fully_received_uses_bin_only_even_if_submitted(self):
        trace=self.reconcile();self.assertEqual(trace['received'],'198');self.assertEqual(trace['supplies'],[])
        self.assertEqual(self.reconcile(owners={'new-owner'})['supplies'],[])

    def test_partial_receipt_counts_only_outstanding_po(self):
        self.partial(99);trace=self.reconcile()
        self.assertEqual(trace['supplies'][0]['qty'],'99')
        snap=dict(self.snap,horizon_days=28,available_stock={'PCB':'99'},supplies=trace['supplies'],
                  demands=[{'id':'D','item':'PCB','qty':198,'date':'2026-11-16'}],
                  policies={'PCB':{'action':'Purchase','lead_days':0}})
        result=plan(snap);self.assertEqual(result['requirements'][0]['net_qty'],'0')
        self.assertEqual(result['recommendations'],[])

    def test_open_ordered_request_is_confirmed_supply_not_stock(self):
        self.partial(0);trace=self.reconcile()
        self.assertEqual(trace['received'],'0');self.assertEqual(trace['supplies'][0]['qty'],'198')

    def test_open_unordered_request_blocks_without_inventing_supply(self):
        self.partial(0);self.line.ordered_qty=0;self.rows['Purchase Order Item']=[]
        with self.assertRaisesRegex(PlanningError,'unordered request residual'):self.reconcile()

    def test_ambiguous_po_line_blocks(self):
        self.order.material_request_item='wrong'
        with self.assertRaisesRegex(PlanningError,'ambiguous Purchase Order'):self.reconcile()

    def test_mismatched_receipt_or_ledger_blocks(self):
        self.ledger.actual_qty=197
        with self.assertRaisesRegex(PlanningError,'Stock Ledger'):self.reconcile()

    def test_unmanaged_request_blocks(self):
        self.rows['LED Replenishment Claim']=[]
        with self.assertRaisesRegex(PlanningError,'unmanaged'):self.reconcile()

    def test_counters_are_not_trusted_without_receipts(self):
        self.rows['Purchase Receipt Item']=[]
        with self.assertRaisesRegex(PlanningError,'received counter'):self.reconcile()

    def test_partial_other_owner_and_overdue_supply_block(self):
        self.partial(99)
        with self.assertRaisesRegex(PlanningError,'different planning obligation'):self.reconcile({'other'})
        self.order.schedule_date='2026-11-15'
        with self.assertRaisesRegex(PlanningError,'overdue'):self.reconcile()

    def test_return_requires_review(self):
        self.pr.is_return=1
        with self.assertRaisesRegex(PlanningError,'receipt/return lineage'):self.reconcile()
