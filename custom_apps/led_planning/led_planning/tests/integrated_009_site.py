"""One journey through Features 001-009 on its own isolated site. Never run by unit discovery.

It binds the accepted drivers of the 001-008 journey and of Feature 009 to one new site, and adds what neither of them
proves alone: the cost of the same order that the forecast plan bought material for, and a native reconciliation of every
record of the journey. Usage: python -m led_planning.tests.integrated_009_site [trial] PHASE
"""
from decimal import Decimal as D
import json
import os
import sys
import time

import frappe
from frappe.utils import nowdate

from led_planning.tests import feature009_site_suite as f, feature006_site_phases as phases, feature006_site_suite as s

s.SITE, s.DATABASE = "led-int009-demo.localhost", "led_int009_demo_20261221"
s.RUNTIME = s.BENCH / "verification/int009-runtime-20261221"
s.SITES, s.EVIDENCE = s.RUNTIME / "sites", s.BENCH / "verification" / os.environ.get("LED_INT009_EVIDENCE", "int009-evidence-20261221")
PORT = 18510

from led_planning.adapters import material_planning, planning_origin, procurement_planning as proposals  # noqa: E402
from led_planning.tests import feature009_site_phases as costs, integrated_journey_site as j  # noqa: E402  It reads the site above when it loads.

j.EVIDENCE, j.OWNER = s.EVIDENCE, "Integration of Features 001-009, 2026-12-20"
FROM_JOURNEY = ("base", "pickup", "certify", "enable", "disable", "journey", "reconcile")
FROM_009 = ("install", "baselines", "batch")
CHECKS_009 = {"cost_reconcile": "reconcile", "cost_rights": "rights", "cost_history": "history", "cost_boundaries": "boundaries",
              "cost_limits": "limits", "cost_reading": "reading", "language": "language"}


def one(query, *values):
    return frappe.db.sql(query, values)[0]


def number(value):
    return D(str(value or 0)).quantize(D("0.01"))


# The journey from the forecast to the cost of the same order ---------------------------

def chain(report):
    """Every stored link from the forecast to the cost of order B, read with SQL, and the one link that does not exist."""
    d, b = s.facts(), s.facts()["B"]
    run = frappe.get_doc("LED MRP Run", d["run"])
    snapshot = json.dumps([run.get(field.fieldname) for field in run.meta.fields if field.fieldtype in ("Long Text", "JSON", "Code", "Link", "Data", "Text")], default=str)
    report.check("chain: the plan names the approved forecast", d["forecast"] in snapshot and frappe.db.get_value("LED Forecast Version", d["forecast"], "status") == "Approved")
    report.equal("chain: the proposal names the plan", frappe.db.get_value("LED Procurement Proposal", d["proposal"], ["source_run", "state"]), (d["run"], "Approved"))
    claims = frappe.get_all("LED Replenishment Claim", filters={"source_run": d["run"]}, pluck="native_name")
    report.equal("chain: each released row of the plan has one request", sorted(claims), sorted(d["requests"]))
    rows = frappe.db.sql("""SELECT DISTINCT r.parent FROM `tabMaterial Request Item` m JOIN `tabPurchase Order Item` o ON o.material_request_item = m.name AND o.docstatus = 1
        JOIN `tabPurchase Receipt Item` r ON r.purchase_order_item = o.name AND r.docstatus = 1 WHERE m.parent IN %s""", (tuple(d["requests"]),), pluck=True)
    report.check("chain: request, order and receipts are linked row by row", d["first_receipt"] in rows and len(rows) == 2, rows)
    order = frappe.db.get_value("Work Order", b, ["sales_order", "production_plan", "bom_no"], as_dict=True)
    report.equal("chain: the Work Order names the Sales Order and the Production Plan", [order.sales_order, order.production_plan], [d["sales_b"], d["plan"]])
    origin = phases.as_user("planner", planning_origin.get_origin, b)
    said = json.dumps(origin, default=str)
    report.check("chain: Planning Origin meets the plan at the Sales Order", origin["state"] == "Planned" and all(d[k] in said for k in ("sales_b", "run", "forecast", "purchase_order")), origin["state"])
    whole = json.dumps([frappe.get_doc("Work Order", b).as_dict(), *(frappe.get_doc("Stock Entry", n).as_dict() for n in frappe.get_all("Stock Entry", {"work_order": b}, pluck="name"))], default=str)
    report.check("chain: no forecast, plan or receipt is named by the Work Order itself", not any(d[k] in whole for k in ("forecast", "run", "first_receipt")))
    view = costs.cost(b)
    made = frappe.get_all("Stock Entry", filters={"work_order": b, "docstatus": 1}, pluck="name")
    shown = {x["name"] for x in view["documents"] if x["doctype"] == "Stock Entry"}
    report.equal("chain: the cost reads exactly the native entries of this order", sorted(shown), sorted(made))


def native(report):
    """Every store of the journey: Bin, Stock Ledger and General Ledger agree, and each posting of the journey balances."""
    d = s.facts()
    stores = [s.STORES, s.WIP, s.FG, f.STORES, f.WIP, f.FG]
    rows = frappe.db.sql("""SELECT b.item_code, b.warehouse, b.actual_qty, b.stock_value, SUM(l.actual_qty), SUM(l.stock_value_difference)
        FROM tabBin b LEFT JOIN `tabStock Ledger Entry` l ON l.item_code = b.item_code AND l.warehouse = b.warehouse AND l.is_cancelled = 0
        WHERE b.warehouse IN %s GROUP BY b.name""", (stores,))
    wrong = [r for r in rows if number(r[2]) != number(r[4]) or abs(number(r[3]) - number(r[5])) > D("0.01")]
    report.check(f"native: {len(rows)} Bins equal the sum of their ledger rows, quantity and value", rows and not wrong, [str(x) for x in wrong[:5]])
    report.check("native: no store is negative", not [r for r in rows if r[2] < 0])
    made = frappe.get_all("Stock Entry", filters={"work_order": ["in", [d[k] for k in ("A", "B", "C")]], "docstatus": 1}, pluck="name")
    receipts = sorted(set(frappe.get_all("Purchase Receipt Item", filters={"purchase_order": d["purchase_order"], "docstatus": 1}, pluck="parent")))
    for label, names in (("receipts", receipts), ("production entries", made)):
        value = one("SELECT SUM(stock_value_difference) FROM `tabStock Ledger Entry` WHERE voucher_no IN %s AND is_cancelled = 0", names)[0]
        stock, balance = one("""SELECT SUM(IF(a.account_type = 'Stock', g.debit - g.credit, 0)), SUM(g.debit - g.credit) FROM `tabGL Entry` g JOIN tabAccount a ON a.name = g.account
            WHERE g.voucher_no IN %s AND g.is_cancelled = 0""", names)
        report.check(f"native: the General Ledger has the value of the {label} and balances", abs(number(value) - number(stock)) <= D("0.01") and number(balance) == 0,
                     {"documents": names, "stock_ledger": str(value), "general_ledger": str(stock), "balance": str(balance)})
    paid = one("SELECT SUM(qty), SUM(base_net_amount) FROM `tabPurchase Order Item` WHERE parent = %s", d["purchase_order"])
    got = one("SELECT SUM(qty), SUM(base_net_amount) FROM `tabPurchase Receipt Item` WHERE parent IN %s", receipts)
    report.equal("native: the receipts have the quantity and the value of the order", [str(number(x)) for x in got], [str(number(x)) for x in paid])
    report.check("native: that value is the need of the plan at the agreed price", number(paid[1]) == D(d["need"]) * 38000, str(paid[1]))


def finish(report):
    """The last 220 lamps of order B, then the cost of a complete order that started at the forecast. Run as `trial finish`."""
    d, b = s.facts(), s.facts()["B"]
    before = costs.cost(b)
    report.check("finish: before the end the order is not conclusive", not before["conclusive"] and before["state"] == "Interim", before["state"])
    s.stock_entry(b, "Manufacture", 220)
    view, wo = costs.cost(b), frappe.db.get_value("Work Order", b, ["status", "produced_qty"], as_dict=True)
    report.equal("finish: the native order is complete", [wo.status, float(wo.produced_qty), view["recorded"]["good"]], ["Completed", 320.0, "320"])
    value = one("""SELECT SUM(l.stock_value_difference) FROM `tabStock Ledger Entry` l JOIN `tabStock Entry Detail` t ON t.name = l.voucher_detail_no JOIN `tabStock Entry` e ON e.name = t.parent
        WHERE e.work_order = %s AND t.is_finished_item = 1 AND l.is_cancelled = 0""", b)[0]
    report.check("finish: the recorded value equals the Stock Ledger", costs.close(value, view["recorded"]["value"]), [str(value), view["recorded"]["value"]])
    report.equal("finish: no unit of this order is left in process", view["process"]["units"], "0")
    sinks = next(r for r in view["comparison"]["materials"] if r["item"] == s.SINK)
    report.equal("finish: the order used the 320 heat sinks that its plan asked for", sinks["used_qty"], "320")
    costs.bridge(report, "finish", view)
    report.rows.append({"check": "finish: figures", "passed": True, "detail": {k: view[k] for k in ("state", "conclusive", "recorded", "process")} | {"issues": costs.codes(view), "comparison": {
        k: view["comparison"][k] for k in ("standard", "standard_unit", "difference", "variances", "unexplained")}}})


def moved(report):
    """A purchase decision after its sources moved, on the opening position. Restore `opening` afterwards: the decision
    reads through a connection of its own, so it cannot run inside a trial transaction."""
    d = s.facts()
    inputs = j.plan_inputs(d["forecast"])
    shown = phases.as_user("planner", material_planning.preview, s.COMPANY, nowdate(), inputs)
    run = phases.as_user("planner", material_planning.save, s.COMPANY, nowdate(), inputs, shown["snapshot_digest"])["run"]
    name = phases.as_user("planner", proposals.hand_over, run, [s.SINK], None, None, d["forecast"])[0]["name"]
    specs = [{"key": "1", "supplier": j.SUPPLIER, "deliveries": [{"order_date": nowdate()}]}, {"key": "2", "supplier": j.RIVAL, "deliveries": [{"order_date": nowdate()}]}]
    phases.as_user("purchasing", proposals.save_alternatives, name, json.dumps(specs), j.modified(name), "1", "On time for both orders")
    stale = j.modified(name)
    phases.as_user("purchasing", proposals.submit_proposal, name, stale)
    report.refused("005: a decision from an old screen is refused", lambda: phases.as_user("manager", proposals.decide, name, "Approved", stale, "Agreed"), text="changed")
    before = j.counts()
    j.stock_note(40)
    report.refused("005: stock that arrived after the submission stops the approval", lambda: phases.as_user("manager", proposals.decide, name, "Approved", j.modified(name), "Agreed"), text="changed")
    report.equal("005: the refused proposal still waits, and nothing was ordered", [frappe.db.get_value("LED Procurement Proposal", name, "state"), j.counts()["Material Request"], j.counts()["Purchase Order"]],
                 ["Pending Approval", before["Material Request"], before["Purchase Order"]])


# Entry --------------------------------------------------------------------------------

def target(phase):
    if phase in FROM_JOURNEY:
        return getattr(j, phase)
    if phase in FROM_009:
        return getattr(f, phase)
    return getattr(costs, CHECKS_009[phase]) if phase in CHECKS_009 else {"chain": chain, "native": native, "finish": finish, "moved": moved}[phase]


def run(phase, *args):
    if phase in ("base", "pickup"):
        return print(json.dumps(target(phase)(), indent=1, default=str))
    if phase == "step":  # One native step or reading between two browser steps.
        return print(json.dumps(s.step(*args), default=str))
    if phase == "feature006":
        return regression(*args)
    report = j.Report(phase)
    try:
        target(phase)(report)
    except Exception as error:
        import traceback
        frappe.db.rollback()
        report.check("the phase ran to its end", False, traceback.format_exc()[-2000:])
        print(type(error).__name__)
    report.close()


def regression(phase):
    """The accepted 006-008 suite, unchanged. It needs the masters after `install`, and its own opening position `demo`."""
    from led_planning.tests import feature006_site_phases_2 as more

    s.EVIDENCE, more.BASE = s.EVIDENCE / "regression-006-008", f"http://127.0.0.1:{PORT}"
    if phase == "demo":
        print(json.dumps(s.demo(), default=str))
        return frappe.db.commit()
    phases.run(phase)


def main():
    words = sys.argv[1:]
    trial = words[0] == "trial"
    words = words[trial:]
    if words[0] == "disable":  # The admission refuses a site whose release is on, so this phase switches it off first.
        j.release_off()
    f.admit()
    s.admit()
    s.connect()
    s.EVIDENCE.mkdir(exist_ok=True)
    started = time.monotonic()
    try:
        f.run = run
        (f.trial if trial else run)(*words)
        if words[0] != "step":  # The browser driver reads the last line.
            print(f"{time.monotonic() - started:.1f} s")
    finally:
        if getattr(frappe.local, "db", None):
            frappe.db.rollback()
        frappe.destroy()


if __name__ == "__main__":
    main()
