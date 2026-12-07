"""Site-free projection, authorization and bounded-read checks."""
from datetime import date, datetime
from decimal import Decimal
import json
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

import frappe

from led_planning.adapters import planning_dashboard as api
from led_planning.services import mrp_access
from led_planning.services import planning_dashboard as dash


class Record(frappe._dict):
    def copy_with_fieldlevel_read_permissions(self):
        return self.get("visible", self)


def mm_snapshot():
    return {"purpose": dash.MM_PURPOSE, "company": "C", "as_of_date": "2026-12-05", "warehouses": ["W"],
            "material_planning": {"from_date": "2026-12-05", "to_date": "2026-12-12",
                                  "purchase_warehouse": "W", "due_soon_days": 7},
            "demands": [{"id": "D1", "date": "2026-12-10", "item": "FG", "source": "forecast"}],
            "boms": {"Component": None}, "policies": {"Component": {"stock_uom": "Nos", "lead_days": 1,
                                                                  "quantity_precision": 0}},
            "purchase_requests": [], "purchase_blockers": {}}


def rec_result(qty="6"):
    row = {"id": "1", "demand_id": "D1", "item": "Component", "gross_qty": "7", "allocated_qty": "1",
           "net_qty": qty, "date": "2026-12-10", "release_date": "2026-12-09",
           "allocations": [{"source": "Opening stock", "qty": "1"}], "late_supply": []}
    rec = {"action": "Purchase", "item": "Component", "qty": qty, "date": row["date"],
           "release_date": row["release_date"], "demand_id": "D1", "requirement_ids": ["1"]}
    return {"requirements": [row], "shortages": [row], "recommendations": [rec],
            "purchase_coverage": {"0": {"outstanding_qty": "4", "requests": []}}}


def run_doc(name="RUN-1", snapshot=None, result=None, review=None):
    return Record(name=name, company="C", status="Calculated", is_invalid=0, mode="ERPNext",
                  as_of_date="2026-12-05", creation="2026-12-05 11:30:00", horizon_days=7, input_json="{}",
                  snapshot_json=json.dumps(snapshot or mm_snapshot()), result_json=json.dumps(result or rec_result()),
                  review_json=json.dumps(review or {}))


def mr_doc(name="MR-1", status="Draft", docstatus=0):
    row = Record(item_code="Component", warehouse="W", schedule_date="2026-12-10", stock_qty=4, stock_uom="Nos")
    return Record(name=name, company="C", material_request_type="Purchase", schedule_date="2026-12-10",
                  status=status, docstatus=docstatus, items=[row])


class DashboardProjectionTests(TestCase):
    def test_scope_parses_exact_warehouses_and_dates(self):
        scope = dash.Scope.parse({"company": "C", "workflow": "MM", "warehouses": ["W3", "W1", "W3"],
                                  "window": {"start": "2026-12-01", "end": "2026-12-05"}})
        self.assertEqual(scope.warehouses, ("W1", "W3"))
        self.assertTrue(scope.contains("2026-12-05"))
        for update in [{"warehouses": "W"}, {"window": {"start": "2026-12-01"}},
                       {"window": {"start": "2026-12-31", "end": "2026-12-01"}}, {"action": "create"}]:
            with self.assertRaises(ValueError):
                dash.Scope.parse({"company": "C", **update})

    def test_shortage_dedup_and_mm_saved_coverage(self):
        result = rec_result()
        result["shortages"] += result["shortages"]
        ref, snapshot, result = dash.run_context(run_doc(result=result))
        scope = dash.Scope.parse({"company": "C", "workflow": "MM", "warehouses": ["W"],
                                  "window": {"start": "2026-12-09", "end": "2026-12-11"}})
        self.assertEqual(ref["creation"], "2026-12-05 11:30:00")
        shortages = dash.snapshot_rows(ref, snapshot, result, scope, "material_shortages")
        self.assertEqual([(row["net_qty"], row["uom"], row["name"]) for row in shortages], [("6", "Nos", "RUN-1")])
        uncovered = dash.snapshot_rows(ref, snapshot, result, scope, "uncovered")
        self.assertEqual([(row["outstanding_qty"], row["uom"]) for row in uncovered], [("4", "Nos")])

    def test_saved_mts_coverage_and_legacy_unavailable(self):
        recommendation = rec_result()["recommendations"][0]
        complete = {"purchase_reconciliation": [], "mts": {"items": []}}
        self.assertEqual(dash.mt_outstanding(complete, {}, 0, recommendation), Decimal("6"))
        self.assertEqual(dash.mt_outstanding(complete, rec_result(), 0, recommendation), Decimal("4"))
        with self.assertRaises(dash.Unavailable):
            dash.mt_outstanding({}, {}, 0, recommendation)
        with self.assertRaises(dash.Unavailable):
            dash.mt_outstanding({**complete, "mm_purchase_requests": [{}]}, {}, 0, recommendation)

    def test_series_does_not_merge_quantities_and_distinguishes_zero(self):
        actual = {date(2026, 12, 1): Decimal("0"), date(2026, 12, 2): Decimal("2.005")}
        forecast = {date(2026, 12, 2): Decimal("9.002"), date(2026, 12, 3): Decimal("1")}
        window = ("2026-12-01", "2026-12-04")
        days = dash.outlook_series(actual, forecast, "Component", "kg", window, "Day")
        self.assertEqual([(row["actual"], row["forecast"]) for row in days],
                         [("0", None), ("2.005", "9.002"), (None, "1"), (None, None)])
        week = dash.outlook_series(actual, forecast, "Component", "kg", window, "Week")
        self.assertEqual((week[0]["actual"], week[0]["forecast"], week[0]["actual_coverage"]),
                         ("2.005", "10.002", "Partial"))

    def test_large_outlook_and_candidate_reads_are_bounded(self):
        with self.assertRaises(dash.Unavailable):
            dash.outlook_range(("2024-01-01", "2025-02-01"), "Day")
        self.assertEqual(dash.outlook_range(("2024-01-01", "2025-02-01"), "Month")[2], "Monthly")
        with patch.object(dash.frappe, "session", SimpleNamespace(user="planner"), create=True):
            reader = dash.DashboardReader(dash.Scope("C"), 1, 25)
            with patch.object(dash.frappe, "get_all", return_value=[str(i) for i in range(201)]) as query:
                with self.assertRaises(dash.Unavailable):
                    reader.names(dash.CLAIM, {"company": "C"})
                self.assertEqual(query.call_args.kwargs["limit_page_length"], 201)
                self.assertEqual(query.call_args.kwargs["pluck"], "name")

    def test_pagination_preserves_complete_count(self):
        self.assertEqual(dash.page_rows([], 1, 5), {"state": "empty", "count": 0, "rows": [], "has_more": False})
        self.assertEqual(dash.page_rows(list(range(60)), 2, 50)["rows"], list(range(50, 60)))


class DashboardReadTests(TestCase):
    def setUp(self):
        session = patch.object(dash.frappe, "session", SimpleNamespace(user="planner"), create=True)
        session.start()
        self.addCleanup(session.stop)

    def reader(self, **kwargs):
        return dash.DashboardReader(dash.Scope("C", **kwargs), 1, 25)

    def test_denied_company_or_one_warehouse_prevents_any_section_read(self):
        reader = self.reader(warehouses=("W", "Restricted warehouse"))
        reader.readable = Mock(return_value=Record(company="C"))
        reader.warehouse_allowed = Mock(side_effect=[True, False])
        reader.native_requests = Mock()
        with self.assertRaises(dash.Unavailable):
            reader.view("native_requests")
        reader.native_requests.assert_not_called()
        reader.readable.return_value = None
        with self.assertRaises(dash.Unavailable):
            reader.view("overview")

    def test_no_share_and_field_mask_are_respected(self):
        reader = self.reader()
        doc = Record(name="Version", forecast_origin="2026-12-05", visible=Record(forecast_origin=None))
        reader.permitted_fields = Mock(return_value={"forecast_origin"})
        with (patch.object(dash.frappe.share, "get_shared", return_value=["Forbidden"]) as share,
              patch.object(dash.frappe, "get_doc", return_value=doc) as get,
              patch.object(dash.frappe, "has_permission", return_value=True) as permission):
            self.assertIsNone(reader.readable(dash.RUN, "RUN-1"))
            self.assertEqual(share.call_args.kwargs["limit"], 1)
            get.assert_not_called()
            self.assertIsNone(reader.readable(dash.VERSION, "Version", ("forecast_origin",)))
            self.assertTrue(permission.call_args.kwargs["ignore_share_permissions"])

    def test_overview_picks_latest_matching_identity_then_detail_keeps_its_date(self):
        reader = self.reader(workflow="MM", warehouses=("W",))
        allowed = (*dash.run_context(run_doc()), run_doc())
        ref = dict(allowed[0], name="OTHER", warehouses=["OTHER"])
        reader.run = Mock(side_effect=[(ref, *allowed[1:]), allowed])
        with (patch.object(dash.frappe, "get_all", return_value=["OTHER", "RUN-1"]) as select,
              patch.object(dash.frappe, "has_permission", return_value=True)):
            self.assertEqual(reader.run_choices(first_only=True)[0][0]["name"], "RUN-1")
            self.assertEqual(select.call_args.kwargs["order_by"], "as_of_date desc, creation desc, name desc")
        detail = self.reader(workflow="MM", warehouses=("W",), run_id="RUN-1", window=("2026-12-10", "2026-12-12"))
        detail.run = Mock(return_value=allowed)
        detail.check_scope = Mock()
        detail.readable = Mock(return_value=Record(stock_uom="Nos"))
        result = detail.view("material_shortages")
        self.assertEqual((result["count"], result["run_reference"]["as_of_date"]), (1, "2026-12-05"))
        detail.run.assert_called_once_with("RUN-1")

    def test_run_link_is_budgeted_before_dashboard_expands_it(self):
        reader = self.reader(workflow="MM", warehouses=("W",))
        snapshot = {**mm_snapshot(), "forecast_version": {"name": "LINKED-FORECAST"}}
        doc = run_doc(snapshot=snapshot)
        reader.reserve(dash.RUN, [f"OTHER-{i}" for i in range(dash.MAX_CANDIDATES - 1)])
        reader.permitted_fields = Mock(return_value=set(dash.RUN_FIELDS) | {"company"})
        reader.warehouse_allowed = Mock(return_value=True)
        with (patch.object(dash.frappe.share, "get_shared", return_value=[]),
              patch.object(dash.frappe, "has_permission", return_value=True),
              patch.object(dash.frappe, "get_doc", return_value=doc) as get):
            with self.assertRaises(dash.Unavailable):
                reader.run(doc.name)
        get.assert_called_once_with(dash.RUN, doc.name)
        self.assertEqual(len(reader.candidates), dash.MAX_CANDIDATES)
        self.assertNotIn((dash.VERSION, "LINKED-FORECAST"), reader.candidates)

    def test_run_authorization_reserves_links_and_does_not_disclose_partial_counts(self):
        snapshot = {**mm_snapshot(), "forecast_version": {"name": "FC"},
                    "source_documents": [["Material Request", "SOURCE-MR"]]}
        doc = run_doc(snapshot=snapshot)
        linked_reads = Mock()

        def permission(doctype, *args, doc=None, user=None, **kwargs):
            if doctype == dash.RUN and isinstance(doc, Record):
                return mrp_access.has_permission(doc, user=user)
            if doc is not None and doctype in (dash.VERSION, dash.REQUEST):
                linked_reads(doctype, doc if isinstance(doc, str) else doc.name)
            return True

        for maximum in (3, 2):
            with (
                self.subTest(maximum=maximum),
                patch.object(dash, "MAX_CANDIDATES", maximum),
                patch.object(dash.frappe.share, "get_shared", return_value=[]),
                patch.object(dash.frappe, "get_doc", side_effect=lambda dt, name:
                             doc if dt == dash.RUN else Record(name=name, company="C")),
                patch.object(dash.frappe, "has_permission", side_effect=permission),
                patch.object(dash.frappe, "get_roles", return_value=[]),
                patch.object(dash.frappe, "db", SimpleNamespace(get_value=lambda *a: "C"), create=True),
                patch.object(mrp_access, "get_user_permissions", return_value={}),
            ):
                reader = self.reader(workflow="MM", warehouses=("W",), run_id=doc.name)
                reader.permitted_fields = Mock(return_value=set(dash.RUN_FIELDS) | {"company"})
                linked_reads.reset_mock()
                result = reader.overview()
                self.assertIsNone(result["count"])
                self.assertIsNone(mrp_access.scope_reference_admission.get())
                if maximum == 3:
                    self.assertEqual(result["run_reference"]["name"], doc.name)
                    self.assertEqual(len(reader.candidates), 3)
                    self.assertIn((dash.REQUEST, "SOURCE-MR"), reader.candidates)
                    self.assertIn((dash.VERSION, "FC"), reader.candidates)
                else:
                    self.assertEqual(result["run_state"], "unavailable")
                    self.assertIsNone(result["run_reference"])
                    linked_reads.assert_called_once_with(dash.VERSION, "FC")

    def test_overview_shares_the_budget_with_links_before_its_single_probe(self):
        reader = self.reader(workflow="MM", warehouses=("W",))
        names = [f"RUN-{i}" for i in range(10)]

        def fetch(*args, limit_start, limit_page_length, **kwargs):
            return names[limit_start:limit_start + limit_page_length]

        def miss(name):
            if name == names[0]:
                reader.reserve(dash.VERSION, ("FC",))
            return None

        reader.run = Mock(side_effect=miss)
        with (patch.object(dash, "MAX_CANDIDATES", 4),
              patch.object(dash, "RUN_CANDIDATE_BATCH", 2),
              patch.object(dash.frappe, "has_permission", return_value=True),
              patch.object(dash.frappe, "get_all", side_effect=fetch) as query):
            with self.assertRaises(dash.Unavailable):
                reader.run_choices(first_only=True)
        self.assertEqual([(c.kwargs["limit_start"], c.kwargs["limit_page_length"])
                          for c in query.call_args_list], [(0, 2), (2, 1), (3, 1)])
        self.assertEqual([c.args[0] for c in reader.run.call_args_list], names[:3])
        self.assertEqual(len(reader.candidates), 4)

    def test_forecast_queues_count_only_authorized_and_relevant_lifecycle(self):
        reader = self.reader()
        forecast_json = json.dumps([{"item_code": "Item", "forecast_date": "2026-12-06",
                                     "forecast_origin": "2026-12-05", "forecast_qty": "1"}])
        doc = Record(company="C", status="Draft", forecast_origin="2026-12-05",
                     planning_horizon=1, forecast_json=forecast_json)
        reader.names = Mock(return_value=["READABLE", "HIDDEN"])
        reader.readable = Mock(side_effect=lambda _, name, fields: doc if name == "READABLE" else None)
        with (patch.object(dash.frappe, "get_roles", return_value=["Manufacturing Manager"]),
              patch.object(dash.frappe, "has_permission", return_value=True)):
            self.assertEqual([row["name"] for row in reader.forecasts(draft=True)], ["READABLE"])
            self.assertEqual(reader.forecasts(), [])
            doc.status = "Approved"
            self.assertEqual([row["name"] for row in reader.forecasts()], ["READABLE"])
        with patch.object(dash.frappe, "get_roles", return_value=["Employee"]):
            with self.assertRaises(dash.Unavailable):
                reader.forecasts(draft=True)

    def test_native_status_refresh_and_dedup_do_not_change_saved_run(self):
        reader = self.reader(run_id="RUN-1")
        run = (*dash.run_context(run_doc()), run_doc())
        native = mr_doc()
        frozen = run[3].result_json
        reader.run = Mock(return_value=run)
        reader.review_links = Mock(return_value=[native, native])
        reader.claims = Mock(return_value=[(Record(), None, native)])
        with patch.object(dash.frappe, "has_permission", return_value=True):
            result = reader.native_requests()
            self.assertEqual((result["count"], result["groups"][0]["status"]), (1, "Draft"))
            native.status, native.docstatus = "Pending", 1
            result = reader.native_requests()
            self.assertEqual((result["count"], result["groups"][0]["status"]), (1, "Pending"))
        self.assertEqual(run[3].result_json, frozen)

    def test_claim_queue_keeps_native_state_and_uses_strict_due_date(self):
        reader = self.reader()
        past = Record(name="C1", item_code="Component", warehouse="W", covered_qty=4,
                      state="Active", requirement_date="2026-12-04")
        same_day = Record(name="C2", item_code="Component", warehouse="W", covered_qty=4,
                          state="Active", requirement_date="2026-12-05")
        reader.claims = Mock(return_value=[(past, {"name": "RUN"}, mr_doc()),
                                         (same_day, {"name": "RUN"}, mr_doc())])
        with (patch.object(dash.frappe, "has_permission", return_value=True),
              patch.object(dash.frappe.utils, "nowdate", return_value="2026-12-05")):
            self.assertEqual([(r["name"], r["reason"], r["request"]["status"]) for r in reader.claim_attention()],
                             [("C1", "Overdue Draft", "Draft")])

    def test_explicit_claim_with_denied_target_never_returns_zero(self):
        reader = self.reader(claim_id="C1")
        reader.claim_link = Mock(return_value=(Record(name="C1"), {"name": "RUN-1"}, None))
        with patch.object(dash.frappe, "has_permission", return_value=False):
            result = reader.native_requests()
        self.assertEqual((result["state"], result["count"], result["rows"]), ("unavailable", None, []))
        self.assertEqual(result["source_run"], "RUN-1")

    def test_native_table_visibility_uses_child_fields_and_scope(self):
        reader = self.reader(warehouses=("W",))
        doc = mr_doc()
        self.assertNotIn("items", dash.MR_FIELDS)
        reader.readable = Mock(return_value=doc)
        reader.permitted_fields = Mock(return_value=dash.MR_ITEM_FIELDS)
        reader.warehouse_allowed = Mock(return_value=True)
        self.assertIs(reader.native("MR-1"), doc)
        doc.visible = Record(items=[Record(**dict(doc["items"][0], stock_qty=None))])
        self.assertIsNone(reader.native("MR-1"))
        doc.visible = doc
        reader.warehouse_allowed.return_value = False
        self.assertIsNone(reader.native("MR-1"))

    def test_outlook_uses_certified_read_and_rejects_mismatched_units(self):
        reader = self.reader(forecast_version="VERSION", item_code="Item", window=("2026-12-05", "2026-12-06"))
        version = Record(name="VERSION", company="C", status="Approved", forecast_origin="2026-12-05", planning_horizon=1,
                         forecast_json=json.dumps([{"item_code": "Item", "forecast_date": "2026-12-06",
                                                    "forecast_origin": "2026-12-05", "forecast_qty": "3"}]))
        reader.readable = Mock(side_effect=lambda kind, *_: version if kind == dash.VERSION else Record(stock_uom="Nos"))
        history = {"stock_uom_by_item": {"Item": "Nos"}, "verified_through": "2026-12-05",
                   "authorized_cutoff": "2026-12-05", "rows": [{"demand_date": "2026-12-05", "quantity": "0"}]}
        with (patch.object(dash.historical_demand, "read", return_value=history) as read,
              patch.object(dash.forecast_version, "valid_legacy", return_value=False),
              patch.object(dash.forecast_version, "verified_provenance",
                           return_value={"stock_uom_by_item": {"Item": "Nos"}}) as provenance):
            result = reader.demand_outlook()
            self.assertEqual([(r["actual"], r["forecast"]) for r in result["series"]], [("0", None), (None, "3")])
            self.assertEqual(result["certified_through"], "2026-12-05")
            self.assertEqual(read.call_args.kwargs, {"lock": False})
            provenance.return_value = {"stock_uom_by_item": {"Item": "kg"}}
            with self.assertRaises(dash.Unavailable):
                reader.demand_outlook()

    def test_adapter_invalid_or_restricted_responses_do_not_expose_scope(self):
        flags = frappe._dict(mute_messages=False)
        with (patch.object(api.frappe.utils, "now_datetime", return_value=datetime(2026, 12, 5)),
              patch.object(api.frappe, "flags", flags, create=True)):
            endpoint = getattr(api.get_view, "__wrapped__", api.get_view)
            result = endpoint("overview", {"company": "Secret"}, page=0)
            self.assertEqual((result["state"], result["count"]), ("error", None))
            self.assertNotIn("scope", result)
            def unavailable(_):
                self.assertTrue(flags.mute_messages)
                raise dash.Unavailable()

            with patch.object(api.DashboardReader, "view", side_effect=unavailable):
                result = endpoint("overview", {"company": "Secret"})
            self.assertEqual((result["state"], result["count"], result["rows"]), ("unavailable", None, []))
            self.assertNotIn("Secret", str(result))
            self.assertFalse(flags.mute_messages)
