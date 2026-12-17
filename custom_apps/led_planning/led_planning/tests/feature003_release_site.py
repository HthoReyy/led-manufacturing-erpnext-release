"""Actual fenced operational release on a normally approved isolated Forecast.

Preparation and manager review are distinct committed requests. Only the private
isolated candidate context admits the default-disabled source profile. Native
creation uses the ordinary service, native validation and actor permissions.
"""
from contextlib import contextmanager
import json
import time
from unittest.mock import patch

import frappe

from led_planning.services import release_control as control, release_sources as sources
from led_planning.tests.feature003_isolation import assert_isolated_site


def commit_request():
    """End the outer test request and start its next independent connection."""
    assert sources.current() is None, "Never commit inside a business release boundary"
    frappe.db.commit()
    frappe.db.close()
    frappe.connect(set_admin_as_user=False)


def prepare(forecast, item="LED-DOWNLIGHT-9W"):
    identity = assert_isolated_site()
    frappe.set_user("Administrator")
    forecast_doc = frappe.get_doc("LED Forecast Version", forecast)
    forecast_doc.check_permission("read")
    assert forecast_doc.status == "Approved", "Normal forecast approval is required"
    inputs = {"warehouses": ["Finished Goods - LMD"], "mts": {
        "forecast_version": forecast, "items": [item], "fg_warehouse": "Finished Goods - LMD",
        "stale_policy": "drop_past_targets", "default_policy": {
            "review_days": 1, "lead_days": 14, "order_multiple": 1,
            "safety_stock": {"type": "fixed", "qty": 0}}}}
    run = frappe.get_doc({"doctype": "LED MRP Run", "title": "F003 isolated native chain",
        "mode": "ERPNext", "company": forecast_doc.company,
        "as_of_date": frappe.utils.nowdate(), "horizon_days": 28, "input_json": json.dumps(inputs)})
    run.insert()
    result = run.execute_planning()
    recs = result["recommendations"]
    assert 1 <= len(recs) <= 50, "Fixture exceeds the bounded release batch"
    commit_request()  # Planning request ends; never inside a release boundary.
    return {"site": identity["site"], "forecast": forecast, "run": run.name,
            "recommendations": recs, "snapshot": json.loads(run.snapshot_json)}


def release(run_name):
    assert_isolated_site()
    frappe.set_user("Administrator")
    measurements = []
    original = sources.boundary

    @contextmanager
    def measured(company, **kwargs):
        started = time.monotonic()
        with original(company, **kwargs) as proof:
            yield proof
        measurements.append({"proof": proof, "started": started})

    def finish_request():
        commit_request()
        if measurements:
            measurements[-1]["proof"].metrics["complete_request_seconds"] = (
                time.monotonic() - measurements[-1]["started"])

    def request(fn):
        try:
            with sources.candidate_profile(), patch.object(sources, "boundary", measured):
                output = fn()
            finish_request()
            return output
        except BaseException:
            frappe.db.rollback()
            raise

    run = frappe.get_doc("LED MRP Run", run_name)
    current = control.status(run.company)
    activation = request(lambda: control.activate(run.name, current["revision"], str(run.modified)))
    revision = activation["revision"]
    run.reload()
    indexes = list(range(len(json.loads(run.result_json)["recommendations"])))
    for index in indexes:
        run.reload()
        request(lambda index=index: run.review_recommendation(index, "Approved", revision))
    run.reload()
    # Service invocation exercises the complete selected batch and real native
    # permissions. Public single-row routes have separate direct-route checks.
    outputs = request(lambda: control.issue(run, indexes, "Finished Goods - LMD", revision))
    committed = {kind: frappe.db.count(kind) for kind in (
        "Material Request", "LED Replenishment Claim", "LED MTS Allocation")}
    frappe.db.rollback()
    run.reload()
    retry = control.issue(run, indexes, "Finished Goods - LMD", revision)
    assert all(row["existing"] for row in retry)
    assert [row["name"] for row in retry] == [row["name"] for row in outputs]
    frappe.db.rollback()
    assert committed == {kind: frappe.db.count(kind) for kind in committed}, "Retry created new coverage"
    authority = frappe.get_doc("LED Operational Release", run.company)
    manifest = json.loads(authority.issued_manifest_json)
    return {"run": run_name, "revision": revision, "activation": activation,
        "outputs": outputs, "manifest": manifest, "retry": "same committed exact native links; no new writes",
        "counts": committed, "pass": len(outputs) + 2, "fail": 0, "error": 0, "skip": 0,
        "measurements": [row["proof"].metrics for row in measurements],
        "scope": "real isolated MTS calculation, fenced activation/review/batch MR issuance and lost-response retry; Administrator actor"}


def replan_and_transition(source_run, replan_name=None):
    """Replan unchanged inputs as Planner, conserve the completed prior domain."""
    assert_isolated_site()
    frappe.set_user("led.f003.planner@example.invalid")
    source = frappe.get_doc("LED MRP Run", source_run)
    source.check_permission("read")
    before = {kind: frappe.db.count(kind) for kind in (
        "Material Request", "LED Replenishment Claim", "Stock Ledger Entry")}
    if replan_name:
        run = frappe.get_doc("LED MRP Run", replan_name)
        run.check_permission("read")
        assert run.input_json == source.input_json and run.status == "Calculated"
        result = json.loads(run.result_json)
    else:
        run = frappe.get_doc({"doctype": "LED MRP Run", "title": "F003 native completion replan",
            "mode": source.mode, "company": source.company, "as_of_date": frappe.utils.nowdate(),
            "horizon_days": source.horizon_days, "input_json": source.input_json})
        run.insert()
        result = run.execute_planning()
    snapshot = json.loads(run.snapshot_json)
    decision = snapshot["mts"]["items"][0]
    assert decision["status"] == "Ready"
    assert not result["recommendations"], "Completed native stock was not netted exactly once"
    assert str(decision["new_replenishment_qty"]) in ("0", "0.0", "0.000")
    commit_request()
    after = {kind: frappe.db.count(kind) for kind in before}
    assert before == after, "Read-only replanning created native coverage or stock"
    frappe.db.rollback()
    frappe.set_user("led.f003.manager@example.invalid")
    run.reload()
    status = control.status(run.company)
    try:
        with sources.candidate_profile():
            activation = control.activate(run.name, status["revision"], str(run.modified))
        commit_request()
    except BaseException:
        frappe.db.rollback()
        raise
    authority = frappe.get_doc("LED Operational Release", run.company)
    latest = json.loads(authority.history_json)[-1]
    assert len(latest["conservation"]) == 15
    assert len(latest["previous_issued"]) == 15
    assert not json.loads(authority.issued_manifest_json)
    return {"source_run": source_run, "replan": run.name, "actor": "led.f003.planner@example.invalid",
        "decision": decision, "recommendations": len(result["recommendations"]),
        "before_counts": before, "after_counts": after, "activation": activation,
        "terminal_conservation": latest["conservation"], "previous_manifest": latest["previous_issued"],
        "pass": 4, "fail": 0, "error": 0, "skip": 0}


def faults_and_incremental(run_name):
    """Real service faults, exact rollback, incremental self-output and retry."""
    from led_planning.services import stock_quantity
    assert_isolated_site()
    frappe.set_user("Administrator")
    run = frappe.get_doc("LED MRP Run", run_name)
    state = control.status(run.company)
    with sources.candidate_profile():
        activation = control.activate(run.name, state["revision"], str(run.modified))
    commit_request()
    revision = activation["revision"]
    indexes = list(range(len(json.loads(run.result_json)["recommendations"])))
    with sources.candidate_profile():
        def approve():
            return [run._review_recommendation_legacy(index, "Approved") for index in indexes]
        control.review(run, indexes, "Approved", revision, approve)
    commit_request()

    def counts():
        return {kind: frappe.db.count(kind) for kind in (
            "Material Request", "Material Request Item", "LED Replenishment Claim", "LED MTS Allocation")}
    baseline = counts()
    run.reload()
    review_before = run.review_json
    authority_before = frappe.db.get_value(control.DOCTYPE, run.company, "issued_manifest_json")
    frappe.db.rollback()
    cases = []

    class Injected(RuntimeError):
        pass

    def issue():
        run.reload()
        with sources.candidate_profile():
            return control.issue(run, indexes, "Finished Goods - LMD", revision)

    def negative(name, context):
        try:
            with context:
                issue()
        except Injected:
            pass
        else:
            raise AssertionError("Fault was not reached: " + name)
        frappe.db.rollback()
        # Read committed state on an independent connection after rollback.
        writer = frappe.local.db
        frappe.connect(set_admin_as_user=False)
        reader = frappe.local.db
        try:
            reader.begin(read_only=True)
            assert counts() == baseline, name + " left orphan native coverage"
            assert frappe.db.get_value("LED MRP Run", run.name, "review_json") == review_before
            assert frappe.db.get_value(control.DOCTYPE, run.company, "issued_manifest_json") == authority_before
        finally:
            reader.close(); frappe.local.db = writer
        cases.append({"name": name, "result": "pass", "independent_committed_counts": baseline})

    real_verify = stock_quantity.verify_request
    def after_native(*args, **kwargs):
        real_verify(*args, **kwargs)
        raise Injected("after native insert before Claim link")
    negative("failure after native insert rolls back Draft and Claim",
             patch.object(stock_quantity, "verify_request", after_native))
    negative("failure after Claim link before review save rolls back whole request",
             patch.object(run, "_save_internal", side_effect=Injected("review save")))
    original_store = run._store_recommendation_draft
    calls = []
    def later(*args, **kwargs):
        calls.append(1)
        if len(calls) == 2:
            raise Injected("second row")
        return original_store(*args, **kwargs)
    negative("later batch-row failure removes earlier staged Draft Claim and review",
             patch.object(run, "_store_recommendation_draft", later))
    negative("failure at manifest save rolls back all native and review writes",
             patch.object(control, "_save", side_effect=Injected("manifest save")))

    run.reload()
    with sources.candidate_profile():
        first = control.issue(run, [indexes[0]], "Finished Goods - LMD", revision)
    commit_request()
    run.reload()
    with sources.candidate_profile():
        remaining = control.issue(run, indexes, "Finished Goods - LMD", revision)
    commit_request()
    manifest = json.loads(frappe.db.get_value(control.DOCTYPE, run.company, "issued_manifest_json"))
    assert len(manifest) == len(indexes)
    assert remaining[0]["name"] == first[0]["name"] and remaining[0]["existing"]
    committed = counts()
    frappe.db.rollback()
    run.reload()
    exact = control.issue(run, indexes, "Finished Goods - LMD", revision)
    assert all(row["existing"] for row in exact) and counts() == committed
    frappe.db.rollback()
    cases.append({"name": "separate batches normalize only exact unchanged owned Drafts", "result": "pass"})
    cases.append({"name": "mixed existing/new selection and lost-response retry create each obligation once", "result": "pass"})
    return {"run": run.name, "revision": revision, "activation": activation, "cases": cases,
        "manifest": manifest, "before_counts": baseline, "after_counts": committed,
        "pass": len(cases), "fail": 0, "error": 0, "skip": 0}


def reject_nonterminal_successor():
    assert_isolated_site()
    frappe.set_user("Administrator")
    before = control.status("LED Manufacturing Demo")
    manifest = frappe.db.get_value(control.DOCTYPE, "LED Manufacturing Demo", "issued_manifest_json")
    assert any(frappe.db.get_value("Material Request", row["material_request"], "docstatus") == 0
               for row in json.loads(manifest)), "The expected unresolved fixture is absent"
    frappe.db.rollback()
    try:
        with sources.candidate_profile():
            control.activate("LED-MRP-00018", before["revision"])
    except frappe.ValidationError as error:
        message = str(error)
        assert "Needs Review" in message or "replan" in message, message
    else:
        raise AssertionError("Unresolved successor transition succeeded")
    frappe.db.rollback()
    after = control.status("LED Manufacturing Demo")
    assert after == before
    assert frappe.db.get_value(control.DOCTYPE, "LED Manufacturing Demo", "issued_manifest_json") == manifest
    return {"pass": 1, "fail": 0, "error": 0, "skip": 0, "before": before, "after": after,
        "message": message, "case": "unresolved current Draft obligations block a successor; authority and manifest unchanged"}
