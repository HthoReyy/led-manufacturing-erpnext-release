import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
from led_planning.adapters import historical_demand, mts
from led_planning.engine.explosion import PlanningError


class MTSAdapterGuardTests(unittest.TestCase):
    def check(self, requests, claimed=()):
        fake=SimpleNamespace(db=SimpleNamespace(sql=Mock(return_value=requests)))
        with patch.object(mts, 'frappe', fake), patch.object(mts, 'is_limited_planner', return_value=False):
            mts._validate_open_obligations('Company', ['FG'], 'Warehouse', set(claimed))

    def test_unreserved_sales_lines_use_stock_units_and_row_identity(self):
        row=SimpleNamespace(name='row1',parent='SO1',item_code='FG',qty=10,stock_qty=20,delivered_qty=0,
            returned_qty=0,conversion_factor=2,delivery_date='2026-01-02',warehouse='Warehouse',
            delivered_by_supplier=0,status='To Deliver and Bill')
        # This ordinary-order fixture has deployed history schema but no
        # registered historical datasets or marked orders. Run the real history
        # reader against that explicit source inventory, without a live site.
        def empty_history(doctype, **kwargs):
            self.assertIn(doctype, ('Sales Order', historical_demand.DATASET))
            return []

        fake=SimpleNamespace(db=SimpleNamespace(sql=Mock(return_value=[row]),
            table_exists=Mock(return_value=True)), get_all=Mock(side_effect=empty_history))
        with patch.object(mts, 'frappe', fake), patch.object(historical_demand, 'frappe', fake), \
                patch.object(mts, 'require_source_read'):
            out=mts._sales_commitments('Company','FG','Warehouse','2026-01-01')
            self.assertEqual(out,[{'source':'Sales Order:SO1:row1','date':'2026-01-02','qty':'20','reserved_qty':'0'}])
            fake.db.table_exists.assert_called_once_with(historical_demand.EVIDENCE)
            self.assertEqual([call.args[0] for call in fake.get_all.call_args_list],
                             ['Sales Order', historical_demand.DATASET])
            row.delivered_qty=2
            with self.assertRaises(PlanningError): mts._sales_commitments('Company','FG','Warehouse','2026-01-01')
            row.delivered_qty=0
            row.returned_qty=1
            with self.assertRaises(PlanningError): mts._sales_commitments('Company','FG','Warehouse','2026-01-01')

    def test_unmanaged_and_submitted_request_fail_closed(self):
        for request,claims in [(SimpleNamespace(item_code='FG',name='MR-1',docstatus=0),()),
                               (SimpleNamespace(item_code='FG',name='MR-1',docstatus=1),())]:
            with self.assertRaises(PlanningError): self.check([request], claims)

    def test_matching_managed_draft_passes(self):
        self.check([SimpleNamespace(item_code='FG',name='MR-1',docstatus=0)], ('MR-1',))

    def test_digest_detects_material_change_and_is_key_order_independent(self):
        self.assertEqual(mts._digest({'a':1,'b':2}),mts._digest({'b':2,'a':1}))
        self.assertNotEqual(mts._digest({'a':1}),mts._digest({'a':2}))

    def test_unreconciled_wo_reservation_and_fg_reservation_fail_closed(self):
        wo={'item_code':'RM','warehouse':'Stores','reserved_qty':10,'from_voucher_type':'Work Order'}
        fg={'item_code':'FG','warehouse':'FG Store','reserved_qty':4,'from_voucher_type':'Sales Order'}
        for row in (wo,fg):
            with self.assertRaises(PlanningError): mts._validate_reservations([row],['FG'],'FG Store')
        mts._validate_reservations([{**wo,'consumed_qty':10}],['FG'],'FG Store')

if __name__=='__main__': unittest.main()
