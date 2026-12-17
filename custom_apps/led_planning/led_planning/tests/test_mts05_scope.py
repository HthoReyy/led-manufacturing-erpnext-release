import unittest
from types import SimpleNamespace
from unittest.mock import Mock,patch
from led_planning.services import replenishment
from led_planning.services.replenishment import allocation_scope,base_identity


class AllocationScopeTests(unittest.TestCase):
    def test_scope_is_shared_across_dates_but_separate_for_warehouses(self):
        rec={'action':'Manufacture','item':'FG','date':'2026-11-12','demand_id':'A'}
        first=base_identity('C',rec,'W1')
        later=base_identity('C',{**rec,'date':'2026-11-20'},'W1')
        self.assertNotEqual(first,later)
        self.assertEqual(allocation_scope('C','FG','W1'),allocation_scope('C','FG','W1'))
        self.assertNotEqual(allocation_scope('C','FG','W1'),allocation_scope('C','FG','W2'))

    def test_writer_acquires_scope_before_obligation(self):
        run=SimpleNamespace(company='C',name='RUN-1',review_json='{}',check_permission=Mock())
        rec={'action':'Manufacture','item':'FG','date':'2026-11-12','demand_id':'A','qty':'5'}
        fake_claim=SimpleNamespace(insert=Mock())
        fake=SimpleNamespace(db=SimpleNamespace(sql=Mock(return_value=[])),get_doc=Mock(return_value=fake_claim),
                             only_for=Mock(),has_permission=Mock(return_value=True))
        locks=[]
        with patch('led_planning.services.release_sources.require_creation'),patch.object(replenishment,'frappe',fake),patch.object(replenishment,'_lock_obligation',side_effect=locks.append):
            result=replenishment.claim_existing_or_create(run,rec,0,'W1')
        self.assertEqual(locks,[allocation_scope('C','FG','W1'),base_identity('C',rec,'W1')])
        self.assertEqual(str(result[1]),'5')
        run.check_permission.assert_called_once_with('write')
        fake_claim.insert.assert_called_once_with(ignore_permissions=True)
