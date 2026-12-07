"""Guarded acceptance checks for the separately authorized isolated fixtures.

LED_PLANNING_UAT_CASE points to a private fixture expectation JSON file
outside the repository. It contains scopes and expected values, not credentials.
This harness does not create or repair fixture records.
"""
import json
import os
from pathlib import Path
from unittest import SkipTest, TestCase

import frappe

from led_planning.adapters.planning_dashboard import get_view


class PlanningExperienceSiteTests(TestCase):
    @classmethod
    def setUpClass(cls):
        if getattr(frappe.local, "site", None) != "feature01-test.localhost":
            raise RuntimeError("Feature 02 runtime tests require the authorized isolated site.")
        identity = frappe.db.sql("SELECT DATABASE(), CURRENT_USER(), @@skip_networking")[0]
        if tuple(identity) != ("led_feature01_test", "led_feature01_test@localhost", 1):
            raise RuntimeError("Unexpected isolated test database identity.")
        case_path = os.environ.get("LED_PLANNING_UAT_CASE")
        if not case_path:
            raise SkipTest("The approved isolated fixture expectations were not configured.")
        cls.case = json.loads(Path(case_path).read_text())
        cls.actor = frappe.session.user

    def read(self, persona, section, scope, page=1, page_size=50):
        frappe.set_user(self.case["users"][persona])
        try:
            return get_view(section, scope, page, page_size)
        finally:
            frappe.set_user(self.actor)

    def test_eight_projections_and_record_links(self):
        expected = self.case["expected"]
        self.assertEqual(set(expected), {
            "forecast_drafts", "approved_forecasts", "demand_outlook", "material_shortages",
            "uncovered", "claim_attention", "native_requests", "run_choices",
        })
        for section, entry in expected.items():
            with self.subTest(section=section):
                result = self.read(entry["persona"], section, entry["scope"])
                for field, value in entry["expected"].items():
                    self.assertEqual(result.get(field), value)
                if "rows" in entry:
                    self.assertEqual(len(result["rows"]), len(entry["rows"]))
                    for row, match in zip(result["rows"], entry["rows"]):
                        self.assertEqual({field: row.get(field) for field in match}, match)
        for entry in self.case["record_links"]:
            with self.subTest(scope_type=sorted(entry["scope"])):
                result = self.read(entry["persona"], "record_links", entry["scope"])
                self.assertEqual([row["name"] for row in result["rows"]], entry["names"])
                for row in result["rows"]:
                    actual = frappe.db.get_value("Material Request", row["name"], ["status", "docstatus"], as_dict=True)
                    self.assertEqual((row["status"], row["docstatus"]), (actual.status, actual.docstatus))

    def test_hidden_scope_or_native_links_are_not_disclosed(self):
        self.assertTrue(self.case["denied"], "Configure restricted persona cases.")
        for entry in self.case["denied"]:
            with self.subTest(section=entry["section"]):
                result = self.read(entry["persona"], entry["section"], entry["scope"])
                if entry.get("unavailable"):
                    self.assertEqual((result["state"], result["count"], result["rows"]), ("unavailable", None, []))
                serialized = json.dumps(result, default=str)
                for forbidden in entry["forbidden_values"]:
                    self.assertNotIn(forbidden, serialized)

    def test_repeat_reads_preserve_snapshot_and_native_state(self):
        entry = self.case["repeat"]
        run, request = entry["scope"]["run_id"], entry["request"]
        run_fields = ["snapshot_json", "result_json", "review_json", "status", "modified"]
        native_fields = ["status", "docstatus", "modified"]
        before_run = frappe.db.get_value("LED MRP Run", run, run_fields)
        before_native = frappe.db.get_value("Material Request", request, native_fields)
        self.assertIsNotNone(before_run)
        self.assertIsNotNone(before_native)
        for _ in range(3):
            result = self.read(entry["persona"], "native_requests", entry["scope"])
            self.assertEqual(next(row["status"] for row in result["rows"] if row["name"] == request), before_native[0])
        self.assertEqual(frappe.db.get_value("LED MRP Run", run, run_fields), before_run)
        self.assertEqual(frappe.db.get_value("Material Request", request, native_fields), before_native)
