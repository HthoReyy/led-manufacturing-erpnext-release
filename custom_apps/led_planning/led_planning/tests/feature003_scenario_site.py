"""Real isolated Scenario/API containment. Fixture creation is explicitly guarded.

Run from Bench/sites with the implementation worktree PYTHONPATH. Does not
provision Company/site, migrate, post stock, change roles or touch main.
"""
import hashlib
import json
from pathlib import Path
import time

import frappe

from led_planning import api
from led_planning.tests.feature003_isolation import assert_isolated_site
from led_planning.led_planning.doctype.led_production_scenario.led_production_scenario import (
    ScenarioUnsupportedError,
)

FIXTURE = "F003-SCN-CONTAINMENT"
FIELDS = ("input_json", "baseline_json", "result_json")
PAYLOAD = {
    "input_json": ' {"emergency_supply": {"RM":"10"}, "capacity_factor":2} \n',
    "baseline_json": ' {"work_orders":[{"name":"F003-WO","qty":"2.000"}]} \n',
    "result_json": ' {"late_quantity":"2", "scenario_metrics":{"material_shortage":"0"}} \n',
}


def stored_bytes():
    row = frappe.db.get_value("LED Production Scenario", FIXTURE, FIELDS, as_dict=True)
    return {field: row[field] for field in FIELDS}


def run():
    identity = assert_isolated_site()
    frappe.set_user("Administrator")
    companies = frappe.get_all("Company", pluck="name")
    if not companies:
        raise RuntimeError("An authorized shared isolated Company fixture is required.")
    started = time.monotonic()
    if not frappe.db.exists("LED Production Scenario", FIXTURE):
        doc = frappe.get_doc({"doctype": "LED Production Scenario", "title": "F003 scenario containment fixture",
                              "company": companies[0], "status": "Calculated", **PAYLOAD})
        doc.insert(set_name=FIXTURE)
        frappe.db.commit()  # Authorized fixture only; no business-release transaction.
    if stored_bytes() != PAYLOAD:
        raise RuntimeError("Existing F003 scenario fixture differs; refusing historical rewrite.")
    cases = []

    def check(name, call, exception=None):
        frappe.set_user("Administrator")
        before = stored_bytes()
        try:
            if exception:
                try:
                    call()
                except exception:
                    pass
                else:
                    raise AssertionError("Expected rejection: " + name)
            else:
                call()
            frappe.db.rollback()
            frappe.set_user("Administrator")
            assert stored_bytes() == before == PAYLOAD, name + " changed historical bytes"
            cases.append({"name": name, "result": "pass"})
        finally:
            frappe.db.rollback()
            frappe.set_user("Administrator")

    check("controller blocks before calculation/save", lambda: frappe.get_doc("LED Production Scenario", FIXTURE).calculate(), ScenarioUnsupportedError)
    check("public API blocks coarse calculation", lambda: api.calculate_scenario(FIXTURE), ScenarioUnsupportedError)

    def guest_controller():
        frappe.set_user("Guest")
        frappe.get_doc("LED Production Scenario", FIXTURE).calculate()

    def guest_api():
        frappe.set_user("Guest")
        api.calculate_scenario(FIXTURE)

    check("controller retains target Write permission", guest_controller, frappe.PermissionError)
    check("API retains target Write permission", guest_api, frappe.PermissionError)
    for field in FIELDS:
        def mutate(field=field):
            doc = frappe.get_doc("LED Production Scenario", FIXTURE)
            doc.set(field, doc.get(field) + " ")
            doc.save()
        check("native save rejects historic " + field + " rewrite", mutate, frappe.ValidationError)

    def native_read():
        from frappe.client import get
        result = get("LED Production Scenario", FIXTURE)
        assert all(result[field] == PAYLOAD[field] for field in FIELDS)
    check("native authorized document read retains exact evidence", native_read)

    def metadata_save():
        doc = frappe.get_doc("LED Production Scenario", FIXTURE)
        doc.title = "F003 permitted metadata save"
        doc.save()
    check("metadata save preserves historical evidence", metadata_save)
    return {"site": identity["site"], "database": identity["database"], "fixture": FIXTURE,
            "pass": len(cases), "fail": 0, "error": 0, "skip": 0, "cases": cases,
            "evidence_sha256": {k: hashlib.sha256(v.encode()).hexdigest() for k, v in PAYLOAD.items()},
            "seconds": time.monotonic() - started,
            "scope": "native isolated Scenario document/controller/API; no stock/native posting"}


if __name__ == "__main__":
    frappe.init(site="led-f003-test.localhost", sites_path=".")
    frappe.connect()
    try:
        print(json.dumps(run(), indent=2))
    finally:
        frappe.db.rollback()
        frappe.destroy()
