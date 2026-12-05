"""Explicitly invoked, gated Feature 01 disposable-site request tests.

Use python -m unittest led_planning.tests.feature01_site_suite after T015.
No Frappe connection is opened until the exact site, DB and approval match.
"""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from contextlib import contextmanager
import importlib
import json
import os
from pathlib import Path
from hashlib import sha256
from types import SimpleNamespace
import time
from threading import Barrier
import unittest
from unittest.mock import patch
from urllib.parse import quote

import frappe
from werkzeug.test import Client
from werkzeug.wrappers import Response

SITE = "feature01-test.localhost"
DB = "led_feature01_test"
DB_HOST = "localhost"
DB_SOCKET = "/workspace/development/feature01-test-bench/runtime/run/mariadb.sock"
BENCH_SITES = Path("/workspace/development/feature01-test-bench/sites")
VERSION = "LED Forecast Version"
EVALUATION = "LED Forecast Evaluation"
DATASET = "LED Historical Demand Dataset"
EVIDENCE = "LED Historical Day Evidence"
ADAPTER = "led_planning.adapters."
ROLLBACK_TABLES = (
    "Sales Order", "Sales Order Item", DATASET, EVIDENCE, "Bin",
    "Stock Reservation Entry", "Stock Ledger Entry", "GL Entry", "Delivery Note",
    "Sales Invoice", "Work Order", "Production Plan", "Material Request",
    "LED Replenishment Claim", "LED MTS Allocation", "Email Queue", "Webhook Request Log",
    "Global Search", "Communication", "Notification Log", "Version", "File",
)


class Feature01Requests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sites_path = Path(os.environ["SITES_PATH"]).resolve(strict=True)
        if cls.sites_path != BENCH_SITES.resolve(strict=True):
            raise RuntimeError("Expected the isolated Feature 01 Test Bench sites directory.")
        site_path = (cls.sites_path / SITE).resolve(strict=True)
        if site_path.parent != cls.sites_path or site_path.name != SITE:
            raise RuntimeError("Disposable site resolves to a different directory.")
        config = json.loads((site_path / "site_config.json").read_text())
        expected = {"db_name": DB, "db_host": DB_HOST, "db_socket": DB_SOCKET,
                    "db_user": DB, "db_type": "mariadb"}
        config.setdefault("db_user", config.get("db_name"))
        if any(config.get(key) != value for key, value in expected.items()):
            raise RuntimeError("Unexpected disposable site database identity.")
        local = json.loads((site_path / "private/feature01-test-approval.json").read_text())
        if (any(local.get(key) != value for key, value in {"site": SITE, **expected}.items())
                or local.get("stage") != "T033"
                or not local.get("owner_authorization_ref")
                or local["owner_authorization_ref"] != os.environ.get("FEATURE01_OWNER_AUTHORIZATION")
                or not local.get("t015_pass_ref") or not local.get("outbound_isolation_ref")):
            raise RuntimeError("Missing matching T033 approval, T015 evidence or isolated sinks.")
        cls.fixtures = local["fixtures"]
        cls.tokens = {actor: os.environ[name] for actor, name in local["token_variables"].items()}
        cls.app = importlib.import_module("frappe.app")
        if cls.app._site or Path(cls.app._sites_path).resolve() != cls.sites_path:
            raise RuntimeError("WSGI must derive the exact site from the guarded request header.")
        with cls.connection():
            database, account, no_network = frappe.db.sql("SELECT DATABASE(), CURRENT_USER(), @@skip_networking")[0]
            if (database != DB or account != f"{DB}@localhost" or no_network != 1
                    or not frappe.db.table_exists(EVIDENCE)):
                raise RuntimeError("Disposable connection identity or Feature 01 schema mismatch.")

    @classmethod
    @contextmanager
    def connection(cls, user="Administrator"):
        frappe.init(SITE, sites_path=str(cls.sites_path), force=True)
        try:
            frappe.connect()
            frappe.set_user(user)
            yield
        finally:
            frappe.destroy()

    def request(self, actor, path, method="GET", data=None, *, form=False, query_string=None):
        client = Client(self.app.application, Response, use_cookies=False)
        kwargs = {"query_string": data} if method == "GET" else {"data" if form else "json": data}
        if query_string is not None:
            kwargs["query_string"] = query_string
        return client.open(path, method=method, headers={
            "X-Frappe-Site-Name": SITE, "Authorization": "token " + self.tokens[actor],
        }, **kwargs)

    def call(self, actor, method, data=None, verb="POST"):
        return self.request(actor, "/api/method/" + method, verb, data)

    def success(self, response):
        self.assertEqual(response.status_code, 200)
        return response.get_json()["message"]

    def denied(self, response):
        self.assertIn(response.status_code, (401, 403, 404, 417, 422))
        return response.get_data(as_text=True)

    def resource(self, doctype, name=None):
        return "/api/resource/" + quote(doctype, safe="") + ("/" + quote(name, safe="") if name else "")

    def snapshot(self):
        # Fresh connection and complete business rows. Error/session telemetry
        # intentionally excluded. External worker/index evidence is separate.
        from frappe.utils.background_jobs import get_jobs

        watch = self.fixtures["isolated_effect_paths"]
        effects = {name: sha256(Path(path).read_bytes()).hexdigest() for name, path in watch.items()}
        with self.connection():
            tables = {
                table: frappe.as_json(frappe.get_all(table, fields=["*"], order_by="name"),
                                      indent=None)
                for table in ROLLBACK_TABLES if frappe.db.table_exists(table)
            }
            search_rows = frappe.db.sql(
                'SELECT doctype,name,content FROM `__global_search` ORDER BY doctype,name'
            ) if frappe.db.sql("SHOW TABLES LIKE '__global_search'") else []
            jobs = sorted(get_jobs(site=SITE).get(SITE, []))
        return {"tables": tables, "search_rows": search_rows,
                "jobs": jobs, "isolated_effects": effects}

    def record_snapshot(self, label, snapshot):
        summary = {"label": label, "snapshot_sha256": sha256(
            frappe.as_json(snapshot).encode()).hexdigest(),
            "row_counts": {table: len(json.loads(rows)) for table, rows in snapshot["tables"].items()},
            "search_rows": len(snapshot["search_rows"]), "queue_jobs": len(snapshot["jobs"]),
            "effect_sha256": snapshot["isolated_effects"]}
        path = BENCH_SITES.parent / "evidence/t033-transaction-snapshots.jsonl"
        with path.open("a") as stream:
            stream.write(json.dumps(summary, sort_keys=True) + "\n")

    def parallel(self, actor, method, args, second=None):
        rendezvous = Barrier(2)

        def invoke(payload):
            rendezvous.wait(timeout=15)
            return self.call(actor, method, payload)

        with ThreadPoolExecutor(max_workers=2) as pool:
            first = pool.submit(invoke, args)
            other = pool.submit(invoke, args if second is None else second)
            return first.result(timeout=120), other.result(timeout=120)

    def legacy_cutoff(self):
        """Use the same persisted, unchanged creation cutoff as both planners."""
        from led_planning.services.forecast_version import valid_legacy

        case = self.fixtures["consumption"]["legacy"]
        doc = frappe.get_doc(VERSION, case["name"])
        doc.check_permission("read")
        self.assertEqual(doc.company, case["company"])
        self.assertEqual(doc.status, "Approved")
        self.assertTrue(valid_legacy(doc), "Cutoff must belong to genuine sealed pre-cutover content")
        self.assertEqual(str(doc.creation), str(doc.modified), "Never infer cutoff for a later-edited Version")
        return doc

    def ordinary_open_order(self):
        """Resolve the independently named native fixture, without creating or repairing it."""
        company, item, warehouse, _ = self.fixtures["commitments"]["trusted_args"]
        names = frappe.get_all("Sales Order", filters={"company": company,
            "po_no": "F01-T033-OPEN-REGRESSION-v1"}, pluck="name")
        self.assertEqual(len(names), 1, "Prepare the explicit native open-order fixture first")
        order = frappe.get_doc("Sales Order", names[0])
        order.check_permission("read")
        self.assertEqual(order.docstatus, 1)
        self.assertNotIn(order.status, ("Closed", "Cancelled", "Completed"))
        self.assertEqual(len(order.items), 1)
        line = order.items[0]
        self.assertEqual((line.item_code, line.warehouse, line.qty, line.stock_qty, line.delivered_qty),
                         (item, warehouse, 1, 1, 0))
        self.assertFalse(order.custom_led_demand_dataset_ref or order.custom_led_historical_order_id)
        return order.name

    def test_01_authorized_import_guards_rollback_and_retry(self):
        from erpnext.selling.doctype.sales_order.sales_order import SalesOrder
        from led_planning.services import historical_dataset as importer

        args = self.fixtures["next_positive_day"]
        with self.connection():
            if frappe.db.exists(EVIDENCE, {"dataset": args["dataset_version"], "demand_date": args["demand_date"]}):
                self.skipTest("First-import rollback requires an approved pre-fault checkpoint; restore is prohibited here")
        method = ADAPTER + "historical_import.import_day"
        before = self.snapshot()
        self.record_snapshot("native-before", before)
        self.denied(self.call("planner", method, args))
        for changed in ({"authorization_reference": "wrong"}, {"merkle_proof": []},
                        {"manifest_sha256": "0" * 64}):
            self.denied(self.call("maintainer", method, {**args, **changed}))
        self.denied(self.call("maintainer", ADAPTER + "historical_import.preflight", {
            "dataset_version": args["dataset_version"], "requested_cutoff": "2027-07-01",
            "authorization_reference": args["authorization_reference"],
        }))
        self.assertEqual(self.snapshot(), before)

        def fault(*a, **kw):
            frappe.throw("FEATURE01_TEST_FAULT")

        native_insert = importer.insert
        coverage_update = importer.update

        def before_certificate(doctype, *a, **kw):
            if doctype == EVIDENCE:
                fault()
            return native_insert(doctype, *a, **kw)

        def after_coverage(doc, values, operation):
            coverage_update(doc, values, operation)
            if operation == "advance":
                fault()

        for owner, function, replacement in (
            (SalesOrder, "submit", fault), (SalesOrder, "update_status", fault),
            (importer, "insert", before_certificate), (importer, "update", after_coverage),
        ):
            with self.subTest(function=function), patch.object(owner, function, replacement):
                response = self.call("maintainer", method, args)
                self.assertIn("FEATURE01_TEST_FAULT", self.denied(response))
                after_fault = self.snapshot()
                self.record_snapshot("native-after-" + function, after_fault)
                self.assertEqual(after_fault, before)
        responses = self.parallel("maintainer", method, args)
        outcomes = [self.success(r) for r in responses if r.status_code == 200]
        conflicts = [r for r in responses if r.status_code != 200]
        self.assertTrue(outcomes)
        self.assertEqual({r["state"] for r in outcomes}, {"certified"})
        for response in conflicts:
            self.assertIn("DUPLICATE_CONFLICT", self.denied(response))
        reused = self.success(self.call("maintainer", method, args))
        self.assertTrue(reused["reused"])
        self.assertEqual(len({r["order_name"] for r in [*outcomes, reused]}), 1)
        after = self.snapshot()
        with self.connection():
            self.assertEqual(frappe.db.count(EVIDENCE, {"dataset": args["dataset_version"],
                                                    "demand_date": args["demand_date"]}), 1)
            self.assertEqual(frappe.db.count("Sales Order", {"custom_led_historical_order_id":
                                                               f"{args['dataset_version']}:{args['demand_date']}"}), 1)
        self.assertEqual(self.snapshot(), after)

    def test_02_historical_quantities_cutoff_scope_and_zero(self):
        from led_planning.adapters.historical_demand import read
        from led_planning.engine.historical_dataset import digest

        case = self.fixtures["observations"]
        args = (case["company"], case["items"], case["through"], case["dataset"], "evaluation")
        with self.connection(self.fixtures["users"]["planner"]):
            result = read(*args)
            self.assertEqual(result["coverage_end"], case["expected_coverage_end"])
            self.assertEqual(digest(result["rows"]), case["expected_row_digest"])
            self.assertEqual(result["stock_uom_by_item"], case["expected_uom"])
            self.assertTrue(any(r["quantity"] == "0" for r in result["rows"]))
        with self.connection(self.fixtures["users"]["unscoped"]):
            with self.assertRaises(frappe.PermissionError):
                read(*args)

    def test_03_mm_mts_history_and_ordinary_closed_order_regression(self):
        from led_planning.adapters.historical_demand import review_commitments
        from decimal import Decimal
        from led_planning.adapters.mts import _sales_commitments
        from led_planning.engine.explosion import PlanningError

        case = self.fixtures["commitments"]
        with self.connection(self.fixtures["users"]["manager"]):
            trusted = review_commitments(*case["trusted_scope"])
            self.assertIn(case["certified_order"], trusted)
            version = self.legacy_cutoff()
            commitments = _sales_commitments(*case["trusted_args"], forecast_created=version.creation)
            self.assertNotIn(case["certified_order"], str(commitments))
            ordinary = self.ordinary_open_order()
            self.assertIn(ordinary, str(commitments))
            active = [row for row in commitments if row["source"].startswith("Sales Order:" + ordinary + ":")]
            self.assertEqual(len(active), 1)
            self.assertEqual(Decimal(active[0]["qty"]), Decimal(1))
            with self.assertRaisesRegex(PlanningError, "Needs Review"):
                _sales_commitments(*case["ordinary_closed_args"])

    def test_04_evaluation_reuse_pagination_and_denial(self):
        method = ADAPTER + "forecast_evaluation."
        args = self.fixtures["evaluation_args"]
        first = self.success(self.call("planner", method + "run", args))
        second = self.success(self.call("planner", method + "run", args))
        self.assertEqual(first["name"], second["name"])
        self.assertTrue(second["reused"])
        self.assertEqual(first["range_end"], args["evaluation_end"])
        page = self.success(self.call("planner", method + "get", {"name": first["name"], "page": 0}, "GET"))
        self.assertGreater(page["total"], 0)
        self.denied(self.call("unscoped", method + "get", {"name": first["name"], "page": 0}, "GET"))
        self.denied(self.request("planner", self.resource(EVALUATION, first["name"]), "PUT", {"result_json": "{}"}))
        self.denied(self.request("planner", self.resource(EVALUATION, first["name"]), "DELETE"))
        if "no_valid_evaluation_args" in self.fixtures:
            no_valid = self.success(self.call("planner", method + "run", self.fixtures["no_valid_evaluation_args"]))
            self.assertEqual(no_valid["status"], "NO_VALID_PERIOD")
            self.assertNotIn("name", no_valid)

    def test_05_reviewed_save_concurrency_tamper_and_new_intent(self):
        method = ADAPTER + "forecast_generation."
        args = self.fixtures["preview_args"]
        token = self.success(self.call("planner", method + "preview", args))["preview_token"]
        self.denied(self.call("unscoped", method + "save", {"preview_token": token}))
        prefix, signature = token.rsplit(".", 1)
        self.denied(self.call("planner", method + "save",
                              {"preview_token": prefix + "." + ("0" if signature[0] != "0" else "1") + signature[1:]}))
        from led_planning.services import forecast_version as versions

        with patch.object(versions, "time", SimpleNamespace(time=lambda: time.time() + 901)):
            self.assertIn("STALE_PREVIEW", self.denied(
                self.call("planner", method + "save", {"preview_token": token})
            ))
        projection = versions.projection_for

        def shifted(*a, **kw):
            scope, history, result = projection(*a, **kw)
            return {**scope, "prefix": "changed-test-prefix"}, history, result

        with patch.object(versions, "projection_for", shifted):
            self.assertIn("STALE_PREVIEW", self.denied(
                self.call("planner", method + "save", {"preview_token": token})
            ))
        parallel = self.parallel("planner", method + "save", {"preview_token": token})
        responses = [self.success(r) for r in parallel if r.status_code == 200]
        self.assertTrue(responses)
        for response in parallel:
            if response.status_code != 200:
                # A stale transaction view yields an explicit retryable
                # conflict; the next request must resolve the one winner.
                self.assertIn("RETRYABLE_CONFLICT", self.denied(response))
        self.assertEqual(len({r["version"] for r in responses}), 1)
        name = responses[0]["version"]
        self.assertEqual(self.success(self.call("planner", method + "save",
                                           {"preview_token": token}))["version"], name)
        self.denied(self.request("planner", self.resource(VERSION, name), "PUT", {"forecast_json": "[]"}))
        with patch.object(versions, "time", SimpleNamespace(time=lambda: time.time() + 901)):
            still_same = self.success(self.call("planner", method + "save", {"preview_token": token}))
            self.assertEqual(still_same["version"], name)
            self.assertTrue(still_same["reused"])
        new_token = self.success(self.call("planner", method + "preview", args))["preview_token"]
        new_version = self.success(self.call("planner", method + "save", {"preview_token": new_token}))
        self.assertNotEqual(name, new_version["version"])

    def test_06_manager_approval_and_independent_optional_access(self):
        # The retained approval fixture is already Approved. Each invocation
        # needs its own genuinely reviewed Draft for the direct-status negative.
        reference = self.fixtures["approval"]["evaluation"]
        preview = self.success(self.call("planner", ADAPTER + "forecast_generation.preview",
            {**self.fixtures["preview_args"], "optional_evaluation": reference}))
        saved = self.success(self.call("planner", ADAPTER + "forecast_generation.save",
                                      {"preview_token": preview["preview_token"]}))
        self.assertEqual(saved["status"], "Draft")
        case = {"draft": saved["version"], "evaluation": reference,
                "fallback": any(row["phase"] == "fallback" for row in preview["rows"])}
        path = self.resource(VERSION, case["draft"])
        self.denied(self.request("manager_no_evaluation", path, "PUT", {"status": "Approved"}))
        read = self.request("manager_no_evaluation", path)
        self.assertEqual(read.status_code, 200)
        self.assertNotIn(case["evaluation"], read.get_data(as_text=True))
        method = ADAPTER + "forecast_version."
        data = {"version_name": case["draft"], "expected_modified": read.get_json()["data"]["modified"]}
        self.denied(self.call("planner", method + "approve", data))
        if case["fallback"]:
            self.denied(self.call("manager_no_evaluation", method + "approve", data))
            approved = self.success(self.call("manager_no_evaluation", method + "approve",
                                              {**data, "fallback_acknowledged": True}))
        else:
            approved = self.success(self.call("manager_no_evaluation", method + "approve", data))
        self.assertEqual(approved["status"], "Approved")
        custom = self.success(self.call("manager_no_evaluation", method + "get", {"name": case["draft"]}, "GET"))
        self.assertNotIn("related_evaluation", custom)
        self.assertEqual(custom["approved_by"], self.fixtures["users"]["manager_no_evaluation"])
        self.assertEqual(custom["fallback_ack_by"], custom["approved_by"] if case["fallback"] else None)

    def test_07_approved_consumption_legacy_and_terminal_states(self):
        from led_planning.adapters.forecast import demands_from_version
        from led_planning.engine.explosion import PlanningError

        case = self.fixtures["consumption"]
        with self.connection(self.fixtures["users"]["manager_no_evaluation"]):
            for kind in ("legacy", "new"):
                args = case[kind]
                rows, meta = demands_from_version(args["name"], args["company"], args["as_of"])
                self.assertGreater(len(rows), 0)
                self.assertEqual(meta["name"], args["name"])
            for args in case["denied"]:
                with self.assertRaises((PlanningError, frappe.PermissionError, frappe.ValidationError)):
                    demands_from_version(args["name"], args["company"], args["as_of"])

    def test_08_native_reads_lists_and_direct_writes(self):
        case = self.fixtures["protected_documents"]
        for doctype in (DATASET, EVIDENCE, EVALUATION, VERSION):
            name = case[doctype]
            with self.subTest(doctype=doctype):
                self.denied(self.request("unscoped", self.resource(doctype, name)))
                listed = self.request("unscoped", self.resource(doctype), data={
                    "filters": json.dumps({"name": name}), "fields": json.dumps(["name"]),
                })
                if listed.status_code == 200:
                    self.assertEqual(listed.get_json()["data"], [])
                else:
                    self.denied(listed)
                self.denied(self.request("unscoped", self.resource(doctype), "POST", {"name": name}))
                self.denied(self.request("unscoped", self.resource(doctype, name), "PUT", {"owner": "Administrator"}))
                self.denied(self.request("unscoped", self.resource(doctype, name), "DELETE"))
                value = self.call("unscoped", "frappe.client.get_value",
                                  {"doctype": doctype, "fieldname": "name", "filters": json.dumps({"name": name})}, "GET")
                if value.status_code == 200:
                    self.assertFalse(value.get_json().get("message"))
                else:
                    self.denied(value)
        so = self.fixtures["ordinary_order"]
        payload = {"custom_led_demand_dataset_ref": case[DATASET]}
        self.denied(self.request("sales_writer", self.resource("Sales Order", so), "PUT", payload))

    def test_09_native_privileged_user_cannot_forge_certificates_or_new_versions(self):
        case = self.fixtures["protected_documents"]
        role_by_doc = {DATASET: "maintainer", EVIDENCE: "maintainer", EVALUATION: "planner", VERSION: "planner"}
        for doctype, actor in role_by_doc.items():
            name = case[doctype]
            current = self.request(actor, self.resource(doctype, name))
            self.assertEqual(current.status_code, 200)
            duplicate = current.get_json()["data"].copy()
            for field in ("name", "creation", "modified", "modified_by", "owner", "docstatus"):
                duplicate.pop(field, None)
            self.denied(self.request(actor, self.resource(doctype), "POST", duplicate))
            self.denied(self.call(actor, "frappe.client.rename_doc",
                                  {"doctype": doctype, "old_name": name, "new_name": "Feature01-forbidden"}))
            self.denied(self.call(actor, "frappe.share.add",
                                  {"doctype": doctype, "name": name, "user": self.fixtures["users"]["unscoped"]}))

    def test_10_certified_membership_drift_is_not_silently_excluded(self):
        from led_planning.adapters import historical_demand
        from led_planning.engine.explosion import PlanningError
        from led_planning.services.historical_dataset import check_certificate

        case = self.fixtures["commitments"]
        with self.connection(self.fixtures["users"]["manager"]):
            evidence = frappe.get_doc(EVIDENCE, frappe.db.get_value(EVIDENCE, {"sales_order": case["certified_order"]}))
            dataset = frappe.get_doc(DATASET, evidence.dataset)
            for key, value in (("status", "To Deliver and Bill"), ("docstatus", 2),
                               ("custom_led_historical_order_id", None)):
                with self.subTest(key=key):
                    order = frappe.get_doc("Sales Order", case["certified_order"])
                    order.set(key, value)
                    with self.assertRaises(frappe.ValidationError):
                        check_certificate(dataset, evidence, order)
            with patch.object(historical_demand, "check_certificate", side_effect=frappe.ValidationError("drift")):
                with self.assertRaisesRegex(PlanningError, "Needs Review"):
                    historical_demand.review_commitments(*case["trusted_scope"])

    def test_11_both_operational_planners_accept_approved_input(self):
        from led_planning.adapters import material_planning, mts

        # Run both real read-only snapshot functions and verify operational
        # sources independently of generated technical identifiers.
        case = deepcopy(self.fixtures["planning_cases"])
        for key, build in (("mm", material_planning.snapshot), ("mts", mts.snapshot)):
            with self.subTest(planner=key), self.connection(self.fixtures["users"]["manager"]):
                version = self.legacy_cutoff()
                ordinary = self.ordinary_open_order()
                inputs = case[key]["args"][-1]
                # Native stock/open supply is current. Planning date is today;
                # the forecast cutoff remains the genuine persisted creation.
                case[key]["args"][1] = frappe.utils.nowdate()
                if key == "mm":
                    inputs["forecast_version"] = version.name
                else:
                    inputs["mts"]["forecast_version"] = version.name
                    inputs["mts"]["stale_policy"] = "drop_past_targets"
                snapshot = build(*case[key]["args"])
                self.assertEqual(snapshot["forecast_version"]["name"], version.name)
                self.assertTrue(snapshot["demands"])
                self.assertNotIn(case["certified_order"], str(snapshot.get("source_documents", [])))
                self.assertTrue(all(row["item"] == case["item"] for row in snapshot["demands"]))
                if key == "mm":
                    self.assertIn(ordinary, str(snapshot["demands"]))
                else:
                    self.assertNotIn(case["certified_order"], str(snapshot["mts"]))

    def test_12_revoked_source_access_removes_retained_evaluation(self):
        fixture = self.fixtures["source_revocation"]
        actor = fixture["actor"]
        name = fixture["evaluation"]
        get = ADAPTER + "forecast_evaluation.get"
        self.success(self.call(actor, get, {"name": name}, "GET"))
        with self.connection():
            permission = frappe.get_doc({"doctype": "User Permission", "user": self.fixtures["users"][actor],
                                         "allow": "Company", "for_value": fixture["other_company"],
                                         "apply_to_all_doctypes": 1}).insert()
            key = permission.name
            frappe.db.commit()
        try:
            self.denied(self.call(actor, get, {"name": name, "page": 0}, "GET"))
            self.denied(self.request(actor, self.resource(EVALUATION, name)))
            listed = self.request(actor, self.resource(EVALUATION), data={"filters": json.dumps({"name": name})})
            if listed.status_code == 200:
                self.assertEqual(listed.get_json()["data"], [])
            else:
                self.denied(listed)
        finally:
            with self.connection():
                frappe.delete_doc("User Permission", key)
                frappe.db.commit()

    def test_13_restricted_non_document_presentation(self):
        # The fixture lists the installed, enabled local surfaces and valid
        # arguments, including the named report/print/chart and import routes.
        # A successful empty result is permitted only for a declared listing.
        cases = self.fixtures["restricted_presentation"]
        self.assertTrue({"print", "export", "chart", "data_import"}.issubset({c["kind"] for c in cases}))
        for case in cases:
            with self.subTest(surface=case["kind"]):
                response = self.call("unscoped", case["method"], case["args"], case["verb"])
                if case.get("allow_empty") and response.status_code == 200:
                    body = response.get_json()
                    self.assertIn("message", body)
                    self.assertIn(body["message"], ([], None))
                else:
                    self.denied(response)

    def test_14_authorized_writer_data_import_cannot_bypass_controllers(self):
        with self.connection():
            before = frappe.db.count("Data Import")
        for doctype in (DATASET, EVIDENCE, EVALUATION, VERSION):
            with self.subTest(doctype=doctype):
                response = self.request("maintainer", self.resource("Data Import"), "POST", {
                    "reference_doctype": doctype, "import_type": "Insert New Records",
                })
                self.assertIn("Data Import is not allowed", self.denied(response))
        with self.connection():
            self.assertEqual(frappe.db.count("Data Import"), before)

    def test_15_five_method_scores_complete_periods_and_exclusions(self):
        from datetime import date, timedelta

        args = self.fixtures["evaluation_args"]
        result = self.success(self.call("planner", ADAPTER + "forecast_evaluation.run", args))
        self.assertEqual(result["range_start"], args["evaluation_start"])
        self.assertEqual(result["range_end"], args["evaluation_end"])
        self.assertEqual(result["valid_period_count"], len(result["periods"]))
        self.assertGreaterEqual(result["valid_period_count"], 3)
        self.assertTrue(result["excluded_periods"])
        self.assertEqual(set(result["item_metrics"]), set(args["methods"]))
        count = result["valid_period_count"] * args["horizon"]
        for method in args["methods"]:
            for item in args["items"]:
                self.assertEqual(result["item_metrics"][method][item]["count"], count)
            self.assertEqual(result["compatible_uom_metrics"][method]["Nos"]["count"],
                             count * len(args["items"]))
        for period in result["periods"]:
            self.assertEqual((date.fromisoformat(period["end"]) -
                              date.fromisoformat(period["start"])).days + 1, args["horizon"])
        one = {**args, "evaluation_start": "2026-04-01", "evaluation_end": "2026-04-28"}
        single = self.success(self.call("planner", ADAPTER + "forecast_evaluation.run", one))
        self.assertEqual(single["valid_period_count"], 1)
        self.assertEqual(single["warning"], "ONE_VALID_PERIOD")

    def test_16_optional_evaluation_exact_horizon_and_generation_without_it(self):
        eval_api = ADAPTER + "forecast_evaluation.run"
        gen_api = ADAPTER + "forecast_generation.preview"
        args = self.fixtures["preview_args"]
        existing = self.fixtures["approval"]["evaluation"]
        exact_28 = self.success(self.call("planner", gen_api, {**args, "optional_evaluation": existing}))
        self.assertIn(existing, exact_28["compatible_evaluations"])
        for horizon, end, start in ((31, "2027-01-01", "2026-04-01"),
                                    (90, "2027-03-01", "2026-01-01")):
            scope = {**args, "to_date": end}
            with self.subTest(horizon=horizon):
                self.assertIn("INCOMPATIBLE_EVALUATION", self.denied(
                    self.call("planner", gen_api, {**scope, "optional_evaluation": existing})))
                evaluation = self.success(self.call("planner", eval_api, {
                    **self.fixtures["evaluation_args"], "horizon": horizon,
                    "evaluation_start": start,
                    "evaluation_end": "2026-05-01" if horizon == 31 else "2026-03-31",
                }))
                self.assertGreaterEqual(evaluation["valid_period_count"], 1)
                matched = self.success(self.call("planner", gen_api, {
                    **scope, "optional_evaluation": evaluation["name"],
                }))
                self.assertEqual(matched["provenance"]["horizon"], horizon)
        self.assertIn("INCOMPATIBLE_EVALUATION", self.denied(self.call("planner", gen_api, {
            **args, "to_date": "2027-03-02", "optional_evaluation": evaluation["name"],
        })))
        longer = self.success(self.call("planner", gen_api, {**args, "to_date": "2027-03-02"}))
        self.assertEqual(longer["provenance"]["horizon"], 91)
        self.assertEqual(longer["compatible_evaluations"], [])

    def test_17_zero_day_rollback_and_exact_retry(self):
        from led_planning.services import historical_dataset as importer

        args = self.fixtures.get("next_zero_day")
        if not args:
            self.skipTest("Zero-only first-import fixture requires the separately approved pre-import checkpoint")
        with self.connection():
            if frappe.db.count("Sales Order") or frappe.db.exists(EVIDENCE, {
                    "dataset": args["dataset_version"], "demand_date": args["demand_date"]}):
                self.skipTest("Zero-only rollback requires an empty pre-import checkpoint; restore is prohibited here")
        method = ADAPTER + "historical_import.import_day"
        before = self.snapshot()
        self.record_snapshot("zero-before", before)
        native_insert, coverage_update = importer.insert, importer.update

        def fault(*a, **kw):
            frappe.throw("FEATURE01_TEST_ZERO_FAULT")

        def after_evidence(doctype, *a, **kw):
            if doctype == EVIDENCE:
                fault()
            return native_insert(doctype, *a, **kw)

        def after_coverage(doc, values, operation):
            coverage_update(doc, values, operation)
            if operation == "advance":
                fault()

        for function, replacement in (("insert", after_evidence), ("update", after_coverage)):
            with self.subTest(function=function), patch.object(importer, function, replacement):
                response = self.call("maintainer", method, args)
                self.assertIn("FEATURE01_TEST_ZERO_FAULT", self.denied(response))
                after_fault = self.snapshot()
                self.record_snapshot("zero-after-" + function, after_fault)
                self.assertEqual(after_fault, before)
        first = self.success(self.call("maintainer", method, args))
        self.assertEqual(first["state"], "certified")
        self.assertIsNone(first["order_name"])
        second = self.success(self.call("maintainer", method, args))
        self.assertTrue(second["reused"])
        self.assertEqual(second["import_generation"], first["import_generation"])
        with self.connection():
            self.assertEqual(frappe.db.count(EVIDENCE, {"dataset": args["dataset_version"],
                                                    "demand_date": args["demand_date"]}), 1)
            self.assertEqual(frappe.db.count("Sales Order"), 0)

    def test_18_cutoff_and_exact_retry_race_preserves_certified_prefix(self):
        from led_planning.engine.historical_dataset import VERSION as DATASET_ID

        args = self.fixtures["retry_day"]
        with self.connection():
            dataset = frappe.db.get_value(DATASET, DATASET_ID, ["modified", "verified_through",
                "import_generation", "certified_prefix_sha256", "authorized_cutoff"], as_dict=True)
            before = (frappe.db.count(EVIDENCE), frappe.db.count("Sales Order"))
        cutoff_args = {"dataset_version": DATASET_ID, "requested_cutoff": str(dataset.authorized_cutoff),
                       "cutoff_authorization_ref": args["authorization_reference"],
                       "expected_modified": str(dataset.modified)}
        rendezvous = Barrier(2)

        def race(method, payload):
            rendezvous.wait(timeout=15)
            return self.call("maintainer", ADAPTER + "historical_import." + method, payload)

        with ThreadPoolExecutor(max_workers=2) as pool:
            import_future = pool.submit(race, "import_day", args)
            cutoff_future = pool.submit(race, "authorize_cutoff", cutoff_args)
            responses = (import_future.result(timeout=120), cutoff_future.result(timeout=120))
        for response in responses:
            if response.status_code != 200:
                self.assertTrue(any(code in self.denied(response) for code in
                                    ("INVALID_CUTOFF", "DUPLICATE_CONFLICT", "permission denied")))
        self.assertTrue(self.success(self.call("maintainer", ADAPTER + "historical_import.import_day", args))["reused"])
        with self.connection():
            after = frappe.db.get_value(DATASET, DATASET_ID, ["verified_through",
                "import_generation", "certified_prefix_sha256", "authorized_cutoff"], as_dict=True)
            self.assertEqual((frappe.db.count(EVIDENCE), frappe.db.count("Sales Order")), before)
        for key in ("verified_through", "import_generation", "certified_prefix_sha256", "authorized_cutoff"):
            self.assertEqual(after[key], dataset[key])

    def test_19_rest_v2_and_selected_json_permissions(self):
        evaluation = self.fixtures["approval"]["evaluation"]
        version = self.fixtures["approval"]["draft"]
        eval_path = "/api/v2/document/" + quote(EVALUATION, safe="")
        version_path = "/api/v2/document/" + quote(VERSION, safe="")
        self.denied(self.request("unscoped", eval_path + "/" + quote(evaluation, safe="") + "/"))
        listing = self.request("unscoped", eval_path, data={
            "fields": json.dumps(["name", "result_json"]), "filters": json.dumps({"name": evaluation}),
        })
        if listing.status_code == 200:
            self.assertEqual(listing.get_json()["data"], [])
        else:
            self.denied(listing)
        self.denied(self.request("manager_no_evaluation", eval_path + "/" + quote(evaluation, safe="") + "/"))
        visible = self.request("manager_no_evaluation", version_path + "/" + quote(version, safe="") + "/")
        self.assertEqual(visible.status_code, 200)
        self.assertNotIn(evaluation, visible.get_data(as_text=True))
        self.denied(self.request("manager_no_evaluation", version_path + "/" + quote(version, safe="") + "/",
                                 "PUT", {"approved_by": "Administrator"}))

    def test_20_populated_native_search_denies_unscoped_disclosure(self):
        from frappe.utils.global_search import search

        with self.connection():
            rows = frappe.db.sql("SELECT name FROM `__global_search` WHERE doctype='Sales Order'")
            self.assertTrue(rows, "The active native search index must contain a synthetic Sales Order")
            indexed = rows[0][0]
            self.assertEqual(frappe.db.sql("SELECT COUNT(*) FROM `__global_search` WHERE doctype=%s",
                                           EVALUATION)[0][0], 0)
            self.assertIn(indexed, str(search("Synthetic", doctype="Sales Order")))
        with self.connection(self.fixtures["users"]["unscoped"]):
            self.assertNotIn(indexed, str(search("Synthetic", doctype="Sales Order")))


    def test_21_authorized_native_mutation_matrix_preserves_protected_records(self):
        """FR-024/033, AS-023/039: grants alone cannot change sealed content."""
        cases = self.fixtures["protected_documents"]
        mutations = {
            DATASET: ("maintainer", {"seed": 1, "import_generation": 0, "manifest_merkle_root": "0" * 64}),
            EVIDENCE: ("maintainer", {"actual_day_sha256": "0" * 64}),
            EVALUATION: ("planner", {"result_json": "{}"}),
            VERSION: ("manager_no_evaluation", {"forecast_json": "[]", "calibration_json": '{"feature01_fixture_change":true}',
                "provenance_json": "{}", "status": "Draft", "approved_by": "Administrator",
                "approved_at": "2000-01-01 00:00:00", "fallback_ack_by": "Administrator",
                "fallback_ack_at": "2000-01-01 00:00:00"}),
        }
        before = self.snapshot()
        for doctype, (actor, fields) in mutations.items():
            name = cases[doctype]
            original = self.request(actor, self.resource(doctype, name))
            self.assertEqual(original.status_code, 200)
            data = original.get_json()["data"]
            for field, value in fields.items():
                with self.subTest(doctype=doctype, field=field):
                    self.assertNotEqual(data.get(field), value, "Negative must actually change a field")
                    self.denied(self.request(actor, self.resource(doctype, name), "PUT", {field: value}))
                    self.denied(self.call(actor, "frappe.client.set_value", {
                        "doctype": doctype, "name": name, "fieldname": field, "value": value}))
            self.denied(self.request(actor, self.resource(doctype, name), "DELETE"))
            for status in (1, 2):
                self.denied(self.request(actor, self.resource(doctype, name), "PUT", {"docstatus": status}))
            self.assertEqual(self.request(actor, self.resource(doctype, name)).get_json()["data"], data)
        self.assertEqual(self.snapshot(), before)

    def test_22_all_protected_native_counts_selected_json_and_link_search(self):
        """FR-024, AS-023: all four protected types enforce native projection scope."""
        fields = {DATASET: "scope_json", EVIDENCE: "actual_totals_json",
                  EVALUATION: "result_json", VERSION: "forecast_json"}
        for doctype, name in self.fixtures["protected_documents"].items():
            with self.subTest(doctype=doctype):
                for path in (self.resource(doctype), "/api/v2/document/" + quote(doctype, safe="")):
                    response = self.request("unscoped", path, data={
                        "filters": json.dumps({"name": name}), "fields": json.dumps(["name", fields[doctype]])})
                    if response.status_code == 200:
                        self.assertEqual(response.get_json()["data"], [])
                    else:
                        self.denied(response)
                count = self.call("unscoped", "frappe.client.get_count", {
                    "doctype": doctype, "filters": json.dumps({"name": name})}, "GET")
                if count.status_code == 200:
                    self.assertEqual(count.get_json()["message"], 0)
                else:
                    self.denied(count)
                search = self.call("unscoped", "frappe.desk.search.search_link", {
                    "doctype": doctype, "txt": name}, "GET")
                if search.status_code == 200:
                    self.assertEqual(search.get_json()["message"], [])
                else:
                    self.denied(search)

    def test_23_item_revocation_blocks_retained_results_preview_and_hidden_reuse(self):
        """FR-024/041, AS-023/045/046: reauthorize Item scope before every reuse."""
        evaluation = self.success(self.call("planner", ADAPTER + "forecast_evaluation.run",
                                             self.fixtures["evaluation_args"]))["name"]
        preview = self.success(self.call("planner", ADAPTER + "forecast_generation.preview",
                                        self.fixtures["preview_args"]))
        saved = self.success(self.call("planner", ADAPTER + "forecast_generation.save",
                                      {"preview_token": preview["preview_token"]}))["version"]
        self.assertEqual(self.request("planner", self.resource(VERSION, saved)).status_code, 200)
        with self.connection():
            permitted_item = frappe.db.get_value("Item", {"name": ["not in", self.fixtures["preview_args"]["items"]]})
            self.assertTrue(permitted_item)
            permission = frappe.get_doc({"doctype": "User Permission", "user": self.fixtures["users"]["planner"],
                "allow": "Item", "for_value": permitted_item, "apply_to_all_doctypes": 1}).insert()
            key = permission.name
            frappe.db.commit()
        try:
            self.denied(self.call("planner", ADAPTER + "forecast_evaluation.get", {"name": evaluation, "page": 0}, "GET"))
            self.denied(self.request("planner", self.resource(EVALUATION, evaluation)))
            reuse = self.call("planner", ADAPTER + "forecast_evaluation.run", self.fixtures["evaluation_args"])
            self.assertNotIn(evaluation, self.denied(reuse))
            self.denied(self.call("planner", ADAPTER + "forecast_generation.preview", self.fixtures["preview_args"]))
            repeated = self.call("planner", ADAPTER + "forecast_generation.save", {"preview_token": preview["preview_token"]})
            self.assertNotIn(saved, self.denied(repeated))
            self.denied(self.request("planner", self.resource(VERSION, saved)))
        finally:
            with self.connection():
                frappe.delete_doc("User Permission", key)
                frappe.db.commit()
        self.assertEqual(self.request("planner", self.resource(VERSION, saved)).status_code, 200)

    def test_24_backdated_blank_and_copied_legacy_creation_cannot_forge_review(self):
        """FR-017/024/027, AS-013/023/030: no timestamp, flag or copied seal exemption."""
        name = self.fixtures["protected_documents"][VERSION]
        source = self.request("planner", self.resource(VERSION, name)).get_json()["data"]
        before = self.snapshot()
        for alteration in ({"creation": "2000-01-01 00:00:00", "owner": "Administrator"},
                           {"provenance_json": None, "dataset": None, "preview_id": None},
                           {"legacy_seal": "0" * 64, "provenance_json": None, "preview_id": None},
                           {"flags": {"ignore_permissions": True, "ignore_validate": True}}):
            duplicate = {k: v for k, v in source.items() if k not in
                         ("name", "creation", "modified", "modified_by", "owner")}
            duplicate.update(status="Draft", approved_by=None, approved_at=None,
                             fallback_ack_by=None, fallback_ack_at=None)
            duplicate.update(alteration)
            self.denied(self.request("planner", self.resource(VERSION), "POST", duplicate))
        self.assertEqual(self.snapshot(), before)

    def test_25_legacy_draft_requires_regeneration_and_new_provenance_cannot_be_corrupted(self):
        """FR-022/026/027, AS-021/022/030: real pre-cutover Draft is readable only."""
        from led_planning.services import forecast_version as versions
        with self.connection(self.fixtures["users"]["manager_no_evaluation"]):
            names = frappe.get_list(VERSION, filters={"status": "Draft", "legacy_seal": ["is", "set"]}, pluck="name")
            self.assertTrue(names, "Use genuine pre-cutover Draft, never create a legacy bypass")
            legacy = frappe.get_doc(VERSION, names[0])
            self.assertTrue(versions.valid_legacy(legacy))
            self.assertFalse(legacy.provenance_json)
            modified = str(legacy.modified)
            name = legacy.name
            new = frappe.get_doc(VERSION, self.fixtures["protected_documents"][VERSION])
            new.provenance_json = "{}"
            with self.assertRaises(frappe.ValidationError):
                versions.check_existing_source(new)
        response = self.call("manager_no_evaluation", ADAPTER + "forecast_version.approve", {
            "version_name": name, "expected_modified": modified})
        self.assertIn("INVALID_PROVENANCE", self.denied(response))
        with self.connection():
            self.assertEqual(frappe.db.get_value(VERSION, name, "status"), "Draft")
            self.assertEqual(str(frappe.db.get_value(VERSION, name, "modified")), modified)

    def test_26_used_preview_retry_after_approval_and_expiry_preserves_audit(self):
        """FR-022/041, AS-046: committed retry cannot undo approval or replace rows."""
        from led_planning.services import forecast_version as versions
        token = self.success(self.call("planner", ADAPTER + "forecast_generation.preview",
                                       self.fixtures["preview_args"]))["preview_token"]
        name = self.success(self.call("planner", ADAPTER + "forecast_generation.save", {"preview_token": token}))["version"]
        record = self.request("manager_no_evaluation", self.resource(VERSION, name)).get_json()["data"]
        approved = self.success(self.call("manager_no_evaluation", ADAPTER + "forecast_version.approve", {
            "version_name": name, "expected_modified": record["modified"], "fallback_acknowledged": True}))
        self.assertEqual(approved["status"], "Approved")
        original = self.request("planner", self.resource(VERSION, name)).get_json()["data"]
        with patch.object(versions, "time", SimpleNamespace(time=lambda: time.time() + 901)):
            retry = self.success(self.call("planner", ADAPTER + "forecast_generation.save", {"preview_token": token}))
        self.assertEqual(retry, {"version": name, "status": "Approved", "reused": True})
        self.assertEqual(self.request("planner", self.resource(VERSION, name)).get_json()["data"], original)

    def persisted_version(self, name):
        with self.connection():
            return frappe.as_json(frappe.get_doc(VERSION, name).as_dict())

    def test_27_approval_endpoint_rejects_caller_supplied_audit_arguments(self):
        """FR-022/024, BR-010/013: reject audit keys even on already-Approved retries."""
        from led_planning.adapters import forecast_version as adapter

        name = self.fixtures["protected_documents"][VERSION]
        actor = "manager_no_evaluation"
        response = self.request(actor, self.resource(VERSION, name))
        self.assertEqual(response.status_code, 200)
        original = response.get_json()["data"]
        self.assertEqual(original["status"], "Approved")
        before = self.persisted_version(name)
        path = "/api/method/" + ADAPTER + "forecast_version.approve"
        args = {"version_name": name, "expected_modified": original["modified"]}
        forged = {"approved_by": "Administrator", "approved_at": "2000-01-01 00:00:00",
                  "fallback_ack_by": "Administrator", "fallback_ack_at": "2000-01-01 00:00:00"}

        def rejected(fields, *, form=False, query_string=None):
            # Wrap the real service so the HTTP test also proves rejection before delegation.
            with patch.object(adapter.service, "approve", wraps=adapter.service.approve) as approve:
                try:
                    response = self.request(actor, path, "POST", {**args, **fields},
                                            form=form, query_string=query_string)
                    self.assertIn("APPROVAL_AUDIT_FIELDS_NOT_ALLOWED", self.denied(response))
                    self.assertEqual(response.status_code, 417)
                    approve.assert_not_called()
                finally:
                    self.assertEqual(self.persisted_version(name), before)

        rejected({key: forged[key] for key in ("approved_by", "approved_at")})  # Original Case 27
        rejected(forged)
        for key, value in forged.items():
            # REST omits unset fallback fields on a non-fallback Approved Version.
            for supplied in (value, None, "", original.get(key)):
                with self.subTest(field=key, supplied=supplied):
                    rejected({key: supplied})
        rejected({"fallback_ack_at": ""}, form=True)
        rejected({}, form=True, query_string={"approved_by": original["approved_by"]})

        self.assertEqual(self.success(self.request(actor, path, "POST", args, form=True))["status"], "Approved")
        with self.connection(self.fixtures["users"][actor]):
            # A direct internal call works without an HTTP request or request arguments.
            self.assertEqual(adapter.approve(name, args["expected_modified"])["status"], "Approved")
        self.assertEqual(self.persisted_version(name), before)

    def test_28_delivered_future_target_requires_persisted_forecast_timestamp(self):
        """FR-026/028, AS-021/038: no cutoff must keep the native Needs Review guard."""
        from led_planning.adapters.mts import _sales_commitments
        from led_planning.engine.explosion import PlanningError
        case = self.fixtures["commitments"]
        with self.connection(self.fixtures["users"]["manager"]):
            company, item, warehouse, as_of = case["trusted_args"]
            delivered = frappe.db.sql("""SELECT soi.name FROM `tabSales Order Item` soi
                JOIN `tabSales Order` so ON so.name=soi.parent WHERE so.company=%s
                AND so.docstatus=1 AND soi.item_code=%s AND soi.warehouse=%s
                AND soi.delivered_qty>0 AND soi.delivery_date>%s""", (company, item, warehouse, as_of))
            self.assertTrue(delivered, "Negative requires real delivered future-target demand")
            with self.assertRaisesRegex(PlanningError, "forecast timestamp missing; Needs Review"):
                _sales_commitments(*case["trusted_args"])


    def test_29_fallback_draft_requires_valid_desk_approval(self):
        """Use real Preview and Save after a deterministic reconciliation failure."""
        from led_planning.engine import operational_forecast

        with patch.object(operational_forecast, "reconcile", side_effect=ArithmeticError("Test solver failure")) as solver:
            preview = self.success(self.call("planner", ADAPTER + "forecast_generation.preview",
                {**self.fixtures["preview_args"], "method": "ols"}))
            self.assertTrue(any(row["phase"] == "fallback" for row in preview["rows"]))
            saved = self.success(self.call("planner", ADAPTER + "forecast_generation.save",
                {"preview_token": preview["preview_token"]}))
            self.assertEqual(solver.call_count, 2)  # Preview and the independent Save recomputation.
        self.assertEqual(saved["status"], "Draft")
        name = saved["version"]
        actor = "manager_no_evaluation"
        before = self.persisted_version(name)
        original = json.loads(before)
        path = "/api/method/" + ADAPTER + "forecast_version.approve"
        args = {"version_name": name, "expected_modified": original["modified"],
                "fallback_acknowledged": "true"}  # Desk's URL-encoded Boolean.

        def rejected(user, payload, expected_error):
            try:
                response = self.request(user, path, "POST", payload, form=True)
                body = self.denied(response)
                self.assertIn(expected_error, body)
            finally:
                self.assertEqual(self.persisted_version(name), before)

        rejected(actor, {**args, "fallback_ack_by": self.fixtures["users"][actor],
                         "fallback_ack_at": ""}, "APPROVAL_AUDIT_FIELDS_NOT_ALLOWED")
        rejected("planner", args, "PermissionError")
        rejected(actor, {**args, "expected_modified": "2000-01-01 00:00:00"}, "STALE_VERSION")
        rejected(actor, {**args, "fallback_acknowledged": "false"}, "FALLBACK_ACK_REQUIRED")

        approved = self.success(self.request(actor, path, "POST", args, form=True))
        self.assertEqual(approved["status"], "Approved")
        persisted = json.loads(self.persisted_version(name))
        self.assertEqual(persisted["approved_by"], self.fixtures["users"][actor])
        self.assertEqual(persisted["fallback_ack_by"], persisted["approved_by"])
        self.assertTrue(persisted["approved_at"])
        self.assertEqual(persisted["fallback_ack_at"], persisted["approved_at"])
        for field in ("forecast_json", "calibration_json", "provenance_json", "preview_id"):
            self.assertEqual(persisted[field], original[field])

    def require_closure_stage(self):
        with self.connection():
            self.assertEqual(frappe.conf.get("feature01_rehearsal_stage"), "closure",
                             "This test requires the isolated, recoverable maintenance copy")

    def planning_requests(self, version):
        cases = deepcopy(self.fixtures["planning_cases"])
        today = frappe.utils.nowdate()
        for key in ("mm", "mts"):
            cases[key]["args"][1] = today
        cases["mm"]["args"][-1]["forecast_version"] = version
        cases["mts"]["args"][-1]["mts"].update(forecast_version=version, stale_policy="drop_past_targets")
        return cases["mm"]["args"], cases["mts"]["args"]

    def test_30_lost_save_response_reuses_only_committed_draft(self):
        from led_planning.services import forecast_version as versions

        self.require_closure_stage()
        method = ADAPTER + "forecast_generation."
        preview = self.success(self.call("planner", method + "preview", self.fixtures["preview_args"]))
        args = {"preview_token": preview["preview_token"]}
        with self.connection(self.fixtures["users"]["planner"]):
            intent = versions.token_claims(args["preview_token"])["intent"]
            self.assertFalse(frappe.db.exists(VERSION, {"preview_id": intent}))
        with self.assertRaisesRegex(ConnectionError, "response lost after completion"):
            # Execute the request and discard the response before the caller can use its body.
            self.assertEqual(self.call("planner", method + "save", args).status_code, 200)
            raise ConnectionError("response lost after completion")
        with self.connection():
            [name] = frappe.get_all(VERSION, filters={"preview_id": intent}, pluck="name")
            self.assertEqual(json.loads(frappe.get_doc(VERSION, name).forecast_json), preview["rows"])
        committed = self.persisted_version(name)
        for _ in range(2):
            self.assertEqual(self.success(self.call("planner", method + "save", args)),
                             {"version": name, "status": "Draft", "reused": True})
        with self.connection():
            self.assertEqual(frappe.get_all(VERSION, filters={"preview_id": intent}, pluck="name"), [name])
        self.assertEqual(self.persisted_version(name), committed)

    def test_31_persisted_history_drift_blocks_extraction_and_both_planners(self):
        from led_planning.adapters import historical_demand, material_planning, mts
        from led_planning.engine.explosion import PlanningError

        self.require_closure_stage()
        historical = self.fixtures["observations"]
        extraction = [historical[key] for key in ("company", "items", "through", "dataset")]
        baseline_name = self.fixtures["consumption"]["legacy"]["name"]
        name = self.fixtures["commitments"]["certified_order"]
        with self.connection():
            original = frappe.get_doc("Sales Order", name)
            [line] = original.items
            evidence = frappe.db.get_value(EVIDENCE, {"sales_order": name}, "name")
        route = ADAPTER + "forecast_generation."
        preview = self.success(self.call("planner", route + "preview", self.fixtures["preview_args"]))
        token = preview["preview_token"]
        from led_planning.services.forecast_version import token_claims
        with self.connection(self.fixtures["users"]["planner"]):
            intent = token_claims(token)["intent"]
        changes = (
            ("rename", "Sales Order", name, {"name": name + "-DRIFT"}),
            ("warehouse", "Sales Order Item", line.name, {"warehouse": "Stores - FOT"}),
            ("item", "Sales Order Item", line.name, {"item_code": next(i for i in historical["items"] if i != line.item_code)}),
            ("quantity", "Sales Order Item", line.name, {"stock_qty": line.stock_qty + 1}),
            ("marker", "Sales Order", name, {"custom_led_historical_order_id": None}),
            ("reopen", "Sales Order", name, {"status": "To Deliver and Bill"}),
            ("cancel", "Sales Order", name, {"docstatus": 2, "status": "Cancelled"}),
            ("company", "Sales Order", name, {"company": self.fixtures["source_revocation"]["other_company"]}),
        )

        def verify_blocked(scope_changed=False):
            with self.connection(self.fixtures["users"]["manager"]):
                mm_args, mts_args = self.planning_requests(baseline_name)
                history_errors = (frappe.ValidationError, frappe.PermissionError) if scope_changed else frappe.ValidationError
                with self.assertRaises(history_errors) as result:
                    historical_demand.read(*extraction, "evaluation")
                if isinstance(result.exception, frappe.ValidationError):
                    self.assertIn("DRIFT_DETECTED", str(result.exception))
                for build, args in ((material_planning.snapshot, mm_args), (mts.snapshot, mts_args)):
                    planning_errors = (PlanningError, frappe.PermissionError) if scope_changed else PlanningError
                    with self.assertRaises(planning_errors) as result:
                        build(*args)
                    if isinstance(result.exception, PlanningError):
                        self.assertIn("Needs Review", str(result.exception))

        for label, doctype, key, values in changes:
            with self.subTest(drift=label):
                with self.connection():
                    previous = frappe.db.get_value(doctype, key, list(values), as_dict=True)
                    self.assertIsNotNone(previous)
                    frappe.db.set_value(doctype, key, values, update_modified=False)
                    frappe.db.commit()
                try:
                    verify_blocked(scope_changed=label == "company")
                    if label == "quantity":
                        response = self.call("planner", route + "save", {"preview_token": token})
                        self.assertIn("DRIFT_DETECTED", self.denied(response))
                        with self.connection():
                            self.assertFalse(frappe.db.exists(VERSION, {"preview_id": intent}))
                finally:
                    with self.connection():
                        frappe.db.set_value(doctype, values.get("name", key), previous, update_modified=False)
                        frappe.db.commit()
        with self.connection():
            frappe.db.delete("Sales Order", {"name": name})
            frappe.db.commit()
        try:
            verify_blocked()
        finally:
            with self.connection():
                self.assertTrue(frappe.db.exists(EVIDENCE, evidence))
                original.db_insert()
                frappe.db.commit()

    def test_32_evaluation_failed_insert_rolls_back_and_retry_persists_once(self):
        from led_planning.services import forecast_evaluation as evaluation

        self.require_closure_stage()
        args = {**self.fixtures["evaluation_args"], "methods": ["ols"], "evaluation_end": "2026-07-30"}
        path = ADAPTER + "forecast_evaluation."
        insert = evaluation.insert
        before = self.snapshot()
        with self.connection():
            original = frappe.get_all(EVALUATION, fields=["name", "result_json"], order_by="name")
        inserted = []
        dispatched = []

        def after_insert(*args, **kwargs):
            doc = insert(*args, **kwargs)
            self.assertTrue(frappe.db.exists(EVALUATION, doc.name))
            inserted.append(doc.fingerprint)
            frappe.db.after_commit.add(lambda: dispatched.append(doc.name))
            frappe.throw("FEATURE01_EVALUATION_POST_INSERT_FAULT")

        with patch.object(evaluation, "insert", after_insert):
            self.assertIn("FEATURE01_EVALUATION_POST_INSERT_FAULT", self.denied(self.call("planner", path + "run", args)))
        self.assertEqual(len(inserted), 1)
        self.assertEqual(dispatched, [])
        with self.connection():
            self.assertEqual(frappe.get_all(EVALUATION, fields=["name", "result_json"], order_by="name"), original)
        self.assertEqual(self.snapshot(), before)
        result = self.success(self.call("planner", path + "run", args))
        name = result["name"]
        self.assertFalse(result["reused"])
        with self.connection():
            self.assertEqual(frappe.get_all(EVALUATION, filters={"fingerprint": inserted[0]}, pluck="name"), [name])
            stored = frappe.db.get_value(EVALUATION, name, "result_json")
        replay = self.success(self.call("planner", path + "run", args))
        self.assertEqual(replay, {**result, "reused": True})
        with self.connection():
            self.assertEqual(frappe.db.get_value(EVALUATION, name, "result_json"), stored)
        page = self.success(self.call("planner", path + "get", {"name": name, "page": 0}, "GET"))
        self.assertEqual(page["rows"], json.loads(stored)["detail"][:200])
        self.denied(self.call("unscoped", path + "get", {"name": name, "page": 0}, "GET"))
        self.denied(self.call("planner", "frappe.share.add", {
            "doctype": EVALUATION, "name": name, "user": self.fixtures["users"]["unscoped"]}))
        self.assertEqual(self.snapshot(), before)

    def test_33_submitted_marker_and_private_capability_denials(self):
        self.require_closure_stage()
        dataset = self.fixtures["observations"]["dataset"]
        name = self.fixtures["commitments"]["ordinary_open_order"]
        certified = self.fixtures["commitments"]["certified_order"]
        with self.connection():
            self.assertEqual(frappe.db.get_value("Sales Order", name, "docstatus"), 1)
            self.assertEqual(frappe.db.get_value("Sales Order", certified, "docstatus"), 1)
        before = self.snapshot()
        for args in (
            {"custom_led_demand_dataset_ref": dataset},
            {"custom_led_historical_order_id": dataset + ":2000-01-01"},
        ):
            with self.subTest(marker=args):
                self.denied(self.request("maintainer", self.resource("Sales Order", name), "PUT", args))
        self.denied(self.request("maintainer", self.resource("Sales Order", certified), "PUT", {
            "custom_led_demand_dataset_ref": "", "custom_led_historical_order_id": ""}))
        self.denied(self.call("maintainer", "led_planning.services.historical_dataset.insert",
                              {"doctype": DATASET, "values": {}, "operation": "register"}))
        self.assertEqual(self.snapshot(), before)

    def test_34_invalid_durable_provenance_denies_approval_and_consumption(self):
        from led_planning.adapters import material_planning, mts
        from led_planning.adapters.forecast import demands_from_version

        self.require_closure_stage()
        route = ADAPTER + "forecast_generation."
        preview = self.success(self.call("planner", route + "preview", self.fixtures["preview_args"]))
        draft = self.success(self.call("planner", route + "save", {"preview_token": preview["preview_token"]}))["version"]
        approved = self.fixtures["consumption"]["new"]["name"]
        for name, phase in ((draft, "approval"), (approved, "consumption")):
            with self.connection():
                doc = frappe.get_doc(VERSION, name)
                original, modified = doc.provenance_json, str(doc.modified)
                company, origin = doc.company, str(doc.forecast_origin)
            invalid = json.loads(original)
            invalid["seal"] = "0" * 64
            for persisted in (None, json.dumps(invalid)):
                with self.subTest(phase=phase, missing=persisted is None):
                    with self.connection():
                        frappe.db.set_value(VERSION, name, "provenance_json", persisted, update_modified=False)
                        frappe.db.commit()
                    try:
                        if phase == "approval":
                            before = self.persisted_version(name)
                            self.denied(self.call("manager_no_evaluation", ADAPTER + "forecast_version.approve", {
                                "version_name": name, "expected_modified": modified, "fallback_acknowledged": True}))
                            self.assertEqual(self.persisted_version(name), before)
                        else:
                            with self.connection(self.fixtures["users"]["manager"]):
                                mm_args, mts_args = self.planning_requests(name)
                                for build, args in ((demands_from_version, (name, company, origin)),
                                                    (mts.snapshot, mts_args), (material_planning.snapshot, mm_args)):
                                    with self.subTest(consumer=build.__module__):
                                        with self.assertRaises((frappe.PermissionError, frappe.ValidationError)) as result:
                                            build(*args)
                                        if isinstance(result.exception, frappe.ValidationError):
                                            self.assertIn("INVALID_PROVENANCE", str(result.exception))
                    finally:
                        with self.connection():
                            frappe.db.set_value(VERSION, name, "provenance_json", original, update_modified=False)
                            frappe.db.commit()

    def test_35_import_recovers_after_post_commit_response_failure(self):
        from led_planning.services import historical_dataset as importer
        from frappe.utils.global_search import sync_global_search

        with self.connection():
            self.assertEqual(frappe.conf.get("feature01_rehearsal_stage"), "import-retry")
        args = self.fixtures["next_positive_day"]
        dataset, day = args["dataset_version"], args["demand_date"]
        stable = dataset + ":" + day
        filters = {"custom_led_historical_order_id": stable}
        certificate = {"dataset": dataset, "demand_date": day}
        route = ADAPTER + "historical_import.import_day"
        with self.connection():
            before = frappe.db.get_value(DATASET, dataset, "import_generation")
            self.assertFalse(frappe.db.exists(EVIDENCE, certificate))
            self.assertFalse(frappe.db.exists("Sales Order", filters))
        import_day = importer.import_day
        failed = []

        def interrupted(*args, **kwargs):
            result = import_day(*args, **kwargs)

            def lost_response():
                failed.append(result["order_name"])
                raise ConnectionError("FEATURE01_IMPORT_POST_COMMIT_RESPONSE_LOST")

            frappe.db.after_commit.add(lost_response)
            return result

        with patch.object(importer, "import_day", interrupted):
            with self.assertRaisesRegex(ConnectionError, "FEATURE01_IMPORT_POST_COMMIT_RESPONSE_LOST"):
                self.call("maintainer", route, args)
        [name] = failed
        with self.connection():
            committed = frappe.get_doc("Sales Order", name)
            self.assertEqual((committed.docstatus, committed.status, committed.reserve_stock), (1, "Closed", 0))
            self.assertEqual(frappe.db.get_value(EVIDENCE, certificate, "sales_order"), name)
            self.assertEqual(frappe.db.get_value(DATASET, dataset, "import_generation"), before + 1)
            before_order = frappe.as_json(committed.as_dict())
        for _ in range(2):
            reply = self.success(self.call("maintainer", route, args))
            self.assertTrue(reply["reused"])
            self.assertEqual(reply["order_name"], name)
            self.assertEqual(reply["import_generation"], before + 1)
        with self.connection():
            self.assertEqual(frappe.get_all("Sales Order", filters=filters, pluck="name"), [name])
            self.assertEqual(frappe.db.count(EVIDENCE, certificate), 1)
            self.assertEqual(frappe.as_json(frappe.get_doc("Sales Order", name).as_dict()), before_order)
            queued = [json.loads(raw) for raw in frappe.cache.lrange("global_search_queue", 0, -1)]
            self.assertEqual(sum(row["doctype"] == "Sales Order" and row["name"] == name for row in queued), 1)
            sync_global_search()
            self.assertEqual(frappe.db.sql("SELECT COUNT(*) FROM `__global_search` WHERE doctype=%s AND name=%s",
                                           ("Sales Order", name))[0][0], 1)
            frappe.db.commit()


    def test_36_history_requires_access_to_every_line_of_the_parent_order(self):
        from led_planning.adapters import historical_demand

        self.require_closure_stage()
        dataset = self.fixtures["observations"]["dataset"]
        user = self.fixtures["users"]["planner"]
        with self.connection():
            day = frappe.get_all(EVIDENCE, filters={"dataset": dataset, "sales_order": ["is", "set"]},
                                 fields=["demand_date", "sales_order"], order_by="demand_date", limit=1)[0]
            order = frappe.get_doc("Sales Order", day.sales_order)
            [visible] = order.items
            hidden = next(item for item in self.fixtures["observations"]["items"] if item != visible.item_code)
            restricted = frappe.get_doc({"doctype": "User Permission", "user": user, "allow": "Item",
                                        "for_value": visible.item_code, "apply_to_all_doctypes": 1}).insert()
            frappe.db.commit()
        extra = None
        try:
            read = (order.company, [visible.item_code], str(day.demand_date), dataset, "evaluation")
            with self.connection(user):
                self.assertEqual(historical_demand.read(*read)["scope"]["orders"], [order.name])
                self.assertFalse(frappe.has_permission("Item", "read", doc=hidden))
            with self.connection():
                # Simulate a persisted second line on the same certified SO.
                # The permission check must reject the parent before integrity errors expose it.
                values = visible.as_dict()
                values.pop("name")
                values.update(item_code=hidden, idx=2)
                extra = frappe.get_doc(values)
                extra.name = frappe.generate_hash(length=10)
                extra.db_insert()
                frappe.db.commit()
            with self.connection(user):
                with self.assertRaises(frappe.PermissionError) as error:
                    historical_demand.read(*read)
                self.assertNotIn(hidden, str(error.exception))
                self.assertNotIn(order.name, str(error.exception))
        finally:
            with self.connection():
                if extra is not None:
                    frappe.db.delete("Sales Order Item", {"name": extra.name})
                frappe.delete_doc("User Permission", restricted.name)
                frappe.db.commit()
