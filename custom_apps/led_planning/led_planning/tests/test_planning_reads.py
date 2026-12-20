"""Reuse of proven reads: one calculation, one user, one connection, positive answers only."""
import types
import unittest
from unittest.mock import Mock, patch

from led_planning.services import feature01_access, mrp_access, mts_access, planning_reads, release_sources


class PlanningReadsTests(unittest.TestCase):
    def setUp(self):
        self.local = types.SimpleNamespace(session=types.SimpleNamespace(user="planner"), db=object(),
                                           _led_material_erpnext_scope=("C", ("W",)))
        self.granted = {("Sales Order", "SO-1"), ("Item", "LED"), ("Company", "C")}
        self.ask = Mock(side_effect=lambda doctype, *a, doc=None, **k: (doctype, doc) in self.granted)
        self.frappe = types.SimpleNamespace(local=self.local, session=self.local.session, has_permission=self.ask,
            PermissionError=PermissionError, DoesNotExistError=LookupError, get_roles=lambda *a: ["LED Production Planner"],
            throw=Mock(side_effect=lambda message, error=ValueError, *a: (_ for _ in ()).throw(error(message))))
        for module in (planning_reads, mts_access, mrp_access, feature01_access):
            patcher = patch.object(module, "frappe", self.frappe)
            patcher.start()
            self.addCleanup(patcher.stop)

    def read(self):
        mts_access.require_source_read("Sales Order", "SO-1")

    def test_one_calculation_asks_once_across_the_three_guards(self):
        with planning_reads.planning_reads():
            self.read()
            self.read()
            feature01_access.require_read("Sales Order", "SO-1")
            self.assertTrue(mrp_access._scope_reference_readable("Sales Order", "SO-1", "planner"))
        self.assertEqual(self.ask.call_count, 1)

    def test_outside_a_calculation_every_read_is_asked(self):
        self.read()
        self.read()
        self.assertEqual(self.ask.call_count, 2)

    def test_the_next_calculation_sees_a_revoked_permission(self):
        with planning_reads.planning_reads():
            self.read()
        self.granted.clear()
        with planning_reads.planning_reads(), self.assertRaises(PermissionError):
            self.read()

    def test_a_refusal_is_never_stored(self):
        with planning_reads.planning_reads():
            for _ in range(2):
                with self.assertRaises(PermissionError):
                    mts_access.require_source_read("Sales Order", "SO-2")
                with self.assertRaises(PermissionError):
                    feature01_access.require_read("Sales Order", "SO-2")
                self.assertFalse(mrp_access._scope_reference_readable("Sales Order", "SO-2", "planner"))
        self.assertEqual(self.ask.call_count, 6)

    def test_another_user_or_connection_gets_no_reuse(self):
        with planning_reads.planning_reads():
            self.read()
            self.assertIsNone(planning_reads.proven("someone"))
            self.local.session.user = "other"
            self.assertIsNone(planning_reads.proven())
            self.read()
            self.local.session.user, self.local.db = "planner", object()
            self.assertIsNone(planning_reads.proven())
            self.read()
        self.assertEqual(self.ask.call_count, 3)

    def test_the_release_boundary_keeps_its_own_rules(self):
        with patch.object(release_sources, "current", return_value=object()), planning_reads.planning_reads():
            self.assertIsNone(planning_reads.proven())
        with planning_reads.planning_reads(), patch.object(release_sources, "current", return_value=object()):
            self.assertIsNone(planning_reads.proven())

    def test_an_error_ends_the_reuse(self):
        with self.assertRaises(RuntimeError), planning_reads.planning_reads():
            raise RuntimeError
        self.assertIsNone(planning_reads.proven())

    def test_the_order_check_is_kept_per_company(self):
        order = types.SimpleNamespace(company="C", items=[])
        self.frappe.get_doc = Mock(return_value=order)
        order.copy_with_fieldlevel_read_permissions = lambda: order
        fields = ["company", "customer", "transaction_date", "delivery_date", "status", "stock_qty", "item_code", "warehouse", "uom", "qty"]
        self.granted.add(("Company", "D"))
        with patch.object(feature01_access, "get_permitted_fields", return_value=fields), planning_reads.planning_reads():
            feature01_access.check_scope("C", ["LED"], orders=["SO-1"])
            feature01_access.check_scope("C", ["LED"], orders=["SO-1"])
            self.assertEqual(self.frappe.get_doc.call_count, 1)
            with self.assertRaises(PermissionError):
                feature01_access.check_scope("D", ["LED"], orders=["SO-1"])

    def test_one_access_decision_reuses_reads_and_the_next_decision_asks_again(self):
        run = {"company": "C", "mode": "ERPNext", "input_json": '{"warehouses": ["W"], "forecast_version": "FC"}',
               "snapshot_json": '{"warehouses": ["W"], "forecast_version": "FC", "source_documents": [["Sales Order", "SO-1"], ["Sales Order", "SO-1"]]}'}
        self.granted |= {("Warehouse", "W"), ("LED Forecast Version", "FC")}
        self.frappe.db = types.SimpleNamespace(get_value=lambda *a: "C")
        self.local.session.user = "planner"
        with patch.object(mrp_access, "get_user_permissions", return_value={}):
            self.assertTrue(mrp_access.has_permission(run))
            asked = [(c.args[0], c.kwargs["doc"]) for c in self.ask.call_args_list]
            self.assertEqual((asked.count(("LED Forecast Version", "FC")), asked.count(("Sales Order", "SO-1"))), (1, 1))
            self.assertIsNone(planning_reads.proven())
            self.granted.discard(("Sales Order", "SO-1"))
            with self.assertRaises(PermissionError):
                mrp_access.has_permission(run)


if __name__ == "__main__":
    unittest.main()
