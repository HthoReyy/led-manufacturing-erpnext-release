import types
import unittest
from unittest.mock import Mock, patch

from led_planning.services import mrp_access


class MRPScopeTests(unittest.TestCase):
    def setUp(self):
        self.row = {'name':'RUN','company':'Demo','mode':'ERPNext',
                    'input_json':'{"warehouses":["FG","Stores"]}',
                    'snapshot_json':'{"company":"Demo","warehouses":["FG","Stores"]}'}
        self.frappe = types.SimpleNamespace(DoesNotExistError=LookupError, PermissionError=PermissionError,
            session=types.SimpleNamespace(user='planner'),
            has_permission=Mock(side_effect=lambda dt, **kw: kw.get('doc') != 'Stores'),
            db=types.SimpleNamespace(get_value=Mock(return_value='Demo'), sql=Mock(), escape=Mock(side_effect=lambda v:"'"+v+"'")),
            share=types.SimpleNamespace(get_shared=Mock(return_value=[])))

    def test_mixed_scope_is_denied_and_authorized_scope_is_accepted(self):
        with patch.object(mrp_access,'frappe',self.frappe), patch.object(mrp_access,'get_user_permissions',return_value={}):
            self.assertFalse(mrp_access._scope_allowed(self.row,'planner'))
            self.frappe.has_permission.side_effect=lambda *a, **kw: True
            self.assertTrue(mrp_access._scope_allowed(self.row,'planner'))

    def test_malformed_or_ambiguous_scope_fails_closed(self):
        with patch.object(mrp_access,'frappe',self.frappe), patch.object(mrp_access,'get_user_permissions',return_value={}):
            for value in ('not json','[]','{"warehouses": "FG"}','{}'):
                row=dict(self.row,input_json=value,snapshot_json='{}')
                self.assertFalse(mrp_access._scope_allowed(row,'planner'))

    def test_shared_rows_cannot_bypass_query_filter(self):
        self.frappe.share.get_shared.return_value=['RUN']
        with patch.object(mrp_access,'frappe',self.frappe), self.assertRaises(PermissionError):
            mrp_access.query_conditions('planner')
        self.frappe.db.sql.assert_not_called()

    def test_permission_hook_raises_instead_of_allowing_share_fallback(self):
        with patch.object(mrp_access,'frappe',self.frappe), patch.object(mrp_access,'get_user_permissions',return_value={}):
            with self.assertRaises(PermissionError): mrp_access.has_permission(self.row,user='planner')

    def test_nested_warehouse_is_checked_even_if_top_level_is_allowed(self):
        with patch.object(mrp_access,'frappe',self.frappe), patch.object(mrp_access,'get_user_permissions',return_value={}):
            for nested in ('{"warehouses":["FG"],"mts":{"fg_warehouse":"Stores"}}',
                           '{"company":"Demo","warehouses":["FG"],"bin_snapshot":[{"warehouse":"Stores"}]}'):
                row = dict(self.row, input_json='{"warehouses":["FG"]}', snapshot_json=nested)
                self.assertFalse(mrp_access._scope_allowed(row,'planner'))

    def test_raw_mts_receipts_require_permissions_in_both_stored_payloads(self):
        safe_snapshot = '{"company":"Demo","warehouses":["FG"],"mts":{}}'
        with patch.object(mrp_access, 'frappe', self.frappe), \
             patch.object(mrp_access, 'get_user_permissions', return_value={}):
            for field, evidence in (
                ('snapshot_json', '{"company":"Demo","warehouses":["FG"],"mts":{},'
                 '"purchase_reconciliation":[{"orders":[{"purchase_order":"PO","receipts":'
                 '[{"receipt":"PR","ledger":"private-sle"}]}]}]}'),
                ('result_json', '{"mts":{"items":[{"input":{"commitments":'
                 '[{"deliveries":[{"ledger":"private-sle","delivery_note":"DN"}]}]}}]}}'),
            ):
                with self.subTest(field=field):
                    row = dict(self.row, input_json='{"warehouses":["FG"]}', snapshot_json=safe_snapshot)
                    row[field] = evidence
                    self.frappe.has_permission.side_effect = lambda dt, **_kw: dt != 'Stock Ledger Entry'
                    self.assertFalse(mrp_access._scope_allowed(row, 'planner'))
                    self.frappe.db.sql.return_value = [row]
                    self.assertEqual(mrp_access.query_conditions('planner'), '1=0')
                    self.frappe.has_permission.side_effect = lambda *_a, **_kw: True
                    self.assertTrue(mrp_access._scope_allowed(row, 'planner'))

    def test_restricted_linked_plan_fails_closed(self):
        row = dict(self.row, mode='Linked Plan', input_json='{"warehouses":["FG"]}',
                   snapshot_json='{"company":"Demo","warehouses":["FG"]}')
        with patch.object(mrp_access,'frappe',self.frappe), patch.object(mrp_access,'get_user_permissions',return_value={'Warehouse':[{}]}):
            self.assertFalse(mrp_access._scope_allowed(row,'planner'))

    def test_hidden_review_link_is_excluded_from_document_and_list(self):
        with patch.object(mrp_access, 'frappe', self.frappe), patch.object(mrp_access, 'get_user_permissions', return_value={}):
            self.frappe.has_permission.side_effect = lambda dt, **kw: kw.get('doc') != 'secret'
            for value in ('{"0":{"draft":"secret"}}', '{"0":{"history":[{"doctype":"Material Request","name":"secret"}]}}'):
                row = dict(self.row, review_json=value)
                self.frappe.db.sql.return_value = [row]
                with self.assertRaises(PermissionError):
                    mrp_access.has_permission(row)
                self.assertEqual(mrp_access.query_conditions(), '1=0')
                self.assertIn('review_json', self.frappe.db.sql.call_args.args[0])
