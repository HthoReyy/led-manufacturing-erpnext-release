"""Figures that the form rehearsal and the API path must agree on, read from the demo site.

Usage: python facts.py record | replan
"record" prints the native facts of the three orders and what 006 and 008 answer. "replan" performs demo steps 5-10
through the services, so that steps 11 and 12 start from the same position on both paths.
"""
import json
import sys

import frappe

from led_planning.adapters import production_replan as replans
from led_planning.tests import feature006_site_phases as phases
from led_planning.tests import feature006_site_suite as s


def record():
    d = s.facts()
    rows = phases.control()
    orders = {k: d[k] for k in "ABC"}
    result = {"purchase_date": str(frappe.db.get_value("Purchase Order Item", {"parent": d["purchase_order"]}, "schedule_date")),
              "customer_date_B": str(frappe.db.get_value("Sales Order Item", {"parent": d["sales_b"]}, "delivery_date")),
              "heat_sinks": float(frappe.db.get_value("Bin", {"item_code": s.SINK, "warehouse": s.STORES}, "actual_qty"))}
    for key, name in orders.items():
        order = frappe.db.get_value("Work Order", name, ["status", "produced_qty", "material_transferred_for_manufacturing"])
        row = rows.get(name) or {}
        result[key] = {"status": order[0], "produced": float(order[1]), "transferred": float(order[2]),
                       **{f: row.get(f) for f in ("material_state", "schedule_state", "can_make_now", "ready_date", "reason")}}
    result["job_cards_B"] = [[c.operation, c.status, float(c.total_completed_qty), c.docstatus] for c in frappe.get_all(
        "Job Card", filters={"work_order": d["B"]}, fields=["operation", "status", "total_completed_qty", "docstatus"], order_by="sequence_id, name")]
    result["receipts"] = frappe.db.count("Purchase Receipt Item", {"purchase_order": d["purchase_order"], "docstatus": 1})
    result["problems"] = sorted([rule, name if rule != "Approved plan not carried out" else "plan"]
                                for rule, name in phases.listed(phases.problems()))
    return result


def replan():
    d = s.facts()
    a, b = d["A"], d["B"]
    order = json.dumps([b, a])
    view = phases.as_user("planner", replans.preview, s.COMPANY, s.BENCH_STATION, order)
    draft = phases.as_user("planner", replans.save_draft, s.COMPANY, s.BENCH_STATION, order, "Supply", "Form rehearsal", view["digest"])
    sent = phases.as_user("planner", replans.submit, draft["name"], draft["modified"])
    approved = phases.as_user("manager", replans.decide, sent["name"], "Approved", sent["modified"], "Agreed")
    rows = {r["name"]: r for r in approved["result"]["rows"]}
    for name in (b, a):
        s.set_dates(name, rows[name]["after"]["start"] + " 08:00:00", rows[name]["after"]["end"] + " 17:00:00")
    return {"approved": sent["name"]}


if __name__ == "__main__":
    s.admit()
    s.connect()
    try:
        print(json.dumps({"record": record, "replan": replan}[sys.argv[1]](), default=str))
    finally:
        frappe.db.rollback()
        frappe.destroy()
