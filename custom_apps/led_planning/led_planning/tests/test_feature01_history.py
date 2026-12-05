"""In-memory service tests for coverage and native lifecycle failure propagation."""
from contextlib import nullcontext
from datetime import date
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from led_planning.adapters import historical_demand as history
from led_planning.engine.historical_dataset import START, VERSION, digest
from led_planning.services import historical_dataset as importer


class HistoryTests(unittest.TestCase):
    def test_certified_zero_is_not_inferred_from_missing_evidence(self):
        day = str(START)
        item_scope = {"A": {"warehouse": "FG", "uom": "Nos"}}
        zero = digest({"A": "0"})
        evidence = SimpleNamespace(dataset=VERSION, demand_date=day, sales_order=None,
                                   historical_order_id=None, order_payload_sha256=None,
                                   actual_day_sha256=zero, expected_day_sha256=zero,
                                   manifest_leaf_sha256="leaf")
        dataset = SimpleNamespace(name=VERSION, company="C", start_date=day, authorized_cutoff=day,
                                  verified_through=day, import_generation=1, manifest_sha256="manifest",
                                  certified_prefix_sha256=digest([None, "leaf", zero, None]))
        with patch.object(history, "frappe") as frappe, patch.object(history, "check_scope"), \
                patch.object(history, "identity", return_value={"scope": item_scope}):
            frappe.get_doc.side_effect = [dataset, evidence]
            frappe.db.exists.return_value = True
            def throw(message):
                raise ValueError(message)

            frappe.throw.side_effect = throw
            result = history.read("C", ["A"], date(2024, 1, 28), VERSION, "evaluation")
            self.assertEqual(result["rows"], [{"item_code": "A", "demand_date": day, "quantity": "0"}])
            self.assertEqual(result["coverage_end"], day)
            self.assertEqual(result["scope"]["orders"], [])
            frappe.get_doc.side_effect = [dataset]
            frappe.db.exists.return_value = False
            with self.assertRaisesRegex(ValueError, "INCOMPLETE_HISTORY"):
                history.read("C", ["A"], date(2024, 1, 28), VERSION, "evaluation")

    def test_native_submit_and_close_failures_propagate(self):
        day = str(START)
        scope = {"A": {"warehouse": "FG", "uom": "Nos", "rate": "2"}}
        planned = {"order_type": "Sales", "currency": "VND", "selling_price_list": "Standard Selling",
                   "items": [{"item_code": "A", "warehouse": "FG", "uom": "Nos", "qty": "1",
                              "rate": "2", "delivery_date": day}]}
        dataset = SimpleNamespace(name=VERSION, company="C", synthetic_customer="S")
        for method, expected in (("submit", ["insert", "submit"]), ("update_status", ["insert", "submit", "update_status"])):
            with self.subTest(method=method), patch.object(importer, "frappe") as frappe, \
                    patch.object(importer, "intent") as intent, patch.object(importer, "no_links"), \
                    patch.object(importer, "assert_closed") as reconcile:
                intent.side_effect = lambda *args: nullcontext()
                order = Mock(reserve_stock=0)
                frappe.get_doc.return_value = order
                getattr(order, method).side_effect = ValueError("native fault")
                with self.assertRaisesRegex(ValueError, "native fault"):
                    importer.create_order(dataset, day, "stable", planned, scope)
                self.assertEqual([call[0] for call in order.method_calls if call[0] in
                                  ("insert", "submit", "update_status")], expected)
                reconcile.assert_not_called()


class OwnerPolicyTests(unittest.TestCase):
    def test_owner_reference_requires_matching_private_policy_not_caller_assertions(self):
        import copy
        import json
        policy = {"operation": "cutoff", "site": "test.invalid", "identity": {"dataset_version": VERSION},
                  "maintainers": ["maintainer"], "owner": "owner-decision", "revision": "v1",
                  "recovery_reference": "isolated-restore", "execution_authorization": "test-only"}
        environment = SimpleNamespace(session=SimpleNamespace(user="maintainer"),
            local=SimpleNamespace(site="test.invalid"), get_site_path=lambda *args: "/unused/private-policy")
        def deny():
            raise PermissionError("denied")
        with patch.object(importer, "frappe", environment), patch.object(importer, "maintainer", return_value=True), \
                patch.object(importer, "deny", side_effect=deny), patch.object(importer.Path, "read_text") as read:
            read.return_value = json.dumps({"decisions": {"approved": policy}})
            self.assertEqual(importer.approval("cutoff", VERSION, "approved"), policy)
            with self.assertRaises(PermissionError):
                importer.approval("cutoff", VERSION, "caller-invented-owner-reference")
            for changed in ({"revoked": True}, {"site": "main.invalid"}, {"operation": "register"},
                            {"maintainers": ["someone-else"]}, {"owner": ""}, {"revision": ""},
                            {"recovery_reference": ""}, {"execution_authorization": ""},
                            {"identity": {"dataset_version": "forged"}}):
                with self.subTest(changed=changed):
                    read.return_value = json.dumps({"decisions": {"approved": {**copy.deepcopy(policy), **changed}}})
                    with self.assertRaises(PermissionError):
                        importer.approval("cutoff", VERSION, "approved")
            for malformed in ("{", "{}", "null"):
                read.return_value = malformed
                with self.assertRaises(PermissionError):
                    importer.approval("cutoff", VERSION, "approved")
            read.side_effect = FileNotFoundError
            with self.assertRaises(PermissionError):
                importer.approval("cutoff", VERSION, "approved")

    def test_owner_identity_and_manifest_root_cannot_be_replaced(self):
        dataset = SimpleNamespace(manifest_sha256="manifest", manifest_merkle_root="root")
        decision = {"identity": {"company": "C"}, "manifest_sha256": "manifest", "manifest_merkle_root": "root"}
        with patch.object(importer, "identity", return_value={"company": "C"}), \
                patch.object(importer, "deny", side_effect=PermissionError("denied")):
            importer.match_policy(dataset, decision)
            for change in ({"identity": {"company": "Other"}}, {"manifest_sha256": "forged"},
                           {"manifest_merkle_root": "forged"}):
                with self.subTest(change=change), self.assertRaises(PermissionError):
                    importer.match_policy(dataset, {**decision, **change})


class HistoricalMembershipTests(unittest.TestCase):
    @staticmethod
    def record(**values):
        result = SimpleNamespace(**values)
        result.get = lambda key: getattr(result, key, None)
        return result

    def fixtures(self):
        import json
        scope = {"A": {"warehouse": "FG", "uom": "Nos", "rate": "1"}}
        dataset = self.record(name=VERSION, dataset_version=VERSION, company="C", synthetic_customer="S",
            start_date=str(START), end_date="2027-06-30", verified_through=str(START),
            authorized_cutoff=str(START), scope_json=json.dumps(scope))
        line = self.record(item_code="A", warehouse="FG", uom="Nos", qty=1, stock_qty=1,
            conversion_factor=1, rate=1, delivery_date=str(START), delivered_qty=0,
            returned_qty=0, billed_amt=0, reserve_stock=0)
        order = self.record(name="SO", company="C", customer="S", transaction_date=str(START),
            delivery_date=str(START), custom_led_demand_dataset_ref=VERSION,
            custom_led_historical_order_id="stable", reserve_stock=0, docstatus=1, status="Closed",
            currency="VND", selling_price_list="Standard Selling", order_type="Sales", items=[line])
        evidence = self.record(name="evidence", dataset=VERSION, sales_order="SO", demand_date=str(START),
            historical_order_id="stable", expected_day_sha256=digest({"A": "1"}),
            actual_day_sha256=digest({"A": "1"}), order_payload_sha256=digest(importer.order_payload(order)))
        return dataset, order, evidence

    def test_evidence_members_survive_filters_and_invalid_members_block_shared_planners(self):
        from led_planning.adapters import material_planning, mts
        from led_planning.engine.explosion import PlanningError

        # MM imports this same reader; exercise both actual call bindings.
        self.assertIs(material_planning._sales_commitments, mts._sales_commitments)
        for mutation in ("none", "missing", "company", "item", "warehouse", "marker", "stable", "cancel", "reopen", "rename"):
            with self.subTest(mutation=mutation):
                dataset, order, evidence = self.fixtures()
                if mutation == "company": order.company = "Other"
                elif mutation == "item": order.items[0].item_code = "Other"
                elif mutation == "warehouse": order.items[0].warehouse = "Other"
                elif mutation == "marker": order.custom_led_demand_dataset_ref = None
                elif mutation == "stable": order.custom_led_historical_order_id = None
                elif mutation == "cancel": order.docstatus = 2
                elif mutation == "reopen": order.status = "To Deliver and Bill"
                elif mutation == "rename": order.name = "renamed"

                def inventory(doctype, **kwargs):
                    # No current candidate matches. Evidence must still find the old member.
                    if doctype == "Sales Order": return []
                    if doctype == history.DATASET: return [dataset]
                    if doctype == history.EVIDENCE: return [evidence]
                    self.fail("Unexpected inventory query")

                def document(doctype, name):
                    return {"Sales Order": order, history.DATASET: dataset, history.EVIDENCE: evidence}[doctype]

                with patch.object(history, "frappe") as env, patch.object(importer, "frappe") as native, \
                        patch.object(history, "check_scope") as authorize, patch.object(history, "require_read"), \
                        patch.object(importer, "has_reserved_stock", return_value=False):
                    env.get_all.side_effect = inventory
                    env.get_doc.side_effect = document
                    env.db.table_exists.return_value = True
                    env.db.exists.return_value = mutation != "missing"
                    env.ValidationError = ValueError
                    native.db.exists.return_value = False
                    native.db.count.return_value = 1
                    native.throw.side_effect = lambda message: (_ for _ in ()).throw(ValueError(message))
                    if mutation == "none":
                        self.assertEqual(history.review_commitments("C", "A", "FG"), {"SO"})
                        authorize.assert_called_once_with("C", ["A"], ["FG"], ["SO"])
                    else:
                        for build in (mts._sales_commitments, material_planning._sales_commitments):
                            with self.assertRaisesRegex(PlanningError, "Needs Review"):
                                build("C", "A", "FG", str(START))

    def test_unknown_markers_and_unreadable_members_never_grant_an_exception(self):
        import json
        from led_planning.engine.explosion import PlanningError
        with patch.object(history, "frappe") as env, patch.object(history, "check_scope") as authorize:
            env.db.table_exists.return_value = True
            env.get_all.side_effect = [["forged"], ["forged"], []]
            with self.assertRaisesRegex(PlanningError, "Needs Review"):
                history.review_commitments("C", "A", "FG")
            authorize.assert_called_once_with("C", ["A"], ["FG"], ["forged"])
            env.get_all.side_effect = [["forged"], ["forged"], []]
            authorize.side_effect = PermissionError("source denied")
            with self.assertRaisesRegex(PermissionError, "source denied"):
                history.review_commitments("C", "A", "FG")

    def test_import_preflight_rejects_reservation_and_autocommit_settings(self):
        dataset = self.record(dataset_version=VERSION, cutoff_authorization_ref="approved",
            start_date=str(START), authorized_cutoff=str(START))
        decision = {"maximum_cutoff": str(START)}
        for autocommit, reserve in ((True, False), (False, True)):
            with self.subTest(autocommit=autocommit, reserve=reserve), patch.object(importer, "frappe") as env, \
                    patch.object(importer, "approval", return_value=decision), patch.object(importer, "match_policy"):
                env.db.auto_commit_on_many_writes = autocommit
                env.db.get_single_value.return_value = reserve
                env.throw.side_effect = lambda message: (_ for _ in ()).throw(ValueError(message))
                with self.assertRaisesRegex(ValueError, "UNSAFE_STOCK_OR_TRANSACTION_SETTINGS"):
                    importer.preflight(dataset, str(START), "approved")
                env.get_doc.assert_not_called()
