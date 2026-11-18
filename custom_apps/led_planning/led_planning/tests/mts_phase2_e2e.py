"""Exercise Phase 2 on the existing E2E records, with a rollback on every exit."""
import json
import os
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

import frappe
from werkzeug.test import EnvironBuilder
from werkzeug.wrappers import Request

SITE = "led-e2e-test.localhost"
PLANNER = "led.p0.planner@example.invalid"
DEMAND = "led.p0.demand@example.invalid"
COMPANY = "LED Manufacturing Demo"
FG = "Finished Goods - LMD"
API = "led_planning.adapters.mts."


def main():
    bench = Path.cwd()
    if bench.name != "led-release03-bench2" or not (bench / "sites" / SITE / "site_config.json").is_file():
        raise RuntimeError("Run from the configured LED E2E bench")
    os.chdir(bench / "sites")
    frappe.init(site=SITE, sites_path=str(bench / "sites"))
    frappe.connect()
    try:
        check()
    finally:
        frappe.db.rollback()
        frappe.destroy()


def check():
    from frappe.api.v1 import read_doc
    from frappe.handler import execute_cmd
    from led_planning.adapters.mts import _digest

    frappe.set_user(PLANNER)
    failures, passed = [], []

    def passed_check(label):
        passed.append(label)
        print("PASS", label)

    before = historical_evidence()
    runs_before = frappe.db.count("LED MRP Run")
    claims_before = frappe.db.count("LED Replenishment Claim")
    ledger = frappe.get_all("Stock Ledger Entry", pluck="name", limit=1)[0]
    other_company = frappe.db.get_value("Company", {"name": ["!=", COMPANY]}, "name")
    other_warehouse = frappe.db.get_value("Warehouse", {"company": ["!=", COMPANY], "is_group": 0}, "name")
    excluded_warehouse = other_warehouse or frappe.db.get_value(
        "Warehouse", {"company": COMPANY, "is_group": 1}, "name")
    frappe.local.request = Request(EnvironBuilder(method="POST", path="/api/method").get_environ())
    values = {
        "company": COMPANY, "as_of_date": frappe.utils.nowdate(), "horizon_days": 28,
        "inputs": {
            "warehouses": [FG, "Stores - LMD", "Semi Finished Goods - LMD", "Work In Progress - LMD"],
            "mts": {"forecast_version": "LED-FC-00004", "fg_warehouse": FG, "items": ["LED-DOWNLIGHT-12W"],
                    "stale_policy": "drop_past_targets"},
        },
    }

    def api(cmd, **kwargs):
        frappe.local.form_dict = frappe._dict(kwargs)
        return execute_cmd(cmd)

    def deny(label, call, expected=frappe.PermissionError):
        try:
            call()
        except expected:
            passed_check(label)
        else:
            failures.append(label + " unexpectedly allowed")

    frappe.set_user(DEMAND)
    deny("Demand Planner preview", lambda: api(API + "preview", **values))
    deny("Demand Planner transfer", lambda: api(API + "create_mrp", snapshot_digest="invalid", **values))
    frappe.set_user(PLANNER)
    deny("Planner unknown company boundary",
         lambda: api(API + "preview", **{**values, "company": "__outside_company__"}))
    if other_company:
        deny("Planner cross-company forecast boundary",
             lambda: api(API + "preview", **{**values, "company": other_company}))
    other_inputs = {**values["inputs"], "warehouses": [FG, excluded_warehouse or "__outside_warehouse__"]}
    deny("Planner warehouse boundary", lambda: api(API + "preview", **{**values, "inputs": other_inputs}),
         expected=(frappe.PermissionError, frappe.DoesNotExistError))

    frappe.local.form_dict = frappe._dict()
    deny("Planner direct SLE REST read", lambda: read_doc("Stock Ledger Entry", ledger))
    deny("Planner cannot call internal purchase reconciler",
         lambda: api("led_planning.adapters.purchase_lineage.reconcile_purchase_request"))
    deny("Planner cannot call internal manufacturing reconciler",
         lambda: api("led_planning.adapters.mts_lineage.reconcile_completed_request"))
    deny("Planner cannot call internal approval verifier",
         lambda: api("led_planning.services.mts_claim_approval._verify_settled_approval"))
    sources = frappe.get_all("LED Replenishment Claim", filters={"state": "Active"}, pluck="source_run")
    protected = sorted({name for name in sources if name and not readable_run(name)})
    for name in protected:
        frappe.local.form_dict = frappe._dict()
        deny("protected approval source REST read " + name, lambda: read_doc("LED MRP Run", name))
        deny("protected approval source form load " + name,
             lambda: api("frappe.desk.form.load.getdoc", doctype="LED MRP Run", name=name))
    assert "LED-MRP-00007" in protected
    listed = frappe.get_list("LED MRP Run", filters={"name": ["in", protected]},
                             fields=["name", "snapshot_json", "result_json"]) if protected else []
    assert not listed, "Protected source evidence appeared in list API"
    if protected:
        passed_check("protected approval sources excluded from listing")
    report = api("frappe.desk.reportview.get", doctype="LED MRP Run",
                 filters=json.dumps({"name": ["in", protected]}), fields=json.dumps(["name", "snapshot_json", "result_json"]))
    report_rows = report["values"] if isinstance(report, dict) else report
    assert not report_rows, "Protected source evidence appeared in Report View"
    passed_check("protected approval source excluded from Report View")

    preview = None
    try:
        preview = api(API + "preview", **values)
        assert preview["mts"]["lineage_summary"]["settled_purchase_requests"] == 11
        assert preview["mts"]["lineage_summary"]["settled_manufacturing_requests"] == 2
        passed_check(f"real Planner preview, {preview['recommendation_count']} recommendations")
    except (frappe.PermissionError, frappe.ValidationError) as exc:
        failures.append(f"real Planner preview: {type(exc).__name__}: {exc}")
    negative_evidence_checks(lambda: api(API + "preview", **values), passed_check)
    deny("stale digest rejected before insert",
         lambda: api(API + "create_mrp", snapshot_digest="invalid", **values), expected=frappe.ValidationError)
    assert frappe.db.count("LED MRP Run") == runs_before
    try:
        transfer = api(API + "create_mrp", snapshot_digest=preview["snapshot_digest"] if preview else "invalid",
                       **values)
        assert preview is not None, "Transfer accepted without a valid preview digest"
        frappe.local.form_dict = frappe._dict()
        doc = read_doc("LED MRP Run", transfer["run"])
        snapshot = json.loads(doc.snapshot_json)
        assert doc.status == "Calculated" and _digest(snapshot) == preview["snapshot_digest"]
        assert json.loads(doc.result_json)["mts"] == preview["mts"] == transfer["mts"]
        for payload in (preview, transfer, snapshot, json.loads(doc.result_json)):
            assert_private_evidence_absent(payload)
        passed_check("Planner payloads contain no raw reconciliation evidence")
        item = preview["mts"]["items"][0]
        assert Decimal(item["submitted_request_coverage"]) == Decimal(item["scheduled_receipts"]) == 0
        assert snapshot["available_stock"][item["item"]] == "0"
        assert not snapshot["supplies"], "Settled receipts reappeared as supply"
        assert len({d["id"] for d in snapshot["demands"]}) == len(snapshot["demands"])
        assert frappe.db.count("LED Replenishment Claim") == claims_before
        assert historical_evidence(exclude_run=doc.name) == before
        passed_check("no duplicate claim, demand or receipt supply")
        passed_check("real Planner transfer, calculated run and matching digest")
    except (frappe.PermissionError, frappe.ValidationError) as exc:
        failures.append(f"real Planner transfer: {type(exc).__name__}: {exc}")
    finally:
        frappe.db.rollback()
    assert frappe.db.count("LED MRP Run") == runs_before
    assert frappe.db.count("LED Replenishment Claim") == claims_before
    assert historical_evidence() == before
    passed_check("historical evidence and business records unchanged after rollback")
    print(f"SUMMARY {len(passed)} PASS, {len(failures)} FAIL")
    for issue in failures:
        print("FAIL", issue)
    if failures:
        raise SystemExit(1)


def historical_evidence(exclude_run=None):
    records = {}
    for doctype in ("LED MRP Run", "LED Replenishment Claim", "Material Request", "Purchase Order",
                    "Purchase Receipt", "Work Order", "Stock Entry", "Stock Ledger Entry"):
        fields = ["name", "modified", "docstatus"]
        if doctype == "LED MRP Run":
            fields += ["snapshot_json", "result_json", "review_json"]
        if doctype == "LED Replenishment Claim":
            fields += ["identity_key", "source_run", "native_name", "state", "covered_qty"]
        if doctype == "Stock Ledger Entry":
            fields += ["voucher_no", "voucher_detail_no", "actual_qty"]
        filters = {"name": ["!=", exclude_run]} if exclude_run and doctype == "LED MRP Run" else {}
        records[doctype] = frappe.get_all(doctype, fields=fields, filters=filters, order_by="name")
    return records


def assert_private_evidence_absent(value):
    if isinstance(value, dict):
        assert not ({"ledger", "approval_digest", "purchase_reconciliation", "manufacturing_reconciliation",
                     "completed_manufacturing_requests", "deliveries", "lineage"} & value.keys())
        for child in value.values():
            assert_private_evidence_absent(child)
    elif isinstance(value, list):
        for child in value:
            assert_private_evidence_absent(child)


def negative_evidence_checks(call, passed_check):
    """Fault injection at the read boundary, using E2E records without writing them."""
    sql, get_all = frappe.db.sql, frappe.get_all

    def expect_review(label):
        try:
            call()
        except frappe.ValidationError as exc:
            assert "Needs Review" in str(exc)
            passed_check(label)
        else:
            raise AssertionError(label + " unexpectedly allowed")

    for fault in ("missing Claim", "missing source run", "wrong approval", "wrong purchase ledger",
                  "missing manufacture ledger"):
        def check_sql(query, *args, **kwargs):
            rows = sql(query, *args, **kwargs)
            if "JOIN `tabLED MRP Run`" in query:
                if fault == "missing source run":
                    return []
                if fault == "wrong approval" and rows:
                    rows[0].approval_status = "Rejected"
            return rows

        def check_rows(doctype, *args, **kwargs):
            rows = get_all(doctype, *args, **kwargs)
            filters = kwargs.get("filters") or {}
            if fault == "missing Claim" and doctype == "LED Replenishment Claim" and "native_name" in filters:
                return []
            if doctype == "Stock Ledger Entry":
                if fault == "wrong purchase ledger" and filters.get("voucher_type") == "Purchase Receipt" and rows:
                    rows[0].actual_qty = 0
                if fault == "missing manufacture ledger" and filters.get("voucher_type") == "Stock Entry":
                    return []
            return rows

        with patch.object(frappe.db, "sql", side_effect=check_sql), patch.object(frappe, "get_all", side_effect=check_rows):
            expect_review(fault + " denied")


def readable_run(name):
    try:
        return frappe.has_permission("LED MRP Run", ptype="read", doc=name)
    except frappe.PermissionError:
        return False


if __name__ == "__main__":
    main()
