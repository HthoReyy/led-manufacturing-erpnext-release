"""Acceptance phases on the isolated demo site. Each check is recorded; a failure does not hide the next one."""
import json
import time

import frappe
from frappe.utils import add_days, nowdate

from led_planning.adapters import execution, production_exceptions as exceptions, production_replan as replans
from led_planning.tests import feature006_site_suite as s


class Report:
    def __init__(self, phase):
        self.phase, self.rows = phase, []

    def check(self, label, test, detail=None):
        self.rows.append({"check": label, "passed": bool(test), **({"detail": detail} if detail is not None else {})})
        print("PASS" if test else "FAIL", label, "" if test else detail, flush=True)

    def equal(self, label, actual, expected):
        self.check(label, actual == expected, {"actual": actual, "expected": expected} if actual != expected else actual)

    def refused(self, label, call, error=frappe.ValidationError, text=""):
        try:
            call()
        except error as reason:
            self.check(label, text.lower() in str(reason).lower(), str(reason)[:200])
        except frappe.PermissionError as reason:
            self.check(label, error is frappe.PermissionError, f"PermissionError {reason}")
        else:
            self.check(label, False, "accepted")
        finally:
            frappe.db.rollback()
            frappe.local.message_log = []

    def close(self):
        failed = [r for r in self.rows if not r["passed"]]
        s.EVIDENCE.mkdir(exist_ok=True)
        (s.EVIDENCE / f"phase-{self.phase}.json").write_text(json.dumps({"phase": self.phase, "site_time": str(frappe.utils.now_datetime()),
            "passed": len(self.rows) - len(failed), "failed": len(failed), "checks": self.rows}, indent=1, default=str))
        print(json.dumps({"phase": self.phase, "passed": len(self.rows) - len(failed), "failed": len(failed)}))
        if failed:
            raise SystemExit(1)


def as_user(key, call, *args, **kwargs):
    """One request of one user: committed on success, like the web server does for a POST."""
    frappe.db.commit()
    with s.acting(key):
        result = call(*args, **kwargs)
        frappe.db.commit()
        return result


def control(user="planner", **filters):
    return {r["name"]: r for r in as_user(user, execution.production_control, s.COMPANY, **filters)["work_orders"]}


def problems(user="manager", **filters):
    return as_user(user, exceptions.get_view, s.COMPANY, **filters)


def listed(view):
    return sorted((r["rule"], r["source_name"]) for r in view["rows"])


def move_delivery(doctype, name, days, user):
    """The native Update Items action on a submitted order."""
    doc = frappe.get_doc(doctype, name)
    field = "delivery_date" if doctype == "Sales Order" else "schedule_date"
    rows = [{"docname": r.name, "name": r.name, "item_code": r.item_code, "qty": r.qty, "rate": r.rate, "uom": r.uom,
             "conversion_factor": r.conversion_factor, field: str(add_days(nowdate(), days))} for r in doc.items]
    as_user(user, s.api, "erpnext.controllers.accounts_controller.update_child_qty_rate", parent_doctype=doctype,
            trans_items=json.dumps(rows), parent_doctype_name=name)


def t(days):
    return str(add_days(nowdate(), days))


def journey(report):
    """The complete demo script, with native documents at every step."""
    d = s.facts()
    a, b, c, po = d["A"], d["B"], d["C"], d["purchase_order"]
    rows = control()
    report.equal("step 2: material states", [rows[n]["material_state"] for n in (a, b, c)], ["Ready", "Awaiting Receipt", "Ready"])
    report.equal("step 2: can make now", [rows[n]["can_make_now"] for n in (a, b, c)], ["400", "100", "120"])
    report.equal("step 2: B names what is missing", rows[b]["missing"], [{"item": s.SINK, "qty": "220", "uom": "Nos", "no_date": False}])
    report.equal("step 2: B expected", rows[b]["ready_date"], t(3))
    native = frappe.db.get_value("Work Order", c, ["qty", "produced_qty"])
    report.equal("006-AC-02: C matches the native order", [float(rows[c]["qty"]), float(rows[c]["produced"]), rows[c]["reason"]], [*native, None])
    report.equal("opening: no exception", listed(problems()), [])

    move_delivery("Purchase Order", po, 9, "purchasing")
    move_delivery("Sales Order", d["sales_b"], 4, "sales")
    before = s.native_state()
    result = as_user("manager", exceptions.check_now, s.COMPANY)
    report.equal("step 5: three exceptions recorded", [result["found"], result["open"]], [3, 3])
    expected = sorted([("Material shortage", b), ("Late order", b), ("Late purchase", po)])
    report.equal("step 5: the expected problems", listed(problems()), expected)
    keys = {r["rule"]: r for r in problems("planner")["rows"]}
    card = as_user("planner", exceptions.take, s.COMPANY, keys["Material shortage"]["key"])
    card = as_user("planner", exceptions.add_note, card["name"], "Supplier confirmed the later date.", card["modified"])
    report.equal("008-AC-04: taken and noted", [card["state"], [h["action"] for h in card["history"]]], ["In Progress", ["Found", "Taken", "Note"]])
    report.refused("008: another role cannot take it", lambda: as_user("purchasing", exceptions.take, s.COMPANY, keys["Late order"]["key"]))
    taken = as_user("purchasing", exceptions.take, s.COMPANY, keys["Late purchase"]["key"])
    report.equal("008: Purchasing takes the purchase", taken["state"], "In Progress")

    start = time.perf_counter()
    plan = as_user("planner", replans.get_plan, s.COMPANY)
    seconds = round(time.perf_counter() - start, 3)
    found = {r["name"]: r for r in plan["plan"]["rows"]}
    report.equal("step 6: principal workstation", plan["workstation"], s.BENCH_STATION)
    report.equal("step 6: order kept, B is 6 days late (bench on T+9, packaging ends on T+10)", [found[b]["before"]["bench_end"], found[b]["before"]["end"],
                 found[b]["before"]["late_days"]], [t(9), t(10), 6])
    start = time.perf_counter()
    view = as_user("planner", replans.preview, s.COMPANY, s.BENCH_STATION, json.dumps([b, a]))
    report.check("measured: first view and calculation (s)", True, [seconds, round(time.perf_counter() - start, 3)])
    found = {r["name"]: r for r in view["rows"]}
    report.equal("step 7: B on time", [found[b]["after"]["material_state"], found[b]["after"]["end"], found[b]["after"]["late_days"]], ["Ready", t(1), 0])
    report.equal("step 7: A waits for 220 and stays on time", [found[a]["after"]["can_make_now"], found[a]["after"]["missing"][0]["qty"],
                 found[a]["after"]["late_days"]], ["180", "220", 0])
    report.equal("step 7: the shortage stays", [view["before"]["short_lines"], view["after"]["short_lines"]], [1, 1])
    args = (s.COMPANY, s.BENCH_STATION, json.dumps([b, a]), "Supply", "The supplier moved the heat sinks; the second customer needs an earlier date.")
    report.refused("007: a reason is required", lambda: as_user("planner", replans.save_draft, *args[:4], " ", view["digest"]))
    report.refused("007: a stale preview is not saved", lambda: as_user("planner", replans.save_draft, *args, "x"), text="changed")
    draft = as_user("planner", replans.save_draft, *args, view["digest"])
    report.refused("007: the Manager does not see a Draft", lambda: as_user("manager", replans.get_replan, draft["name"]), frappe.PermissionError)
    sent = as_user("planner", replans.submit, draft["name"], draft["modified"])
    report.equal("step 8: submitted", [sent["state"], sent["actions"]["decide"]], ["Pending Approval", False])
    report.refused("step 8: the Planner cannot approve", lambda: as_user("planner", replans.decide, sent["name"], "Approved", sent["modified"]), frappe.PermissionError)
    approved = as_user("manager", replans.decide, sent["name"], "Approved", sent["modified"], "Agreed")
    report.equal("step 9: approved", [approved["state"], approved["progress"]["carried_out"]], ["Approved", False])
    report.check("measured: protected approval (s)", True, approved["timing"])
    again = as_user("manager", replans.decide, sent["name"], "Approved", sent["modified"])
    report.equal("007-AC-13: a repeated approval is one decision", [h["action"] for h in again["history"]], ["Saved", "Submitted", "Approved"])
    report.equal("006/007/008: no native record changed", {k: v for k, v in s.native_state().items() if v != before[k]}, {})
    rows = control()
    report.equal("006-AC-08: the approved priority decides", [rows[b]["material_state"], rows[a]["material_state"], rows[a]["can_make_now"]],
                 ["Ready", "Awaiting Receipt", "180"])
    report.check("step 9: plan not carried out is listed", ("Approved plan not carried out", sent["name"]) in listed(problems()))
    as_user("manager", exceptions.check_now, s.COMPANY)

    for name in (b, a):
        target = {r["name"]: r for r in approved["result"]["rows"]}[name]["after"]
        s.set_dates(name, target["start"] + " 08:00:00", target["end"] + " 17:00:00")
    done = as_user("manager", replans.get_replan, sent["name"])
    report.equal("007-AC-12: carried out after native edits", [done["progress"]["carried_out"], {r["state"] for r in done["progress"]["rows"]}], [True, {"Updated"}])
    closed = as_user("manager", exceptions.check_now, s.COMPANY)
    report.equal("008-AC-05, AC-13: every exception closed by its source", [closed["open"], listed(problems())], [0, []])
    history = problems(resolved=1)
    mine = next(r for r in history["rows"] if r["rule"] == "Material shortage" and r["source_name"] == b)
    report.equal("008: the history is kept", [h["action"] for h in mine["record"]["history"]], ["Found", "Taken", "Note", "Source confirms it is solved"])

    s.set_dates(b, t(2) + " 08:00:00", t(2) + " 17:00:00")
    result = as_user("manager", exceptions.check_now, s.COMPANY)
    back = next(r for r in problems()["rows"] if r["rule"] == "Approved plan not carried out")
    report.equal("008-AC-06: the same record opens again", [result["reopened"], back["record"]["times_opened"], back["record"]["state"]], [1, 2, "New"])
    s.set_dates(b, t(0) + " 08:00:00", t(1) + " 17:00:00")
    report.equal("008-AC-06: and closes again", as_user("manager", exceptions.check_now, s.COMPANY)["open"], 0)

    s.stock_entry(b, "Material Transfer for Manufacture", 320)
    s.record_job_cards(b, 320, hour=11)
    s.stock_entry(b, "Manufacture", 100)
    rows = control("shopfloor")
    report.equal("step 11: B in progress, proven by the ledger", [rows[b]["produced"], rows[b]["remaining"], rows[b]["material_state"], rows[b]["reason"]],
                 ["100", "220", "Ready", None])
    with s.acting("warehouse"):
        receipt = s.submit(s.insert(s.api("erpnext.buying.doctype.purchase_order.purchase_order.make_purchase_receipt", source_name=po)))
    report.equal("step 12: A is ready after the receipt", [receipt.docstatus, control()[a]["material_state"], control()[a]["can_make_now"]], [1, "Ready", "400"])
    report.equal("step 13: nothing is open", as_user("manager", exceptions.check_now, s.COMPANY)["open"], 0)


def run(phase, *args):
    report = Report(phase)
    try:
        from led_planning.tests import feature006_site_phases_2 as more
        (globals().get(phase) or getattr(more, phase))(report, *args)
    except Exception as error:
        frappe.db.rollback()
        import traceback
        report.check("the phase ran to its end", False, traceback.format_exc()[-1500:])
        print(type(error).__name__)
    report.close()
