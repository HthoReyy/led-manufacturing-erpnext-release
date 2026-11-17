import types
import unittest
from unittest.mock import Mock, patch

from led_planning.led_planning.doctype.led_mrp_run import led_mrp_run as module


class ReadableDraftReuseTests(unittest.TestCase):
    def setUp(self):
        self.run = types.SimpleNamespace(company='Demo')
        self.rec = {'item': 'LED', 'action': 'Manufacture', 'date': '2026-11-18',
                    'demand_id': 'MTS:FG:LED', 'qty': '10'}
        self.claim = types.SimpleNamespace(company='Demo', item_code='LED', warehouse='FG',
            action='Manufacture', requirement_date='2026-11-18', demand_id='MTS:FG:LED', covered_qty=10)
        row = types.SimpleNamespace(uom='Nos', stock_uom='Nos', conversion_factor=1, stock_qty=10, qty=10)
        self.native = types.SimpleNamespace(docstatus=0, items=[row], check_permission=Mock())
        self.frappe = types.SimpleNamespace(PermissionError=PermissionError,
            db=types.SimpleNamespace(sql=Mock(return_value=[types.SimpleNamespace(name='CLAIM')]),
                                     get_value=Mock(return_value='Nos')),
            get_doc=Mock(side_effect=lambda doctype, *a, **k: self.claim if doctype == 'LED Replenishment Claim' else self.native),
            throw=Mock(side_effect=lambda message, *args: (_ for _ in ()).throw(PermissionError(message))))

    def invoke(self):
        with patch.object(module, 'frappe', self.frappe), \
             patch('led_planning.services.replenishment._lock_obligation') as lock, \
             patch('led_planning.services.replenishment._native_is_live', return_value=True):
            result = module._reuse_readable_draft(self.run, self.rec, {'draft': 'MR'}, 'FG')
            self.assertEqual(lock.call_count, 2)
            return result

    def test_reuses_only_existing_readable_draft(self):
        result = self.invoke()
        self.assertEqual((result['name'], result['existing']), ('MR', True))
        self.native.check_permission.assert_called_once_with('read')

    def test_mismatch_or_insufficient_coverage_is_rejected(self):
        for field, value in [('company', 'Other'), ('warehouse', 'Other'), ('item_code', 'Other'),
                             ('demand_id', 'Other'), ('covered_qty', 9)]:
            with self.subTest(field=field):
                old = getattr(self.claim, field)
                setattr(self.claim, field, value)
                with self.assertRaises(PermissionError): self.invoke()
                setattr(self.claim, field, old)

    def test_unreadable_or_submitted_draft_is_rejected(self):
        self.native.check_permission.side_effect = PermissionError('denied')
        with self.assertRaises(PermissionError): self.invoke()
        self.native.check_permission.side_effect = None
        self.native.docstatus = 1
        with self.assertRaises(PermissionError): self.invoke()

    def test_missing_or_ambiguous_claim_is_rejected(self):
        self.frappe.db.sql.return_value = []
        with self.assertRaises(PermissionError): self.invoke()

    def test_changed_uom_is_rejected(self):
        self.native.items[0].uom = 'Box'
        with self.assertRaises(PermissionError): self.invoke()

    def test_review_denies_if_any_snapshot_warehouse_is_inaccessible(self):
        run = types.SimpleNamespace(check_permission=Mock(), is_new=Mock(return_value=False),
            flags=types.SimpleNamespace(for_update=False), reload=Mock(), status='Calculated',
            mode='ERPNext', is_invalid=0, title='Demo', company='Demo',
            snapshot_json='{"warehouses":["FG","restricted"]}', result_json='{}')

        def permission(doctype, **kwargs):
            if doctype == 'Warehouse' and kwargs.get('doc') == 'restricted':
                raise PermissionError('warehouse denied')
            return True

        fake = types.SimpleNamespace(only_for=Mock(), has_permission=Mock(side_effect=permission))
        with patch.object(module, 'frappe', fake), self.assertRaises(PermissionError):
            module.LEDMRPRun._locked_recommendation(run, 0)
