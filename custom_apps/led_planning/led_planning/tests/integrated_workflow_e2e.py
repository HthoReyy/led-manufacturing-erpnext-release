"""P0-05, run from the E2E bench using its Python. All writes are rolled back."""
import json
import os
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

import frappe
from werkzeug.test import EnvironBuilder
from werkzeug.wrappers import Request

from led_planning.engine.explosion import PlanningError
from led_planning.services.replenishment import base_identity
from led_planning.tests.mts_phase2_e2e import (
    API, COMPANY, FG, SITE, assert_private_evidence_absent, historical_evidence, negative_evidence_checks,
)

USERS = {
    "Demand Planner": "led.p0.demand@example.invalid",
    "Production Planner": "led.p0.planner@example.invalid",
    "Production Manager": "led.p0.production.manager@example.invalid",
    "Purchasing Officer": "led.p0.purchasing@example.invalid",
    "Warehouse Officer": "led.p0.warehouse@example.invalid",
}
FORECAST, RUN, MR, CLAIM = "LED Forecast Version", "LED MRP Run", "Material Request", "LED Replenishment Claim"
TRACKED = (FORECAST, RUN, MR, CLAIM)
PREFERRED_FORECAST = "LED-FC-00004"
ITEM = "LED-DOWNLIGHT-12W"
STORES = "Stores - LMD"
WAREHOUSES = [FG, STORES, "Semi Finished Goods - LMD", "Work In Progress - LMD"]


def main():
    bench = Path.cwd()
    sites = bench / "sites"
    if bench.name != "led-release03-bench2" or not (sites / SITE / "site_config.json").is_file():
        raise RuntimeError("Run from the configured LED E2E bench")
    os.chdir(sites)
    frappe.init(site=SITE, sites_path=str(sites))
    frappe.connect()
    try:
        workflow = Workflow()
        workflow.run(generate_forecast=False)
        workflow.run(generate_forecast=True)
        print(f"SUMMARY {workflow.passed} PASS, 0 FAIL")
    finally:
        frappe.db.rollback()
        frappe.destroy()


class Workflow:
    def __init__(self):
        self.passed = 0
        self.today = date.fromisoformat(frappe.utils.nowdate())
        frappe.local.request = Request(EnvironBuilder(method="POST", path="/api/method").get_environ())

    def ok(self, label):
        self.passed += 1
        print("PASS", label, flush=True)

    def act_as(self, role):
        frappe.set_user(USERS[role])
        direct = {r.role for r in frappe.get_doc("User", USERS[role]).roles}
        assert direct - {"All", "Desk User"} == {f"LED {role}"}, (role, direct)
        assert "System Manager" not in frappe.get_roles()

    def api(self, cmd, **kwargs):
        from frappe.handler import execute_cmd

        frappe.local.response = frappe._dict(docs=[])
        frappe.local.form_dict = frappe._dict(kwargs)
        return execute_cmd(cmd)

    def read(self, doctype, name):
        from frappe.api.v1 import read_doc

        frappe.local.form_dict = frappe._dict()
        return read_doc(doctype, name)

    def method(self, run, name, **kwargs):
        self.api("frappe.handler.run_doc_method", dt=RUN, dn=run, method=name, args=json.dumps(kwargs))
        return frappe.response.message

    def deny(self, label, operation, error, contains=None):
        frappe.db.savepoint("p005_negative")
        try:
            operation()
        except error as exc:
            if contains:
                assert contains in str(exc), (label, str(exc))
            self.ok(label)
        else:
            raise AssertionError(label + " unexpectedly succeeded")
        finally:
            frappe.db.rollback(save_point="p005_negative")
            frappe.db.release_savepoint("p005_negative")

    def counts(self):
        return {doctype: frappe.db.count(doctype) for doctype in TRACKED}

    def existing_records(self):
        return historical_evidence(), frappe.get_all(
            FORECAST, fields=["name", "status", "forecast_json", "modified"], order_by="name")

    def run(self, *, generate_forecast):
        self.act_as("Demand Planner")
        before = self.counts()
        records = self.existing_records()
        try:
            # The API dispatcher applies actual RBAC without HTTP auto-commit.
            with patch.object(frappe.db, "commit", side_effect=AssertionError("E2E attempted to commit")):
                forecast = self.create_forecast() if generate_forecast else PREFERRED_FORECAST
                self.run_chain(forecast, generate_forecast=generate_forecast)
                expected = {**before, RUN: before[RUN] + 1, MR: before[MR] + 1, CLAIM: before[CLAIM] + 1,
                            FORECAST: before[FORECAST] + int(generate_forecast)}
                assert self.counts() == expected, (self.counts(), expected)
                self.ok("exactly one MRP Run, one MR and one Claim in the transaction")
        finally:
            frappe.db.rollback()
            after = self.counts()
            assert after == before, (before, after)
            assert self.existing_records() == records, "Existing audit or business data changed"
            self.ok(f"rollback counts before={before} after={after}; historical evidence unchanged")

    def create_forecast(self):
        existing = set(frappe.get_list(FORECAST, pluck="name"))
        generated = self.api(
            "led_planning.adapters.forecast_generation.generate_version",
            company=COMPANY, items=[ITEM], origin=str(self.today - timedelta(days=1)),
            coverage_end=str(self.today + timedelta(days=35)), save=True, reuse=False,
        )
        forecast = generated["version"]
        assert not generated["reused"] and forecast not in existing, "Forecast generator reused a committed version"
        draft = self.read(FORECAST, forecast)
        assert draft.owner == USERS["Demand Planner"] and draft.status == "Draft"
        self.api("frappe.client.save", doc=frappe.as_json({**draft.as_dict(), "status": "Approved"}))
        self.ok(f"Demand Planner generated and approved disposable Forecast {forecast}")
        return forecast

    def run_chain(self, forecast, *, generate_forecast):
        from led_planning.adapters.mts import _digest

        version = self.read(FORECAST, forecast)
        rows = json.loads(version.forecast_json)
        dates = {row["forecast_date"] for row in rows if row["item_code"] == ITEM}
        assert version.status == "Approved" and version.company == COMPANY
        assert {str(self.today + timedelta(days=i)) for i in range(1, 15)} <= dates
        self.ok(f"Demand Planner handed off Approved Forecast {forecast} with 14-day coverage")
        values = {
            "company": COMPANY, "as_of_date": str(self.today), "horizon_days": 28,
            "inputs": {"warehouses": WAREHOUSES, "mts": {"forecast_version": forecast, "fg_warehouse": FG,
                       "items": [ITEM], "stale_policy": "drop_past_targets"}},
        }
        self.act_as("Production Planner")
        preview = self.api(API + "preview", **values)
        decision = preview["mts"]["items"][0]
        assert decision["item"] == ITEM and decision["status"] == "Ready"
        assert Decimal(decision["new_replenishment_qty"]) > 0
        assert Decimal(decision["scheduled_receipts"]) == Decimal(decision["submitted_request_coverage"]) == 0
        self.ok(f"Production Planner Preview Ready, replenishment {decision['new_replenishment_qty']}")

        if not generate_forecast:
            self.check_planning_denials(values)
        else:
            self.check_changed_forecast(version, preview["snapshot_digest"], values)
        transfer = self.api(API + "create_mrp", snapshot_digest=preview["snapshot_digest"], **values)
        run = self.read(RUN, transfer["run"])
        snapshot, result = json.loads(run.snapshot_json), json.loads(run.result_json)
        assert run.status == "Calculated" and run.owner == USERS["Production Planner"]
        assert _digest(snapshot) == preview["snapshot_digest"]
        assert result["mts"] == preview["mts"] == transfer["mts"]
        assert snapshot["forecast_version"]["name"] == forecast and snapshot["warehouses"] == WAREHOUSES
        assert snapshot["available_stock"][ITEM] == "0"
        assert not snapshot["supplies"]
        assert len(snapshot["demands"]) == 1
        assert Decimal(snapshot["demands"][0]["qty"]) == Decimal(decision["new_replenishment_qty"])
        for payload in (preview, transfer, snapshot, result):
            assert_private_evidence_absent(payload)
        self.ok(f"Production Planner transferred to {run.name}, digest matched and no receipt was counted twice")

        recs = result["recommendations"]
        eligible = [(idx, rec) for idx, rec in enumerate(recs) if rec["action"] == "Purchase"
                    and rec["demand_id"] == snapshot["demands"][0]["id"] and Decimal(rec["qty"]) > 0
                    and rec["date"] >= values["as_of_date"]
                    and not frappe.db.exists(CLAIM, {"base_key": base_identity(COMPANY, rec, STORES), "state": "Active"})]
        assert len(eligible) >= 2, "No distinct, unclaimed Purchase recommendations for draft and reject checks"
        (index, rec), (reject_index, _) = eligible[:2]
        approve = lambda: self.method(run.name, "review_recommendation", recommendation_index=index, decision="Approved")
        draft = lambda: self.method(run.name, "create_recommendation_draft", recommendation_index=index, warehouse=STORES)
        self.deny("Production Planner cannot approve", approve, frappe.PermissionError)
        forged_review = json.dumps({str(index): {"status": "Approved", "history": []}})
        self.deny("Production Planner cannot forge approval through document save", lambda: self.api(
            "frappe.client.save", doc=frappe.as_json({**run.as_dict(), "review_json": forged_review})),
            frappe.ValidationError, "cannot be edited manually")
        self.deny("Pending recommendation cannot create a Draft", draft, frappe.ValidationError, "Approve")
        self.act_as("Production Manager")
        self.deny("Invalid approval decision rejected", lambda: self.method(
            run.name, "review_recommendation", recommendation_index=index, decision="Invalid"),
            frappe.ValidationError, "Invalid review decision")
        assert approve()["status"] == "Approved"
        rejected = self.method(run.name, "review_recommendation", recommendation_index=reject_index, decision="Rejected")
        assert rejected["status"] == "Rejected"
        self.ok(f"Production Manager approved Purchase {rec['item']} {rec['qty']} and rejected another recommendation")
        self.deny("Production Manager cannot create a new MR Draft", draft, frappe.PermissionError)
        self.act_as("Production Planner")
        self.deny("Rejected recommendation cannot create a Draft", lambda: self.method(
            run.name, "create_recommendation_draft", recommendation_index=reject_index, warehouse=STORES),
            frappe.ValidationError, "Approve")
        self.deny("Draft warehouse outside snapshot denied", lambda: self.method(
            run.name, "create_recommendation_draft", recommendation_index=index, warehouse="__outside_snapshot__"),
            frappe.ValidationError, "warehouse included")

        created = draft()
        assert created["doctype"] == MR and not created["existing"]
        native = self.read(MR, created["name"])
        claims = self.api("frappe.client.get_list", doctype=CLAIM, filters={
            "native_doctype": MR, "native_name": native.name, "state": "Active"}, fields=["name"])
        assert len(claims) == 1
        claim = self.read(CLAIM, claims[0]["name"])
        review = json.loads(self.read(RUN, run.name).review_json)[str(index)]
        self.check_linkage(native, claim, rec, run.name, index, review)
        self.ok(f"Production Planner created Purchase MR {native.name} and Claim {claim.name}, {rec['item']} × {rec['qty']}")

        counts = self.counts()
        retried = draft()
        assert retried["existing"] and retried["name"] == native.name and self.counts() == counts
        assert self.read(CLAIM, claim.name).native_name == native.name
        self.ok("retry returned the same draft and claim counts stayed unchanged")
        if not generate_forecast:
            self.check_changed_draft(native, draft)
        self.check_handoff(native.name, run.name, index)

    def check_linkage(self, native, claim, rec, run, index, review):
        assert native.owner == USERS["Production Planner"] and native.docstatus == 0
        assert native.company == claim.company == COMPANY and native.material_request_type == claim.action == "Purchase"
        assert len(native.items) == 1
        line = native.items[0]
        assert line.item_code == claim.item_code == rec["item"] and line.warehouse == claim.warehouse == STORES
        assert str(line.schedule_date) == str(claim.requirement_date) == rec["date"]
        assert Decimal(str(line.stock_qty)) == Decimal(str(claim.covered_qty)) == Decimal(rec["qty"])
        assert claim.source_run == run and claim.recommendation_index == index and claim.demand_id == rec["demand_id"]
        assert claim.native_name == native.name and claim.base_key == base_identity(COMPANY, rec, STORES)
        assert review["draft"] == native.name and review["status"] == "Approved"
        assert any(row["decision"] == "Approved" and row["user"] == USERS["Production Manager"]
                   for row in review["history"])

    def check_planning_denials(self, values):
        preview = lambda: self.api(API + "preview", **values)
        self.act_as("Demand Planner")
        self.deny("Demand Planner cannot run MTS", preview, frappe.PermissionError)
        self.act_as("Production Planner")
        self.deny("Unknown Company is rejected", lambda: self.api(API + "preview",
                 **{**values, "company": "__outside_company__"}), frappe.PermissionError)
        self.deny("Stale digest rejected before Transfer", lambda: self.api(
            API + "create_mrp", snapshot_digest="invalid", **values), frappe.ValidationError, "changed since preview")
        negative_evidence_checks(preview, self.ok)
        ledger = frappe.db.get_value("Stock Ledger Entry", {}, "name")
        assert ledger
        self.deny("Planner cannot read raw SLE", lambda: self.read("Stock Ledger Entry", ledger), frappe.PermissionError)
        self.deny("Planner cannot read historical MRP evidence", lambda: self.read(RUN, "LED-MRP-00007"),
                 frappe.PermissionError)

    def check_changed_forecast(self, version, digest, values):
        frappe.db.savepoint("p005_forecast")
        try:
            self.act_as("Demand Planner")
            self.deny("Approved Forecast origin remains immutable", lambda: self.api(
                "frappe.client.save", doc=frappe.as_json({**version.as_dict(), "forecast_origin": str(self.today)})),
                frappe.ValidationError, "immutable")
            self.api("frappe.client.save", doc=frappe.as_json({**version.as_dict(), "status": "Superseded"}))
            self.act_as("Production Planner")
            self.deny("Forecast changed after Preview rejects Transfer", lambda: self.api(
                API + "create_mrp", snapshot_digest=digest, **values), PlanningError, "must be Approved")
        finally:
            frappe.db.rollback(save_point="p005_forecast")
            frappe.db.release_savepoint("p005_forecast")

    def check_changed_draft(self, native, retry):
        frappe.db.savepoint("p005_draft")
        try:
            modified = self.read(MR, native.name)
            modified.items[0].qty += 1
            self.api("frappe.client.save", doc=frappe.as_json(modified.as_dict()))
            self.deny("Edited Draft is not reused or duplicated", retry, frappe.ValidationError, "changed")
        finally:
            frappe.db.rollback(save_point="p005_draft")
            frappe.db.release_savepoint("p005_draft")

    def check_handoff(self, native, run, index):
        self.act_as("Purchasing Officer")
        assert self.read(MR, native).material_request_type == "Purchase"
        assert frappe.has_permission("Purchase Order", ptype="create")
        self.deny("Purchasing Officer cannot approve MRP", lambda: self.method(
            run, "review_recommendation", recommendation_index=index, decision="Approved"), frappe.PermissionError)
        self.ok("Purchasing Officer received the Purchase MR Draft")
        self.act_as("Warehouse Officer")
        self.deny("Warehouse Officer cannot create from MRP", lambda: self.method(
            run, "create_recommendation_draft", recommendation_index=index, warehouse=STORES), frappe.PermissionError)
        assert not frappe.has_permission(MR, ptype="submit", doc=native)
        assert not frappe.has_permission("Purchase Order", ptype="create")
        assert frappe.has_permission("Stock Entry", ptype="submit") and frappe.has_permission("Purchase Receipt", ptype="submit")
        self.ok("Warehouse Officer has native warehouse permissions without MRP or purchasing authority")


if __name__ == "__main__":
    main()
