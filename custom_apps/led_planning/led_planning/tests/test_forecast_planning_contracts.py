"""Exercise Version decisions, dates and compatibility without a site."""
from base64 import urlsafe_b64encode
from datetime import date, timedelta
from decimal import Decimal
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from cryptography.fernet import Fernet

from led_planning.adapters import forecast
from led_planning.engine import forecast_explorer, material_planning, mts_time_phased
from led_planning.engine.explosion import PlanningError
from led_planning.engine.historical_dataset import canonical, days, digest
from led_planning.services import forecast_version as versions
from led_planning.tests.test_feature01_boundaries import Rejected, reject


class VersionWorkflow(unittest.TestCase):
    def setUp(self):
        self.origin = date(2026, 12, 1)
        self.today = date(2026, 12, 17)
        self.now = 1000
        self.can_read_evaluation = True
        self.saved = None
        self.key = Fernet.generate_key().decode()
        self.settings = {"delta": 0.05, "review_days": 7, "lead_days": 7}
        self.history = {
            "coverage_end": str(self.origin), "prefix_sha256": "prefix", "manifest_sha256": "manifest",
            "authorized_cutoff": str(self.origin), "scope": {"company": "C", "items": ["A"]},
            "stock_uom_by_item": {"A": "Nos"}, "prefixes": {"2026-11-01": "earlier"},
            "rows": [{"item_code": "A", "demand_date": str(day), "quantity": "2.125"}
                     for day in days(self.origin - timedelta(days=55), self.origin)],
        }
        self.evidence = {
            "company": "C", "items": ["A"], "dataset": versions.DATASET_ID, "algorithm": versions.ALGORITHM,
            "settings": self.settings, "methods": ["weekday_mean", "seasonal_naive"],
            "lead_profiles": [[31, 4]], "horizon": 34, "observed_through": "2026-11-01",
            "history_prefix": "earlier", "start": "2026-10-01", "end": "2026-11-01",
        }
        self.result = {"policy": versions.RECOMMENDATION_POLICY, "digest": "a" * 64, "items": {"A": {
            "status": "recommended", "winner": "weekday_mean", "metric": "wape", "score": "1",
            "rmse": "0.5", "bias": "-0.3", "common_periods": 2, "pairs": 8, "tie_break": None,
        }}}
        env = SimpleNamespace(
            flags=SimpleNamespace(mute_messages=False),
            local=SimpleNamespace(site="feature004.invalid"), session=SimpleNamespace(user="planner"),
            conf={"encryption_key": self.key}, get_list=lambda *a, **k: ["E1"], get_doc=self.get_doc,
            db=SimpleNamespace(get_value=lambda *a, **k: self.saved.name if self.saved else None),
            has_permission=self.permission, utils=SimpleNamespace(nowdate=lambda: str(self.today)),
            _=str, throw=reject, PermissionError=Rejected, ValidationError=Rejected, DoesNotExistError=LookupError,
        )
        for context in (
            patch.object(versions, "frappe", env), patch.object(versions, "role"),
            patch.object(versions, "require_read", self.require_read),
            patch.object(versions, "intent"), patch.object(versions, "settings_for", lambda settings: settings or self.settings),
            patch.object(versions, "selection", lambda items, _: sorted(items)),
            patch.object(versions.historical_demand, "read", return_value=self.history),
            patch.object(versions.forecast_evaluation, "recommendation_for", lambda doc: self.result),
            patch.object(versions.time, "time", lambda: self.now),
        ):
            context.start()
            self.addCleanup(context.stop)

    def permission(self, doctype, *args, **kwargs):
        return doctype != versions.EVALUATION or self.can_read_evaluation

    def require_read(self, doctype, name):
        if not self.permission(doctype):
            raise Rejected("PERMISSION_DENIED")

    def get_doc(self, doctype, name=None, **kwargs):
        if isinstance(doctype, dict):
            doc = SimpleNamespace(name="F1", legacy_seal=None, **doctype)
            doc.get = lambda key: getattr(doc, key, None)

            def insert():
                versions.seal_draft(doc)
                versions.verified_provenance(doc)
                self.saved = doc

            doc.insert = insert
            return doc
        if doctype == versions.EVALUATION:
            return SimpleNamespace(name=name, result_json=canonical({"summary": {"provenance": self.evidence}}).decode())
        if doctype == versions.VERSION:
            return self.saved
        return SimpleNamespace()

    def preview(self, **kwargs):
        return versions.preview("C", ["A"], "2027-01-01", "2027-01-04", "weekday_mean", **kwargs)

    def signed(self, claims):
        return urlsafe_b64encode(canonical(claims)).decode() + "." + versions.mac("preview", claims, self.key)

    def test_recommended_save_retry_and_permission_revocation(self):
        result = self.preview(optional_evaluation="E1", selection_mode="recommended")
        token = result["preview_token"]
        self.assertEqual(result["requested_days"], 4)
        self.assertEqual(result["summaries"]["A"], {"total": "8.500", "average": "2.125"})
        self.assertEqual((result["coverage_start"], len(result["rows"])), ("2026-12-02", 34))
        self.assertEqual(result["decision"]["summary"]["A"]["winner"], "weekday_mean")
        self.can_read_evaluation = False
        with self.assertRaisesRegex(Rejected, "PERMISSION_DENIED"):
            versions.save(token)
        self.assertIsNone(self.saved)
        self.can_read_evaluation = True
        self.assertFalse(versions.save(token)["reused"])
        self.assertEqual(versions.visible_decision(self.saved)["status"], "available")
        self.assertNotIn('"summary"', self.saved.provenance_json)
        self.now = 10000
        self.today = date(2027, 1, 4)
        self.assertTrue(versions.save(token)["reused"])
        self.can_read_evaluation = False
        self.assertEqual(versions.visible_decision(self.saved), {"status": "unavailable", "method": "weekday_mean"})
        self.assertEqual(versions.check_existing_source(self.saved)["method"], "weekday_mean")
        with self.assertRaisesRegex(Rejected, "PERMISSION_DENIED"):
            versions.save(token)

    def test_choice_discovery_suppresses_expected_rejections_only(self):
        env = versions.frappe
        messages = []

        def throw(message, *args):
            if not env.flags.mute_messages:
                messages.append(message)
            raise Rejected(message)

        env.throw = throw
        self.evidence["lead_profiles"] = [[31, 5]]
        preview = self.preview()
        self.assertEqual(preview["compatible_evaluations"], [])
        self.assertEqual(messages, [])
        self.assertFalse(env.flags.mute_messages)
        with self.assertRaisesRegex(Rejected, "INCOMPATIBLE_EVALUATION"):
            self.preview(optional_evaluation="E1")
        self.assertEqual(messages, ["INCOMPATIBLE_EVALUATION"])

    def test_hidden_decision_permission_check_emits_no_desk_message(self):
        preview = self.preview(optional_evaluation="E1", selection_mode="recommended")
        versions.save(preview["preview_token"])
        messages = []
        env = versions.frappe

        def permission(doctype, *args, **kwargs):
            if doctype != versions.EVALUATION:
                return True
            if not env.flags.mute_messages:
                messages.append("Permission denied to this evaluation")
            raise Rejected("PERMISSION_DENIED")

        env.has_permission = permission
        self.assertEqual(versions.visible_decision(self.saved), {"status": "unavailable", "method": "weekday_mean"})
        self.assertIsNone(versions.visible_evaluation(self.saved))
        self.assertEqual(messages, [])
        self.assertFalse(env.flags.mute_messages)

    def test_manual_without_evidence_and_changed_selection(self):
        manual = self.preview()
        self.assertEqual(manual["decision"], {"mode": "manual", "evaluation": None, "summary": None})
        token = self.preview(optional_evaluation="E1", selection_mode="recommended")["preview_token"]
        self.result["digest"] = "b" * 64
        with self.assertRaisesRegex(Rejected, "STALE_PREVIEW"):
            versions.save(token)
        with self.assertRaisesRegex(Rejected, "NO_APPLICABLE_RECOMMENDATION"):
            self.preview(selection_mode="recommended")
        self.evidence["items"] = ["A", "B"]
        with self.assertRaisesRegex(Rejected, "INCOMPATIBLE_EVALUATION"):
            self.preview(optional_evaluation="E1")
        versions.save(manual["preview_token"])
        self.assertEqual(versions.visible_decision(self.saved), {"status": "unavailable", "method": "weekday_mean"})

    def test_exact_evidence_compatibility_checks_scope_profile_and_certification(self):
        mismatches = (
            ("company", "Other"), ("items", ["A", "B"]), ("dataset", "Other"),
            ("settings", self.settings | {"delta": 0.1}), ("methods", ["seasonal_naive"]),
            ("algorithm", "old"), ("observed_through", "2027-01-01"),
            ("history_prefix", "changed"), ("lead_profiles", [[30, 4]]),
            ("lead_profiles", [[31, 5]]), ("lead_profiles", [[31, 4], [31, 5]]),
        )
        for key, value in mismatches:
            with self.subTest(key=key, value=value):
                previous = self.evidence[key]
                self.evidence[key] = value
                try:
                    with self.assertRaisesRegex(Rejected, "INCOMPATIBLE_EVALUATION"):
                        self.preview(optional_evaluation="E1", selection_mode="recommended")
                    self.assertEqual(self.preview()["decision"]["mode"], "manual")
                finally:
                    self.evidence[key] = previous

    def test_legacy_first_save_cannot_bypass_rollover_and_exact_retry(self):
        claims = versions.token_claims(self.preview()["preview_token"])
        del claims["selection"]
        token = self.signed(claims)
        self.today = date(2027, 1, 1)
        with self.assertRaisesRegex(Rejected, "current business date"):
            versions.save(token)
        self.assertIsNone(self.saved)
        self.today = date(2026, 12, 17)
        self.assertFalse(versions.save(token)["reused"])
        self.assertEqual(versions.decode_decision(versions.verified_provenance(self.saved)), (None, None))
        self.today = date(2027, 1, 1)
        self.now = 10000
        self.assertTrue(versions.save(token)["reused"])

    def test_expiry_and_tampering(self):
        token = self.preview()["preview_token"]
        payload, signature = token.split(".")
        with self.assertRaisesRegex(Rejected, "INVALID_PREVIEW"):
            versions.save(payload + "." + ("0" if signature[0] != "0" else "1") + signature[1:])
        self.now = 1900
        with self.assertRaisesRegex(Rejected, "STALE_PREVIEW"):
            versions.save(token)
        self.assertIsNone(self.saved)
        with self.assertRaisesRegex(Rejected, "INVALID_SELECTION"):
            self.preview(selection_mode="from-browser-score")

    def test_envelope_capacity_equal_lengths_and_authenticated_format(self):
        scope = {"method": "weekday_mean", "items": ["𐀀" * 139 + str(i) for i in range(3)]}
        row = {k: self.result["items"]["A"][k] for k in versions.SUMMARY_FIELDS}
        row.update(score="123.123456789012345678901234567890", rmse="1E+120", bias="-1E+120")
        recommended = {"mode": "recommended", "evaluation": "𐀀" * 140, "policy": versions.RECOMMENDATION_POLICY,
                       "recommendation_digest": "c" * 64, "summary": {item: row for item in scope["items"]}}
        manual = self.preview()["decision"] | {"policy": None, "recommendation_digest": None}
        cipher = versions.evaluation_cipher()
        first = cipher.encrypt(versions.decision_bytes(recommended, scope)).decode()
        second = cipher.encrypt(versions.decision_bytes(manual, scope)).decode()
        self.assertEqual(len(first), len(second))
        self.assertEqual(len(first), 5560)
        self.assertEqual(versions.decode_decision({**scope, "evaluation_reference": first})[1], recommended)
        legacy = versions.seal_evaluation("E1")
        self.assertEqual(versions.decode_decision({"evaluation_reference": legacy}), ("E1", None))
        malformed = cipher.encrypt(b'{"format":3}'.ljust(4096, b"\0")).decode()
        for ciphertext in (first[:10] + "!" + first[11:], malformed):
            doc = SimpleNamespace(name="F1", legacy_seal=None, preview_id="intent", forecast_json="[]",
                                  provenance_json=canonical({**scope, "evaluation_reference": ciphertext,
                                                             "schema": 1, "output_digest": digest([])}).decode())
            doc.get = lambda k: getattr(doc, k, None)
            versions.seal_draft(doc)
            with self.assertRaisesRegex(Rejected, "INVALID_PROVENANCE"):
                versions.verified_provenance(doc)

    def test_compact_signed_claim_fits_for_three_maximum_length_items(self):
        items = ["𐀀" * 139 + str(index) for index in range(3)]
        company = "𐀀" * 140
        evaluation = "𐀀" * 140
        self.result["items"] = {item: self.result["items"]["A"] for item in items}
        scope = {"schema": 1, "algorithm": versions.ALGORITHM, "company": company,
                 "items": items, "origin": str(self.origin), "from": "2027-01-01", "to": "2027-01-04",
                 "settings": self.settings, "method": "weekday_mean", "dataset": versions.DATASET_ID,
                 "horizon": 34, "prefix": "a" * 64, "manifest_sha256": "b" * 64,
                 "output_digest": "c" * 64, "evaluation": evaluation}
        history = {"stock_uom_by_item": dict.fromkeys(items, "Nos")}
        projection = {"rows": [], "metadata": {"calibration": {}}}
        with (patch.object(versions, "projection_for", return_value=(scope, history, projection)),
              patch.object(versions, "choices", return_value=[])):
            preview = versions.preview(company, items, scope["from"], scope["to"], scope["method"],
                                       optional_evaluation=evaluation, selection_mode="recommended")
        token = preview["preview_token"]
        claims = versions.token_claims(token)
        self.assertLessEqual(len(token), versions.PREVIEW_TOKEN_LIMIT)
        self.assertNotIn("summary", claims["selection"])
        self.assertEqual(set(preview["decision"]["summary"]), set(items))

    def test_dates_leap_year_maximum_and_month_equivalence(self):
        origin = date(2027, 3, 1)
        self.today = origin
        for first, last in ((date(2028, 2, 29), date(2028, 2, 29)), (date(2027, 12, 29), date(2028, 1, 5)),
                            (origin + timedelta(days=1), origin + timedelta(days=366))):
            versions.check_operational_dates(origin, first, last)
        for first, last in ((origin, origin), (origin + timedelta(days=2), origin + timedelta(days=1)),
                            (origin + timedelta(days=1), origin + timedelta(days=367))):
            with self.assertRaises(Rejected):
                versions.check_operational_dates(origin, first, last)
        for first in ("20280229", "2027-02-30", None):
            with self.assertRaises(Rejected):
                versions.preview_dates(first, "2028-02-29", None)
        with self.assertRaisesRegex(Rejected, "origin is after"):
            versions.check_operational_dates(origin + timedelta(days=1), origin + timedelta(days=2),
                                             origin + timedelta(days=3))
        for month, target_days in (("2027-01", 31), ("2027-02", 28), ("2027-04", 30), ("2028-02", 29)):
            with self.subTest(month=month):
                first, last = versions.month_bounds(month)
                origin = first - timedelta(days=20)
                self.today = origin + timedelta(days=1)
                self.history.update(coverage_end=str(origin), rows=[
                    {"item_code": "A", "demand_date": str(day), "quantity": "2.125"}
                    for day in days(origin - timedelta(days=55), origin)])
                by_month = versions.preview("C", ["A"], None, None, "weekday_mean", forecast_month=month)
                by_dates = versions.preview("C", ["A"], str(first), str(last), "weekday_mean")
                self.assertEqual(by_month["requested_days"], target_days)
                self.assertEqual((by_month["rows"], by_month["summaries"]), (by_dates["rows"], by_dates["summaries"]))

    def test_reconciled_preview_keeps_origin_aligned_blocks_for_arbitrary_dates(self):
        self.history["rows"] = [{"item_code": "A", "demand_date": str(day), "quantity": "2.125"}
                                for day in days(self.origin - timedelta(days=307), self.origin)]
        narrow = versions.preview("C", ["A"], "2027-02-03", "2027-03-04", "ols")
        broad = versions.preview("C", ["A"], "2026-12-18", "2027-03-04", "ols")
        self.assertEqual(narrow["rows"], broad["rows"])
        self.assertEqual(narrow["requested_days"], 30)
        self.assertEqual(len(narrow["rows"]), 93)
        self.assertEqual(list(dict.fromkeys(row["block_origin"] for row in narrow["rows"])),
                         [str(self.origin + timedelta(days=offset)) for offset in (0, 28, 56, 84)])
        self.assertTrue(all(row["method"] == "ols" for row in narrow["rows"]))
        self.assertLess(Decimal(narrow["summaries"]["A"]["total"]), Decimal(broad["summaries"]["A"]["total"]))

    def test_bridge_rows_stay_available_to_downstream_consumers(self):
        preview = self.preview()
        versions.save(preview["preview_token"])
        self.saved.status = "Approved"
        self.saved.check_permission = lambda *_: None
        full = forecast_explorer.read_daily(self.saved.forecast_json, self.origin, 34)
        requested = forecast_explorer.aggregate(full, [{"item_code": "A", "stock_uom": "Nos"}],
                                                date(2027, 1, 1), date(2027, 1, 4), "Daily")
        self.assertEqual(Decimal(requested["summaries"][0]["total"]), Decimal("8.500"))
        mm, evidence = material_planning.dated_demands(full, {}, {"A": 0}, self.saved.name,
                                                      self.today, date(2027, 1, 4))
        self.assertEqual(evidence[0]["date"], str(self.today))
        self.assertEqual(sum(Decimal(row["qty"]) for row in mm), 41)
        with patch.object(forecast, "frappe", SimpleNamespace(get_doc=lambda *_: self.saved)):
            with self.assertRaisesRegex(PlanningError, "explicit drop_past_targets"):
                forecast.demands_from_version(self.saved.name, "C", self.today)
            demand, meta = forecast.demands_from_version(self.saved.name, "C", self.today,
                                                         stale_policy="drop_past_targets")
        self.assertEqual((len(demand), meta["coverage_start"]), (19, str(self.today)))
        mts = {"as_of_date": str(self.today), "protection_end": "2026-12-24",
               "required_receipt_date": "2026-12-24", "forecasts": [
                   {"date": str(day), "origin": str(self.origin), "qty": qty, "version": self.saved.name}
                   for day, qty in full["A"].items()]}
        self.assertEqual(len(mts_time_phased.calculate(mts)["buckets"]), 8)
        one_day = dict(mts, forecasts=mts["forecasts"][:1])
        with self.assertRaisesRegex(PlanningError, "every protection-period day"):
            mts_time_phased.calculate(one_day)

    def test_provenance_field_and_core_compatibility(self):
        directory = Path(versions.__file__).resolve().parents[1] / "led_planning/doctype"
        fields = json.loads((directory / "led_forecast_version/led_forecast_version.json").read_text())["fields"]
        types = {field["fieldname"]: field["fieldtype"] for field in fields}
        self.assertEqual(types["provenance_json"], "Code")
        self.assertNotIn("selection", types)
        self.assertNotIn("evaluation_reference", versions.CORE)
        self.assertEqual(versions.ALGORITHM, "operational-forecast-v2")
