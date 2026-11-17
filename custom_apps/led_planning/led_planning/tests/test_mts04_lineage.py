import unittest
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock, patch
from led_planning.adapters.mts_lineage import unconverted_quantity
from led_planning.engine.explosion import PlanningError
from led_planning.services import replenishment


class SubmittedRequestTests(unittest.TestCase):
    def test_partial_conversion_is_coverage_not_receipt(self):
        self.assertEqual(unconverted_quantity(20, 5, [{'qty':5}]), Decimal(15))

    def test_unexplained_or_excess_conversion_is_rejected(self):
        for ordered, orders in [(5, []), (20, [{'qty':21}]), (-1, [])]:
            with self.assertRaises(PlanningError): unconverted_quantity(20, ordered, orders)

    def test_submitted_request_is_not_returned_as_draft(self):
        fake = SimpleNamespace(db=SimpleNamespace(get_value=Mock(return_value=1)),
            get_doc=Mock(return_value=SimpleNamespace(docstatus=1)),
            throw=Mock(side_effect=PlanningError('submitted request requires review')))
        claim=SimpleNamespace(native_doctype='Material Request',native_name='MR-1')
        with patch.object(replenishment,'frappe',fake):
            with self.assertRaises(PlanningError): replenishment._native_is_live(claim)
