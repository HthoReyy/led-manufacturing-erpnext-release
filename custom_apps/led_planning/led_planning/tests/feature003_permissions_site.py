"""Actual native role/source/target negatives and immutable-link retries."""
from datetime import timedelta
import json

import frappe

from led_planning.services import release_control as control, release_sources as sources
from led_planning.tests.feature003_isolation import assert_isolated_site
from led_planning.tests.feature003_release_site import commit_request


def run():
    assert_isolated_site()
    frappe.set_user("Administrator")
    generic = frappe.get_doc({"doctype": "LED MRP Run", "title": "F003 denied operational what-if",
        "company": "LED Manufacturing Demo", "mode": "ERPNext", "as_of_date": frappe.utils.nowdate(),
        "horizon_days": 28, "input_json": json.dumps({"warehouses": ["Finished Goods - LMD"],
            "demands": [{"id": "F003-WHATIF", "item": "LED-DOWNLIGHT-9W", "qty": "1",
                "date": str(frappe.utils.getdate() + timedelta(days=21))}]})})
    generic.insert(); result = generic.execute_planning()
    assert result["recommendations"]
    commit_request()
    operational = "LED-MRP-00020"
    cases = []
    kinds = ("Material Request", "Material Request Item", "LED Replenishment Claim", "LED Operational Release")
    counts = lambda: {kind: frappe.db.count(kind) for kind in kinds}
    baseline = counts(); frappe.db.rollback()

    def check(name, actor, call, exception=None):
        frappe.set_user(actor)
        try:
            if exception:
                try: call()
                except exception: pass
                else: raise AssertionError("Expected denial: " + name)
            else: call()
            cases.append({"name": name, "result": "pass", "actor": frappe.session.user})
        finally:
            frappe.db.rollback(); frappe.set_user("Administrator")
            assert counts() == baseline, name + " created or replaced native coverage"
            frappe.db.rollback()

    planner = "led.f003.planner@example.invalid"
    manager = "led.f003.manager@example.invalid"
    auditor = "led.f003.auditor@example.invalid"
    check("Planner cannot self-approve", planner,
        lambda: frappe.get_doc("LED MRP Run", generic.name).review_recommendation(0, "Approved", 3), frappe.PermissionError)
    check("Reviewer without native MR Create cannot create", manager,
        lambda: frappe.get_doc("LED MRP Run", generic.name).create_recommendation_draft(0, "Finished Goods - LMD", 3), frappe.PermissionError)
    def legacy_readonly():
        # Explicit legacy fixture, wholly rolled back. Ordinary Administrator
        # document inserts create it; no permission-bypass flag is used.
        from led_planning.services import replenishment, stock_quantity
        doc = frappe.get_doc("LED MRP Run", generic.name)
        rec = json.loads(doc.result_json)["recommendations"][0]
        doc.review_recommendation(0, "Approved")
        line = stock_quantity.canonical_line(rec["item"], rec["qty"], "Finished Goods - LMD", rec["date"])
        mr = frappe.get_doc({"doctype": "Material Request", "__islocal": 1, "company": doc.company,
            "material_request_type": rec["action"], "schedule_date": rec["date"], "items": [line]})
        stock_quantity.prepare_request(mr, rec["qty"]); mr.insert()
        stock_quantity.verify_request(mr, rec["qty"])
        frappe.get_doc({"doctype": "LED Replenishment Claim", "identity_key": replenishment._hash({"fixture": generic.name}),
            "base_key": replenishment.base_identity(doc.company, rec, "Finished Goods - LMD"),
            "company": doc.company, "action": rec["action"], "item_code": rec["item"],
            "warehouse": "Finished Goods - LMD", "requirement_date": rec["date"], "demand_id": rec["demand_id"],
            "covered_qty": float(rec["qty"]), "source_run": doc.name, "recommendation_index": 0,
            "native_doctype": "Material Request", "native_name": mr.name, "state": "Active"}).insert()
        reviews = json.loads(doc.review_json); reviews["0"]["draft"] = mr.name
        doc.review_json = frappe.as_json(reviews); doc._save_internal()
        staged_counts = counts(); before_review = doc.review_json
        frappe.set_user(manager)
        assert not frappe.has_permission("Material Request", ptype="create")
        out = control.issue(doc, [0], "Finished Goods - LMD")
        assert out[0]["existing"] and out[0]["name"] == mr.name
        assert counts() == staged_counts and frappe.db.get_value("LED MRP Run", doc.name, "review_json") == before_review
    check("Reviewer without native Create can inspect an exact canonical legacy Draft without writes",
          "Administrator", legacy_readonly)
    check("Generic ERPNext what-if cannot create through direct controller", planner,
        lambda: frappe.get_doc("LED MRP Run", generic.name).create_recommendation_draft(0, "Finished Goods - LMD", 3), frappe.ValidationError)
    check("Auditor cannot issue through direct service", auditor,
        lambda: control.issue(frappe.get_doc("LED MRP Run", generic.name), [0], "Finished Goods - LMD", 3), frappe.PermissionError)
    check("Guest cannot inspect Company authority", "Guest",
        lambda: control.status("LED Manufacturing Demo"), frappe.PermissionError)
    check("Planner cannot open Admin raw historical ledger evidence", planner,
        lambda: frappe.get_doc("LED MRP Run", operational).check_permission("read"), frappe.PermissionError)
    def forged_scope():
        doc = frappe.get_doc("LED MRP Run", operational)
        doc.input_json = "{}"
        doc.snapshot_json = json.dumps({"company": doc.company, "warehouses": ["Finished Goods - LMD"]})
        doc.result_json = "{\"recommendations\":[]}"
        doc.review_json = "{}"
        control.issue(doc, [0], "Finished Goods - LMD", 3)
    check("Client document scope tampering cannot bypass persisted source permissions", planner,
          forged_scope, frappe.PermissionError)
    check("Default-disabled profile rejects public activation", "Administrator",
        lambda: control.activate(operational, 3), sources.ReleaseUnavailable)

    def exact_retry():
        doc = frappe.get_doc("LED MRP Run", operational)
        indexes = list(range(len(json.loads(doc.result_json)["recommendations"])))
        out = control.issue(doc, indexes, "Finished Goods - LMD", 3)
        assert len(out) == 15 and all(row["existing"] for row in out)
    check("Readable exact retry requires no profile or native creation", "Administrator", exact_retry)
    check("Retry cannot assert a different reviewed release revision", "Administrator",
        lambda: control.issue(frappe.get_doc("LED MRP Run", operational), [0], "Finished Goods - LMD", 999), frappe.ValidationError)
    authority = frappe.get_doc(control.DOCTYPE, "LED Manufacturing Demo")
    entry = json.loads(authority.issued_manifest_json)[0]
    frappe.db.rollback()

    def edit_quantity():
        doc = frappe.get_doc("Material Request", entry["material_request"])
        doc.items[0].qty += 1; doc.save()
        control.issue(frappe.get_doc("LED MRP Run", operational), [entry["recommendation_index"]],
                      "Finished Goods - LMD", 3)
    check("Native saved quantity edit cannot return or replace recorded Draft", "Administrator", edit_quantity, frappe.ValidationError)

    def replace_child():
        doc = frappe.get_doc("Material Request", entry["material_request"])
        row = doc.items[0]
        values = {field: row.get(field) for field in ("item_code", "qty", "uom", "stock_uom",
            "conversion_factor", "warehouse", "schedule_date")}
        doc.set("items", []); doc.append("items", values); doc.save()
        assert doc.items[0].name != entry["material_request_item"]
        control.issue(frappe.get_doc("LED MRP Run", operational), [entry["recommendation_index"]],
                      "Finished Goods - LMD", 3)
    check("Native replacement child cannot satisfy exact committed ownership", "Administrator", replace_child, frappe.ValidationError)

    def cancel():
        doc = frappe.get_doc("Material Request", entry["material_request"])
        doc.submit(); doc.cancel()
        assert doc.docstatus == 2
        control.issue(frappe.get_doc("LED MRP Run", operational), [entry["recommendation_index"]],
                      "Finished Goods - LMD", 3)
    check("Native cancellation cannot trigger a replacement Claim or Draft", "Administrator", cancel, frappe.ValidationError)

    def dirty():
        name = "F003-UNCOMMITTED-ADMISSION"
        frappe.get_doc({"doctype": "UOM", "uom_name": name}).insert()
        try:
            with sources.candidate_profile(), sources.boundary("LED Manufacturing Demo"):
                raise AssertionError("Dirty writer was admitted")
        except sources.ReleaseUnavailable:
            assert frappe.db.exists("UOM", name), "Admission discarded caller's staged write"
    check("Staged writer is refused without silently rolling it back", "Administrator", dirty)
    def api(path, http_method="POST", **kwargs):
        from frappe.handler import execute_cmd
        from werkzeug.test import EnvironBuilder
        from werkzeug.wrappers import Request
        frappe.local.request = Request(EnvironBuilder(method=http_method, path="/api/method").get_environ())
        frappe.local.response = frappe._dict(docs=[])
        frappe.local.form_dict = frappe._dict(kwargs)
        return execute_cmd(path)
    check("Whitelisted GET status retains Company permission", "Guest",
        lambda: api("led_planning.api.get_release_status", "GET", company="LED Manufacturing Demo"), frappe.PermissionError)
    check("Whitelisted POST activation retains default-disabled admission", "Administrator",
        lambda: api("led_planning.api.activate_operational_release", run_name=operational, expected_revision=3), sources.ReleaseUnavailable)
    check("Whitelisted activation cannot mutate via GET", "Administrator",
        lambda: api("led_planning.api.activate_operational_release", "GET", run_name=operational, expected_revision=3), frappe.PermissionError)
    check("Whitelisted native run-method path denies generic what-if issuance", planner,
        lambda: api("frappe.handler.run_doc_method", dt="LED MRP Run", dn=generic.name,
            method="create_recommendation_draft", args=json.dumps({"recommendation_index": 0,
                "warehouse": "Finished Goods - LMD", "expected_release_revision": 3})), frappe.ValidationError)
    return {"generic_run": generic.name, "operational_run": operational,
        "pass": len(cases), "fail": 0, "error": 0, "skip": 0, "cases": cases,
        "before_counts": baseline, "after_counts": counts(),
        "scope": "actual native roles and saved native edits; no role or permission grants changed"}


if __name__ == "__main__":
    frappe.init("led-f003-test.localhost", sites_path="."); frappe.connect()
    try: print(json.dumps(run(), default=str, indent=2))
    finally: frappe.db.rollback(); frappe.destroy()
