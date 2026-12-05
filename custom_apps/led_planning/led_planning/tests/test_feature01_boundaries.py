"""Mocked controller and service boundary checks without a Frappe site."""
from base64 import urlsafe_b64encode
from types import SimpleNamespace
import json
import unittest
from unittest.mock import patch

from led_planning.engine.historical_dataset import canonical, digest
from led_planning.led_planning.doctype.led_forecast_version.led_forecast_version import LEDForecastVersion
from led_planning.services import feature01_access as access
from led_planning.services import forecast_version as versions


class Rejected(ValueError):
    pass


def reject(message, *args):
    raise Rejected(message)


class ForecastBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.env = SimpleNamespace(local=SimpleNamespace(site="test.invalid"),
                                   session=SimpleNamespace(user="planner"),
                                   conf={"encryption_key": "test-only-key"},
                                   PermissionError=Rejected, throw=reject)
        patches = [patch.object(module, "frappe", self.env) for module in (access, versions)]
        for setup in patches:
            setup.start()
            self.addCleanup(setup.stop)

    def test_preview_binds_actor_site_and_claims(self):
        claims = {"site": "test.invalid", "actor": "planner", "intent": "same-review"}
        mac = versions.mac("preview", claims, self.env.conf["encryption_key"])
        token = urlsafe_b64encode(canonical(claims)).decode() + "." + mac
        self.assertEqual(versions.token_claims(token), claims)
        with self.assertRaisesRegex(Rejected, "INVALID_PREVIEW"):
            versions.token_claims(token.replace(mac, "0" * 64))
        self.env.session.user = "other-planner"
        with self.assertRaisesRegex(Rejected, "INVALID_PREVIEW"):
            versions.token_claims(token)

    def test_legacy_seal_is_bound_to_original_name_and_rows(self):
        doc = SimpleNamespace(name="existing", provenance_json=None, preview_id=None, forecast_json="[]")
        doc.get = lambda key: getattr(doc, key, None)
        doc.legacy_seal = versions.mac("legacy", versions.legacy_claim(doc), self.env.conf["encryption_key"])
        self.assertTrue(versions.valid_legacy(doc))
        doc.name = "copy"
        self.assertFalse(versions.valid_legacy(doc))
        doc.name = "existing"
        doc.forecast_json = "[{}]"
        self.assertFalse(versions.valid_legacy(doc))

    def test_durable_provenance_detects_content_change(self):
        doc = SimpleNamespace(name="v1", preview_id="review", legacy_seal=None, forecast_json="[]",
                              provenance_json=json.dumps({"schema": 1, "output_digest": digest([])}))
        doc.get = lambda key: getattr(doc, key, None)
        versions.seal_draft(doc)
        self.assertEqual(versions.verified_provenance(doc)["schema"], 1)
        doc.forecast_json = "[{}]"
        with self.assertRaisesRegex(Rejected, "INVALID_PROVENANCE"):
            versions.verified_provenance(doc)

    def test_native_creation_requires_exact_scoped_intent(self):
        record = {"status": "Draft"}
        with self.assertRaises(Rejected):
            LEDForecastVersion.before_insert(record)
        with access.intent("save_forecast", record, record):
            LEDForecastVersion.before_insert(record)
            with self.assertRaises(Rejected):
                LEDForecastVersion.before_insert(dict(record))
            record["status"] = "Approved"
            with self.assertRaises(Rejected):
                LEDForecastVersion.before_insert(record)
        record["status"] = "Draft"
        with self.assertRaises(Rejected):
            LEDForecastVersion.before_insert(record)

    def test_projection_uses_latest_common_origin_and_full_coverage(self):
        from datetime import date, timedelta
        from led_planning.engine.historical_dataset import days

        origin = date(2026, 11, 30)
        rows = [{"item_code": item, "demand_date": str(day), "quantity": "1"}
                for item in ("A", "B") for day in days(origin - timedelta(days=55), origin)]
        history = {"coverage_end": str(origin), "rows": rows, "prefix_sha256": "prefix",
                   "manifest_sha256": "manifest"}
        with patch.object(versions.historical_demand, "read", return_value=history):
            scope, _, projection = versions.projection_for(
                "Company", ["A", "B"], "2027-01-01", "2027-01-31", "weekday_mean", {}, None
            )
            self.assertEqual(scope["origin"], str(origin))
            self.assertEqual(len(projection["rows"]), 124)
            self.assertEqual(min(row["forecast_date"] for row in projection["rows"]), "2026-12-01")
            for first, end in [("2026-11-30", "2027-01-31"), ("2026-12-01", "2027-12-02")]:
                with self.assertRaisesRegex(Rejected, "INVALID_SCOPE"):
                    versions.projection_for("Company", ["A", "B"], first, end, "weekday_mean", {}, None)

    def test_exact_reference_horizon_uses_full_coverage(self):
        from datetime import date, timedelta
        from led_planning.engine.historical_dataset import days

        origin = date(2026, 11, 30)
        rows = [{"item_code": "A", "demand_date": str(day), "quantity": "1"}
                for day in days(origin - timedelta(days=55), origin)]
        history = {"coverage_end": str(origin), "rows": rows, "prefix_sha256": "prefix",
                   "manifest_sha256": "manifest", "prefixes": {str(origin): "prefix"}}
        provenance = {"company": "C", "items": ["A"], "dataset": versions.DATASET_ID,
                      "settings": {}, "algorithm": versions.ALGORITHM, "methods": ["weekday_mean"],
                      "observed_through": str(origin), "history_prefix": "prefix", "horizon": 28}
        self.env.get_doc = lambda *_: SimpleNamespace(result_json=json.dumps({"summary": {"provenance": provenance}}))
        with patch.object(versions.historical_demand, "read", return_value=history), \
                patch.object(versions, "require_read") as authorize:
            for horizon in (28, 31, 90):
                provenance["horizon"] = horizon
                first = str(origin + timedelta(days=10))
                last = str(origin + timedelta(days=horizon))
                scope, _, _ = versions.projection_for("C", ["A"], first, last, "weekday_mean", {}, "E1")
                self.assertEqual(scope["horizon"], horizon)
                self.assertEqual(scope["evaluation"], "E1")
            for horizon in (1, 27, 29, 32, 89, 91, 366):
                authorize.reset_mock()
                last = str(origin + timedelta(days=horizon))
                with self.assertRaisesRegex(Rejected, "INCOMPATIBLE_EVALUATION"):
                    versions.projection_for("C", ["A"], "2026-12-01", last, "weekday_mean", {}, "E1")
                authorize.assert_not_called()
                scope, _, _ = versions.projection_for("C", ["A"], "2026-12-01", last, "weekday_mean", {}, None)
                self.assertEqual(versions.choices(scope, history), [])
            provenance["horizon"] = 31
            with self.assertRaisesRegex(Rejected, "INCOMPATIBLE_EVALUATION"):
                versions.projection_for("C", ["A"], "2026-12-01", "2026-12-28", "weekday_mean", {}, "E1")

    def test_native_scope_does_not_check_reference_and_api_masks_it(self):
        from cryptography.fernet import Fernet

        self.env.conf["encryption_key"] = Fernet.generate_key().decode()
        empty = versions.seal_evaluation(None)
        secret = "LED-EVAL-RESTRICTED"
        encrypted = versions.seal_evaluation(secret)
        self.assertEqual(len(empty), len(encrypted))
        self.assertNotIn(secret, encrypted)
        scope = {"company": "C", "items": ["A"]}
        data = {"scope": scope, "evaluation_reference": encrypted}
        doc = SimpleNamespace(doctype=access.VERSION, name="V", related_evaluation=None,
                              provenance_json=json.dumps(data))
        self.assertEqual(access.scope_for(doc, "planner"), scope)
        with patch.object(versions, "require_read"), patch.object(versions, "verified_provenance", return_value=data):
            self.env.has_permission = lambda *a, **kw: False
            self.assertIsNone(versions.visible_evaluation(doc))
            self.env.has_permission = lambda *a, **kw: True
            self.assertEqual(versions.visible_evaluation(doc), secret)
        doc.related_evaluation = secret
        with self.assertRaises(Rejected):
            access.scope_for(doc, "planner")


class BootstrapBoundaryTests(unittest.TestCase):
    def test_role_prerequisite_is_additive_idempotent_and_preserves_site_settings(self):
        from copy import deepcopy
        from unittest.mock import Mock, call
        from led_planning.tools import rbac

        existing = {role: {"doctype": "Role", "role_name": role, "disabled": 0, "desk_access": 1}
                    for role in list(rbac.ROLES.values())[:4]}
        # Do not turn a deliberately disabled role back on, or edit unrelated roles.
        existing[rbac.ROLES["SA"]]["disabled"] = 1
        existing["Site-owned Role"] = {"disabled": 1, "desk_access": 0}
        original = deepcopy(existing)
        created = []
        environment = Mock()
        environment.db.exists.side_effect = lambda doctype, name: name in existing

        def document(values):
            self.assertEqual(set(values), {"doctype", "role_name", "desk_access"})
            self.assertEqual(values["doctype"], "Role")
            def insert():
                self.assertNotIn(values["role_name"], existing)
                existing[values["role_name"]] = values.copy()
                created.append(values.copy())
            return SimpleNamespace(insert=insert)

        environment.get_doc.side_effect = document
        with patch.object(rbac, "frappe", environment):
            self.assertEqual(rbac.create_missing_roles(), 6)
            self.assertEqual(rbac.create_missing_roles(), 0)
        self.assertEqual({name: existing[name] for name in original}, original)
        self.assertEqual({d["role_name"] for d in created}, set(rbac.ROLES.values()) - original.keys())
        self.assertEqual(environment.db.method_calls,
                         [call.exists("Role", role)
                          for _ in range(2) for role in rbac.ROLES.values()])


class SourceScopeBoundaryTests(unittest.TestCase):
    def test_scope_checks_company_selected_items_and_every_parent_order_line(self):
        parent_fields = {"company", "customer", "transaction_date", "delivery_date", "status"}
        child_fields = {"stock_qty", "item_code", "warehouse", "uom", "qty", "delivery_date"}
        lines = [SimpleNamespace(item_code=item, warehouse="FG", stock_qty=1) for item in ("A", "B")]
        for line in lines:
            line.get = lambda key, row=line: getattr(row, key, None)
        order = SimpleNamespace(company="C", items=lines)
        order.copy_with_fieldlevel_read_permissions = lambda: order
        env = SimpleNamespace(session=SimpleNamespace(user="planner"), PermissionError=Rejected,
                              DoesNotExistError=LookupError, throw=reject,
                              get_doc=lambda *_: order)
        allowed = lambda doctype, action, doc, user=None: True
        with patch.object(access, "frappe", env), patch.object(access, "get_permitted_fields",
                side_effect=lambda doctype, **kw: parent_fields if doctype == "Sales Order" else child_fields):
            env.has_permission = allowed
            access.check_scope("C", ["A"], ["FG"], ["SO"])
            for denied in (("Company", "C"), ("Item", "A"), ("Item", "B"),
                           ("Warehouse", "FG"), ("Sales Order", "SO")):
                with self.subTest(denied=denied):
                    env.has_permission = lambda doctype, action, doc, user=None: (doctype, doc) != denied
                    with self.assertRaisesRegex(Rejected, "permission denied"):
                        access.check_scope("C", ["A"], ["FG"], ["SO"])
            env.has_permission = allowed
            order.company = "Other Company"
            with self.assertRaisesRegex(Rejected, "permission denied"):
                access.check_scope("C", ["A"], ["FG"], ["SO"])
            order.company = "C"
            child_fields.remove("stock_qty")
            with self.assertRaisesRegex(Rejected, "permission denied"):
                access.check_scope("C", ["A"], ["FG"], ["SO"])

    def test_service_intent_is_actor_bound_and_cleared_on_failure(self):
        env = SimpleNamespace(session=SimpleNamespace(user="planner"))
        doc = {"status": "Draft", "flags": {"save_forecast": True}, "owner": "Administrator"}
        with patch.object(access, "frappe", env):
            self.assertFalse(access.permitted("save_forecast", doc))
            with self.assertRaisesRegex(ValueError, "abort"):
                with access.intent("save_forecast", doc, {"status": "Draft"}):
                    self.assertTrue(access.permitted("save_forecast", doc))
                    env.session.user = "manager"
                    self.assertFalse(access.permitted("save_forecast", doc))
                    raise ValueError("abort")
            env.session.user = "planner"
            self.assertFalse(access.permitted("save_forecast", doc))

    def test_marker_assignment_replacement_and_clearing_require_private_intent(self):
        env = SimpleNamespace(session=SimpleNamespace(user="sales"), PermissionError=Rejected, throw=reject)
        previous = {"custom_led_demand_dataset_ref": "D", "custom_led_historical_order_id": "ID"}
        with patch.object(access, "frappe", env):
            for field in previous:
                for value in (None, "forged"):
                    with self.subTest(field=field, value=value):
                        doc = SimpleNamespace(**{**previous, field: value}, flags={"historical_order": True})
                        doc.get = lambda key: getattr(doc, key, None)
                        doc.get_doc_before_save = lambda: previous
                        with self.assertRaisesRegex(Rejected, "permission denied"):
                            access.marker_guard(doc)
                doc = SimpleNamespace(**{field: "forged"})
                doc.get = lambda key: getattr(doc, key, None)
                doc.get_doc_before_save = lambda: None
                with self.assertRaisesRegex(Rejected, "permission denied"):
                    access.marker_guard(doc)


class EvaluationFailureTests(unittest.TestCase):
    def test_calculation_and_persistence_errors_do_not_return_completed_results(self):
        from datetime import date, timedelta
        from unittest.mock import Mock
        from led_planning.services import forecast_evaluation as evaluations
        from led_planning.engine.historical_dataset import START, days
        first = START + timedelta(days=7)
        end = first + timedelta(days=27)
        history = {"rows": [{"item_code": "A", "demand_date": str(day), "quantity": "1"}
                            for day in days(START, end)], "manifest_sha256": "manifest",
                   "coverage_end": str(end), "prefix_sha256": "prefix", "scope": {},
                   "stock_uom_by_item": {"A": "Nos"}}
        env = SimpleNamespace(parse_json=lambda value: json.loads(value) if isinstance(value, str) else value,
                              has_permission=lambda *a: True, db=SimpleNamespace(get_value=lambda *a: None))
        args = ("C", ["A"], str(first), str(end), 28, ["weekday_mean"], None, "D")
        with patch.object(evaluations, "frappe", env), patch.object(evaluations, "role"), \
                patch.object(evaluations.historical_demand, "read", return_value=history), \
                patch.object(evaluations, "insert") as persist:
            with patch.object(evaluations, "evaluate", side_effect=ValueError("calculation fault")):
                with self.assertRaisesRegex(ValueError, "calculation fault"):
                    evaluations.run(*args)
                persist.assert_not_called()
            persist.side_effect = ValueError("persistence fault")
            with self.assertRaisesRegex(ValueError, "persistence fault"):
                evaluations.run(*args)
            persist.assert_called_once()

    def test_new_provenance_and_source_revocation_gate_consumption(self):
        env = SimpleNamespace(local=SimpleNamespace(site="test.invalid"), session=SimpleNamespace(user="reader"),
            conf={"encryption_key": "test-only-key"}, PermissionError=Rejected, throw=reject)
        doc = SimpleNamespace(name="new-version", preview_id="review", legacy_seal=None,
            company="C", dataset="D", forecast_origin="2026-01-01", forecast_json="[]")
        doc.get = lambda key: getattr(doc, key, None)
        data = {"schema": 1, "items": ["A"], "prefix": "prefix", "output_digest": digest([])}
        doc.provenance_json = json.dumps(data)
        with patch.object(versions, "frappe", env), patch.object(versions, "require_read"), \
                patch.object(versions.historical_demand, "read") as read:
            versions.seal_draft(doc)
            read.return_value = {"prefix_sha256": "prefix", "coverage_end": doc.forecast_origin}
            self.assertEqual(versions.check_existing_source(doc)["items"], ["A"])
            read.return_value = {"prefix_sha256": "changed", "coverage_end": doc.forecast_origin}
            with self.assertRaisesRegex(Rejected, "DRIFT_DETECTED"):
                versions.check_existing_source(doc)
            read.side_effect = Rejected("permission denied")
            with self.assertRaisesRegex(Rejected, "permission denied"):
                versions.check_existing_source(doc)
            read.reset_mock()
            doc.provenance_json = "{}"
            with self.assertRaisesRegex(Rejected, "INVALID_PROVENANCE"):
                versions.check_existing_source(doc)
            read.assert_not_called()
