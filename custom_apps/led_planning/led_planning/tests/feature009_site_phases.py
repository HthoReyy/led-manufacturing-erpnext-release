"""Checks of Feature 009 on its isolated site. Expected figures come from separate SQL on native tables or from hand
calculation, never from the code under test."""
import json
import time
from decimal import Decimal as D

import frappe
from frappe.utils import add_days, add_to_date, nowdate

from led_planning.adapters import cost_sources, production_cost as api
from led_planning.tests import feature009_site_suite as f
from led_planning.tests.feature006_site_phases import Report, as_user

s, BASELINE, CENT = f.s, "LED Standard Cost Baseline", D("0.01")
__all__ = ["Report"]


def one(query, *values):
    return frappe.db.sql(query, values)[0]


def dec(value):
    return D(str(value or 0)).quantize(D("0.0001"))


def close(a, b):
    return abs(D(str(a)) - D(str(b))) <= CENT


def cost(order, user="manager", **more):
    return as_user(user, api.get_cost, order, **more)


def codes(view, level=None):
    return sorted(i["code"] for i in view["issues"] if level in (None, i["level"]))


def bridge(report, label, view):
    """The parts of the difference add up to the difference."""
    c = view["comparison"]
    total = sum(D(v) for v in c["variances"].values()) + D(c["unexplained"])
    report.check(f"{label}: the parts add up to the difference", close(total, c["difference"]), [str(total), c["difference"]])
    report.check(f"{label}: difference is recorded value less standard", close(D(view["recorded"]["value"]) - D(c["standard"]), c["difference"]), c["difference"])
    report.check(f"{label}: nothing is unexplained", close(c["unexplained"], 0), c["unexplained"])


# Every figure against the native tables ----------------------------------------------

def reconcile(report):
    known = f.facts()
    for label, expected in (("B", {"good": 100, "state": "Interim", "value": "727187.5"}), ("D", {"good": 50, "state": "Recorded, with gaps", "value": "10960950"})):
        order, view = known[label], cost(known[label])
        real, process = view["recorded"], view["process"]
        report.equal(f"{label}: state", view["state"], expected["state"])
        report.equal(f"{label}: value by hand", real["value"], expected["value"])
        wo = frappe.db.get_value("Work Order", order, ["qty", "produced_qty", "actual_operating_cost", "bom_no"], as_dict=True)
        report.check(f"{label}: good output equals the Work Order", D(real["good"]) == dec(wo.produced_qty) == expected["good"], real["good"])
        sle = """SELECT {} FROM `tabStock Ledger Entry` l JOIN `tabStock Entry` e ON e.name = l.voucher_no JOIN `tabStock Entry Detail` d ON d.name = l.voucher_detail_no
                 WHERE e.work_order = %s AND e.docstatus = 1 AND l.is_cancelled = 0 AND e.purpose = %s AND {}"""
        qty, value = one(sle.format("SUM(l.actual_qty), SUM(l.stock_value_difference)", "d.is_finished_item = 1"), order, "Manufacture")
        report.check(f"{label}: value equals the Stock Ledger", close(value, real["value"]) and dec(qty) == D(real["good"]), [str(value), real["value"]])
        amount, basic, added = one("""SELECT SUM(d.amount), SUM(d.basic_amount), SUM(d.additional_cost) FROM `tabStock Entry Detail` d JOIN `tabStock Entry` e ON e.name = d.parent
            WHERE e.work_order = %s AND e.docstatus = 1 AND e.purpose = 'Manufacture' AND d.is_finished_item = 1""", order)
        report.check(f"{label}: value equals the Manufacture entries", close(amount, real["value"]), [str(amount), real["value"]])
        report.check(f"{label}: material equals the entries and the ledger", close(basic, real["material"]) and
                     close(-one(sle.format("SUM(l.stock_value_difference)", "l.actual_qty < 0"), order, "Manufacture")[0], real["material"]), real["material"])
        report.check(f"{label}: work equals the added cost of the entries", close(added, real["work"]), [str(added), real["work"]])
        gl = one("""SELECT SUM(g.debit - g.credit) FROM `tabGL Entry` g WHERE g.voucher_type = 'Stock Entry' AND g.is_cancelled = 0 AND g.voucher_no IN
            (SELECT name FROM `tabStock Entry` WHERE work_order = %s AND docstatus = 1)""", order)[0]
        report.check(f"{label}: the native postings of the order balance", close(gl or 0, 0), str(gl))
        jobs = one("SELECT SUM(total_time_in_mins * hour_rate / 60) FROM `tabJob Card` WHERE work_order = %s AND docstatus = 1", order)[0]
        report.check(f"{label}: recorded work equals Job Cards and the Work Order", close(jobs, real["work_recorded"]) and close(wo.actual_operating_cost, real["work_recorded"]),
                     [str(jobs), str(wo.actual_operating_cost), real["work_recorded"]])
        report.check(f"{label}: work on output plus work in process is all recorded work", close(D(real["work"]) + D(process["work_value"]), real["work_recorded"]), process["work_value"])
        issued = one(sle.format("SUM(l.stock_value_difference)", "l.actual_qty > 0 AND e.is_return = 0"), order, "Material Transfer for Manufacture")[0]
        report.check(f"{label}: issued material equals the ledger", close(issued, real["issued"]), [str(issued), real["issued"]])
        for row in view["comparison"]["materials"]:
            used, spent = one(sle.format("-SUM(l.actual_qty), -SUM(l.stock_value_difference)", "l.actual_qty < 0 AND l.item_code = %s"), order, "Manufacture", row["item"])
            if not (dec(used) == D(row["used_qty"]) and close(spent, row["used_value"])):
                report.check(f"{label}: {row['item']} equals the ledger", False, [str(used), str(spent), row])
        report.check(f"{label}: each of {len(view['comparison']['materials'])} materials equals the ledger", True)
        unit = one("SELECT total_cost / quantity FROM tabBOM WHERE name = %s", wo.bom_no)[0]
        report.check(f"{label}: the standard of one unit equals the native BOM cost", close(unit, view["comparison"]["standard_unit"]), [str(unit), view["comparison"]["standard_unit"]])
        bridge(report, label, view)
    b, d = cost(known["B"]), cost(known["D"])
    report.equal("B: units in process, and their work by hand", [b["process"]["units"], b["process"]["work_value"]], ["220", "59812.5"])
    report.check("B: the whole issue is not charged to the first 100 lamps", D(b["recorded"]["unit"]) * 100 < D(b["recorded"]["issued"]) + D(b["recorded"]["work_recorded"]))
    report.check("B: nominal prices, shared store, open order and late baseline are declared",
                 {"open_order", "price_outlier", "shared_store", "later_baseline", "combined_rate", "overhead_missing"} <= set(codes(b)), codes(b))
    # 52 x 1,500 + 50 x (36,384 - 35,760) - 50 x 500 = 84,200; 2 x 42,000 = 84,000; 5 min at 60,000/h + 2.5 min at 72,000/h = 8,000
    report.equal("D: differences by hand", [d["comparison"]["variances"][k] for k in ("price", "usage", "time", "rate", "shared_store")], ["84200", "84000", "8000", "0", "0"])
    report.equal("D: nothing is left in process", [d["process"]["units"], d["process"]["value"]], ["0", "0"])
    report.check("D: combined hour rate and missing overhead are declared as missing data", codes(d, "missing") == ["combined_rate", "overhead_missing"], codes(d))
    levels(report, b, d)
    products(report, b, d)
    assumed = cost(known["D"], baseline=known["baseline_9w_assumed"])
    c = assumed["comparison"]
    # 82.5 minutes at 20,000/h = 27,500; standard 75 minutes = 25,000
    report.equal("D with the illustrative rule: overhead by hand, kept apart", [c["allocation"]["applied"], c["allocation"]["standard"], assumed["recorded"]["value"]],
                 ["27500", "25000", d["recorded"]["value"]])
    report.check("D with the illustrative rule: the split does not change the total", c["standard"] == d["comparison"]["standard"]
                 and close(sum(D(v["recorded"]) for v in c["kinds"].values()), d["recorded"]["work"]), c["kinds"])
    report.check("D with the illustrative rule: the assumption is declared", assumed["state"] == "Recorded, with assumptions" and {"assumed_split", "assumed_overhead"} <= set(codes(assumed)) and assumed["baseline"]["why"] == "selected", codes(assumed))
    module = cost(known["D_module"])
    report.check("A sub-assembly order has its own cost and a lamp order does not repeat its materials",
                 "RM-LED-CHIP-3030" not in {m["item"] for m in d["comparison"]["materials"]} and close(D(module["recorded"]["value"]) / 50, "36384"), module["recorded"]["value"])


def levels(report, b, d):
    """Two views of one total: what the order recorded, and the same value through all levels of the BOM."""
    known = f.facts()
    g, v = d["comparison"]["groups"], d["comparison"]["variances"]
    report.equal("D: one basis, material: standard, recorded, difference by hand", [g["material"][k] for k in ("standard", "recorded", "difference")], ["10706000", "10874200", "168200"])
    report.equal("D: one basis, work: standard, recorded, difference by hand", [g["work"][k] for k in ("standard", "recorded", "difference")], ["78750", "86750", "8000"])
    report.check("D: the summary equals the sum of its reasons", D(g["material"]["difference"]) == D(v["price"]) + D(v["usage"]) + D(v["shared_store"]) and D(g["work"]["difference"]) == D(v["time"]) + D(v["rate"]), [g, v])
    made = {o: one("SELECT SUM(total_time_in_mins * hour_rate / 60) FROM `tabJob Card` WHERE work_order = %s AND docstatus = 1", known[o])[0] for o in ("D_module", "D_driver")}
    planned = {o: one("SELECT SUM(planned_operating_cost) FROM `tabWork Order Operation` WHERE parent = %s", known[o])[0] for o in made}
    inside = d["comparison"]["levels"]["inside"]
    report.check("D: work inside sub-assemblies equals the Job Cards of the two orders that made them", close(sum(made.values()), inside["recorded"]) and inside["recorded"] == "37200", [{k: str(x) for k, x in made.items()}, inside])
    report.check("D: its standard equals the native planned cost of those orders", close(sum(planned.values()), inside["standard"]) and inside["standard"] == "36000", [{k: str(x) for k, x in planned.items()}, inside])
    # Purchased material from the ledger of the two sub-assembly orders, plus what batch D bought for itself
    bought = -one("""SELECT SUM(l.stock_value_difference) FROM `tabStock Ledger Entry` l JOIN `tabStock Entry` e ON e.name = l.voucher_no WHERE e.work_order IN (%s, %s, %s) AND e.purpose = 'Manufacture'
        AND l.is_cancelled = 0 AND l.actual_qty < 0 AND l.item_code LIKE 'RM-%%'""", known["D"], known["D_module"], known["D_driver"])[0]
    material = d["comparison"]["levels"]["material"]
    report.check("D: purchased material of all levels equals the ledger of the three orders", close(bought, material["recorded"]) and material["recorded"] == "10837000", [str(bought), material])
    for side, total in (("standard", d["comparison"]["standard"]), ("recorded", d["recorded"]["value"])):
        report.check(f"D: both views have the same {side} total", sum(D(x[side]) for x in d["comparison"]["levels"].values()) == sum(D(x[side]) for x in g.values()) == D(total), total)
    report.equal("D: the orders that made the sub-assemblies", d["makers"], {"LED-MODULE-STANDARD": [known["D_module"]], "DRIVER-ASSEMBLY-STANDARD": [known["D_driver"]]})
    report.check("D: is conclusive", d["conclusive"])
    report.check("B: opening stock proves no maker, so the work inside is missing and not zero", b["makers"] == {"LED-MODULE-STANDARD": None, "DRIVER-ASSEMBLY-STANDARD": None}
                 and b["comparison"]["levels"]["inside"]["recorded"] is None and b["comparison"]["levels"]["material"]["recorded"] is None and "inside_unknown" in codes(b), b["comparison"]["levels"])
    report.check("B: is not conclusive", not b["conclusive"])
    left = one("""SELECT SUM(l.stock_value_difference) FROM `tabStock Ledger Entry` l JOIN `tabStock Entry` e ON e.name = l.voucher_no JOIN `tabWork Order` w ON w.name = e.work_order
        WHERE w.name = %s AND l.warehouse = w.wip_warehouse AND l.is_cancelled = 0""", known["B"])[0]
    report.check("B: issued less used equals the ledger of the production store", close(left, b["process"]["ledger_value"]) and b["process"]["ledger_value"] == "13380000", [str(left), b["process"]["ledger_value"]])
    report.equal("B: material in production by hand, 220 x (38,000 + 6 x 1,000)", b["process"]["material_value"], "9680000")
    report.check("B: the gap between the two figures is the shared store effect", D(b["process"]["material_value"]) - D(b["process"]["ledger_value"]) == D(b["comparison"]["variances"]["shared_store"]) == -3700000)
    store = one("SELECT SUM(b.stock_value) FROM tabBin b JOIN `tabWork Order` w ON w.wip_warehouse = b.warehouse WHERE w.name = %s", known["B"])[0]
    report.check("B: the whole production store is worth more than the part of this order, and is not assigned to it", D(str(store)) > D(b["process"]["ledger_value"]) and
                 "shared_process" in codes(b) and [i["count"] for i in b["issues"] if i["code"] == "shared_process"] == [1], str(store))


def products(report, b, d):
    """The two products have one standard because their BOMs are the same, not because a source was mixed up."""
    known = f.facts()
    for view, name, item in ((b, known["baseline_12w"], s.ITEM_B), (d, known["baseline_9w"], s.ITEM_A)):
        row = frappe.db.get_value(BASELINE, name, ["item", "bom", "total_cost"], as_dict=True)
        wo = frappe.db.get_value("Work Order", view["order"]["name"], ["bom_no", "production_item"], as_dict=True)
        report.check(f"{item}: order, baseline and BOM belong together", view["baseline"]["name"] == name and view["standard"]["item"] == row.item == wo.production_item == item
                     and view["standard"]["bom"] == row.bom == wo.bom_no == frappe.db.get_value("BOM", {"item": item, "is_default": 1, "docstatus": 1}, "name"), [row, wo])
    lines = {item: frappe.db.sql("""SELECT i.item_code, i.stock_qty, i.stock_uom, i.rate, i.bom_no FROM `tabBOM Item` i JOIN tabBOM b ON b.name = i.parent WHERE b.item = %s AND b.is_default = 1 ORDER BY i.idx""", item)
             for item in (s.ITEM_A, s.ITEM_B)}
    steps = {item: frappe.db.sql("""SELECT o.operation, o.workstation, o.time_in_mins, o.hour_rate FROM `tabBOM Operation` o JOIN tabBOM b ON b.name = o.parent WHERE b.item = %s AND b.is_default = 1 ORDER BY o.idx""", item)
             for item in (s.ITEM_A, s.ITEM_B)}
    report.check("9W and 12W: the native BOMs have the same lines and operations", lines[s.ITEM_A] == lines[s.ITEM_B] and steps[s.ITEM_A] == steps[s.ITEM_B] and len(lines[s.ITEM_A]) == 7, lines[s.ITEM_A])
    report.refused("the baseline of another product is refused", lambda: cost(known["B"], baseline=known["baseline_9w"]), frappe.ValidationError, "not approved for this product")


# Who may see a cost ---------------------------------------------------------------------

def rights(report):
    known = f.facts()
    order, item = known["D"], s.ITEM_A
    for user in ("planner", "purchasing", "warehouse", "shopfloor", "sales", "demand", "outsider", "limited", "master"):
        for label, call in (("get_cost", lambda: api.get_cost(order)), ("get_standard", lambda: api.get_standard(s.COMPANY, item)), ("get_orders", lambda: api.get_orders(s.COMPANY, item))):
            report.refused(f"{user}: {label} is refused", lambda: as_user(user, call), frappe.PermissionError)
    with s.acting("Guest"):
        report.refused("a visitor is refused", lambda: api.get_cost(order), frappe.PermissionError)
    for user in ("manager", "auditor"):
        report.equal(f"{user}: sees the cost", cost(order, user)["recorded"]["unit"], "219219")
        report.check(f"{user}: opens the page", as_user(user, frappe.get_doc("Page", "production-cost").is_permitted))
    for user in ("planner", "warehouse", "shopfloor"):
        report.check(f"{user}: the page is closed", not as_user(user, frappe.get_doc("Page", "production-cost").is_permitted))
    report.refused("an unknown order looks like a forbidden one", lambda: cost("MFG-WO-0000-00000"), frappe.PermissionError, "not available")
    report.refused("a list instead of a name is refused", lambda: cost(["like", "%"]), frappe.PermissionError, "not available")
    report.refused("another Company is refused", lambda: as_user("manager", api.get_standard, "No Such Company", item), frappe.PermissionError)
    # One hidden record behind a total hides the whole answer.
    for allow, value, what in (("Warehouse", "Stores - LMD", "warehouse"), ("Work Order", known["B"], "order")):
        rule = frappe.get_doc({"doctype": "User Permission", "user": s.email("manager2"), "allow": allow, "for_value": value, "apply_to_all_doctypes": 1}).insert()
        frappe.db.commit()
        report.refused(f"a viewer limited to another {what} gets no figure", lambda: cost(order, "manager2"), frappe.PermissionError, "not available")
        rule.delete()
        frappe.db.commit()
    report.equal("the same viewer sees it again without the limit", cost(order, "manager2")["recorded"]["value"], "10960950")
    rule = frappe.get_doc({"doctype": "User Permission", "user": s.email("manager2"), "allow": "Purchase Order", "for_value": "PUR-ORD-2026-00052", "apply_to_all_doctypes": 1}).insert()
    frappe.db.commit()
    view = cost(order, "manager2")
    report.check("a hidden order price is left out, the cost stays", view["recorded"]["value"] == "10960950" and known["D_order"] not in json.dumps(view), view["prices"])
    rule.delete()
    frappe.db.commit()
    leaks(report, known)
    # Baseline authority
    report.refused("the Planner cannot prepare a baseline", lambda: f.prepare("planner", item, 50, 2), frappe.PermissionError)
    report.refused("the Auditor cannot prepare a baseline", lambda: f.prepare("auditor", item, 50, 2), frappe.PermissionError)
    draft = f.prepare("master2", item, 50, 2)
    report.refused("the person who prepared it cannot approve it", lambda: f.decide("master2", draft), frappe.PermissionError, "another person")
    report.refused("Master Data cannot approve", lambda: f.decide("master", draft), frappe.PermissionError)
    report.refused("a draft cannot be used for a comparison", lambda: cost(order, baseline=draft), frappe.ValidationError, "not approved")
    f.decide("manager", draft, approve=False)
    report.equal("a draft can be discarded", frappe.db.get_value(BASELINE, draft, "state"), "Discarded")


def leaks(report, known):
    """Other doors to the same figures: the general API, error texts, several roles, and a right that was taken away."""
    figures = ("219219", "215695", "10960950", "10784750", "176200", "37200", "35760", "36384")
    name = known["baseline_9w"]
    doors = {"get_baseline": lambda: api.get_baseline(name), "get_components": lambda: api.get_components(s.COMPANY, s.ITEM_A),
        "client.get": lambda: s.api("frappe.client.get", doctype=BASELINE, name=name), "client.get_list": lambda: s.api("frappe.client.get_list", doctype=BASELINE, fields='["name","total_cost","content_json"]'),
        "client.get_value": lambda: s.api("frappe.client.get_value", doctype=BASELINE, filters=name, fieldname="total_cost"),
        "form load": lambda: s.api("frappe.desk.form.load.getdoc", doctype=BASELINE, name=name), "report view": lambda: s.api("frappe.desk.reportview.get", doctype=BASELINE, fields='["`tabLED Standard Cost Baseline`.`total_cost`"]'),
        "page": lambda: s.api("frappe.desk.desk_page.getpage", name="production-cost")}
    for user in ("planner", "purchasing", "warehouse", "shopfloor", "sales", "demand"):
        passed = []
        for label, call in doors.items():
            try:
                as_user(user, call)
                passed.append(label)
            except Exception as error:  # Any answer is read: a refusal must carry no figure.
                said = str(error) + json.dumps(frappe.local.message_log, default=str) + json.dumps(frappe.local.response, default=str)
                passed += [f"{label}: {figure}" for figure in figures if figure in said]
            frappe.db.rollback()
            frappe.local.message_log = []
        report.equal(f"{user}: {len(doors)} other doors give no cost", passed, [])
    texts = []
    for order in (known["D"], known["B"], "MFG-WO-0000-00000", "' OR 1=1 --", "", None):
        try:
            cost(order, "planner")
        except frappe.PermissionError as error:
            texts.append(str(error) + json.dumps(frappe.local.message_log, default=str))
        frappe.db.rollback()
        frappe.local.message_log = []
    report.check("a refused role gets the same answer for a real, an unknown and a malformed order, without a figure or a name", len(texts) == 6 and len(set(texts)) == 1
                 and not any(t in texts[0] for t in (*figures, "MFG-WO")), texts[0])
    report.equal("two roles together: Planner and Production Manager sees the cost by the second role", cost(known["D"], "combined")["recorded"]["unit"], "219219")
    doc = frappe.get_doc("User", s.email("combined"))
    doc.remove_roles("LED Production Manager")
    frappe.db.commit()
    report.refused("the same user without that role is refused at the next request", lambda: cost(known["D"], "combined"), frappe.PermissionError)
    doc.add_roles("LED Production Manager")
    frappe.db.commit()
    # The work inside a sub-assembly comes from another Work Order. Without a right on it the figure is missing, not shown.
    s_wh = frappe.get_doc({"doctype": "User Permission", "user": s.email("manager2"), "allow": "Work Order", "for_value": known["D"], "apply_to_all_doctypes": 0, "applicable_for": "Work Order"}).insert()
    frappe.db.commit()
    view = cost(known["D"], "manager2")
    report.check("an unreadable sub-assembly order hides its name and its work", view["comparison"]["levels"]["inside"]["recorded"] is None and known["D_module"] not in json.dumps(view)
                 and "37200" not in json.dumps(view), view["comparison"]["levels"])
    s_wh.delete()
    frappe.db.commit()
    seen = {}
    for user in ("planner", "warehouse", "shopfloor"):  # Recorded as a fact about ERPNext, outside this feature: what a native form already shows.
        entry = as_user(user, lambda: s.api("frappe.client.get", doctype="Stock Entry", name=known["D_made"][0]))
        bom = as_user(user, lambda: s.api("frappe.client.get", doctype="BOM", name="BOM-LED-DOWNLIGHT-9W-001"))
        seen[user] = {"Stock Entry value of the lamps": next((r.get("amount") for r in entry["items"] if r.get("is_finished_item")), None), "BOM total cost": bom.get("total_cost")}
    report.check("what the native forms show to roles that this page refuses", len(seen) == 3, seen)
    native = {user: [d for d in ("BOM", "Item Price", "Work Order", "Job Card", "Stock Entry", "Stock Ledger Entry", "Purchase Order", "Purchase Receipt", BASELINE)
                     if as_user(user, frappe.has_permission, d, "read")] for user in ("planner", "warehouse", "shopfloor", "purchasing", "auditor", "manager")}
    report.check("native rights are listed as they are, and none of them opens the baseline to the four refused roles", all(BASELINE not in native[u] for u in ("planner", "warehouse", "shopfloor", "purchasing")), native)


# The history of a baseline ----------------------------------------------------------------

def history(report):
    known = f.facts()
    item, name = s.ITEM_A, known["baseline_9w"]
    bom = frappe.db.get_value("BOM", {"item": item, "is_default": 1}, "name")
    before, row = cost(known["D"]), frappe.db.get_value(BASELINE, name, "*", as_dict=True)

    def change(user, **values):
        def call():
            doc = frappe.get_doc(BASELINE, name)
            doc.update(values)
            doc.save(ignore_permissions=True)
        return lambda: as_user(user, call)
    for user in ("manager", "master", "Administrator"):
        report.refused(f"{user}: an approved baseline cannot be edited", change(user, total_cost=1), frappe.PermissionError)
        report.refused(f"{user}: an approved baseline cannot be deleted", lambda: as_user(user, frappe.delete_doc, BASELINE, name), frappe.PermissionError)
    with s.acting("manager"):
        report.refused("the general API cannot change it", lambda: s.api("frappe.client.set_value", doctype=BASELINE, name=name, fieldname="total_cost", value=1), frappe.PermissionError)
        report.refused("the general API cannot create one", lambda: s.api("frappe.client.insert", doc=json.dumps({"doctype": BASELINE, "company": s.COMPANY, "item": item, "bom": bom,
                       "state": "Approved"})), frappe.PermissionError)
    report.refused("an approved baseline cannot be discarded", lambda: f.decide("manager", name, approve=False), frappe.ValidationError, "already decided")
    report.refused("a start date in the past is refused", lambda: f.prepare("master", item, 50, -1), frappe.ValidationError, "past")
    same = f.prepare("master", item, 50, 1)
    report.refused("a second version cannot start on a used date", lambda: f.decide("manager", same), frappe.ValidationError, "later start date")
    later = f.prepare("master", item, 50, 3)
    report.refused("a stale screen cannot approve", lambda: f.decide("manager", later, modified="2026-01-01 00:00:00"), frappe.ValidationError, "reload")
    # A native price change between preparation and approval
    price = frappe.db.get_value("Item Price", {"item_code": s.SINK, "buying": 1}, ["name", "price_list_rate", "modified"], as_dict=True)
    frappe.db.set_value("Item Price", price.name, "price_list_rate", price.price_list_rate + 1000)
    frappe.db.commit()
    report.refused("a price that changed after preparation stops the approval", lambda: f.decide("manager", later), frappe.ValidationError, "changed after")
    frappe.db.set_value("Item Price", price.name, {"price_list_rate": price.price_list_rate, "modified": price.modified}, update_modified=False)
    frappe.db.commit()
    f.decide("manager", later)
    after = cost(known["D"])
    report.check("a new version does not change an earlier comparison", after["baseline"]["name"] == name and after["comparison"] == before["comparison"], after["baseline"])
    report.equal("the approved row is the same", frappe.db.get_value(BASELINE, name, "*", as_dict=True), row)
    frappe.db.set_value(BASELINE, name, "content_json", row.content_json.replace('"42000"', '"1"'), update_modified=False)
    report.refused("content changed inside the database is not used", lambda: api_as("manager", known["D"]), frappe.ValidationError, "fingerprint")
    report.equal("the test change is undone", frappe.db.get_value(BASELINE, name, "content_json"), row.content_json)
    plan = as_user("manager", api.get_standard, s.COMPANY, "LED-MODULE-STANDARD")
    report.check("without an approved version the standard is provisional", plan["baseline"]["approved"] is False and plan["standard"]["total"] == "35760", plan["baseline"])


def api_as(user, order):
    """Without the commit of `as_user`, so that a test change never reaches the database."""
    with s.acting(user):
        return api.get_cost(order)


# Incomplete and changing sources. The site is restored after this phase. -------------------------

def submit_cards(order, qty, timed=True):
    for name in frappe.get_all("Job Card", filters={"work_order": order, "docstatus": 0}, pluck="name", order_by="sequence_id, name"):
        with s.acting("manager"):
            doc = frappe.get_doc("Job Card", name)
            doc.set("time_logs", [])
            doc.append("time_logs", {"completed_qty": qty, **({"from_time": f"{nowdate()} 12:00:00", "to_time": f"{nowdate()} 12:30:00"} if timed else {})})
            s.submit(s.save(doc))


def boundaries(report):
    known = f.facts()
    order = known["D"]
    leaves = {"RM-LED-PCB-ALUMINUM": 40, "RM-LED-CHIP-3030": 240, "RM-THERMAL-PASTE": 40, "RM-DRIVER-PCB": 40, "RM-DRIVER-IC-ACDC": 40, "RM-WIRE-CONNECTOR": 80, "RM-SILICONE-WIRE": 80,
              "RM-ALUMINUM-HOUSING": 45, s.SINK: 40, "RM-POLYCARBONATE-DIFFUSER": 40, "RM-PACKAGING-CARTON": 40}
    prices = {i: frappe.db.get_value("Item Price", {"item_code": i, "buying": 1}, "price_list_rate", order_by="creation") for i in leaves}
    f.buy(leaves, **prices)

    lot = f.work_order(s.ITEM_A, 10, multi=1)
    f.stock(lot, "Material Transfer for Manufacture", 10, extra={"RM-ALUMINUM-HOUSING": 3})
    empty = cost(lot)
    report.check("no output: no unit cost and no comparison", empty["state"] == "No output yet" and empty["recorded"]["unit"] is None and empty["comparison"] is None, empty["recorded"])
    report.check("no output: the whole issue is in process", D(empty["process"]["material_value"]) == D(empty["recorded"]["issued"]) > 0, empty["process"]["material_value"])
    submit_cards(lot, 10)
    f.stock(lot, "Manufacture", 10)
    multi = cost(lot)
    lines = {m["item"]: m for m in multi["comparison"]["materials"]}
    report.check("multi-level order: raw materials of all levels, no sub-assembly line", "LED-MODULE-STANDARD" not in lines and lines["RM-LED-CHIP-3030"]["standard_qty"] == "60", sorted(lines))
    report.check("multi-level order: the same standard for one lamp", multi["comparison"]["standard_unit"] == cost(order)["comparison"]["standard_unit"], multi["comparison"]["standard_unit"])
    bridge(report, "multi-level order", multi)
    report.check("multi-level order: three housings are still in the workshop", "material_left" in codes(multi) and [m["qty"] for m in multi["process"]["materials"]] == ["3"], multi["process"]["materials"])
    with s.acting("warehouse"):
        back = s.submit(s.insert(s.api("erpnext.manufacturing.doctype.work_order.work_order.make_stock_return_entry", work_order=lot)))
    returned = cost(lot)
    report.check("a return leaves the product value and clears the workshop", returned["recorded"]["value"] == multi["recorded"]["value"] and returned["process"]["materials"] == []
                 and close(returned["recorded"]["returned"], 3 * 42000) and "material_left" not in codes(returned), [back.name, returned["recorded"]["returned"]])

    blind = f.work_order("LED-MODULE-STANDARD", 10)
    f.stock(blind, "Material Transfer for Manufacture", 10)
    submit_cards(blind, 10, timed=False)
    f.stock(blind, "Manufacture", 10)
    view = cost(blind)
    step = view["operations"][0]
    added = one("SELECT SUM(total_additional_costs) FROM `tabStock Entry` WHERE work_order = %s AND purpose = 'Manufacture'", blind)[0]
    report.check("no Job Card time: declared missing, with the cost that ERPNext used", "time_missing" in codes(view, "missing") and view["state"] == "Recorded, with gaps"
                 and close(step["absorbed"], added or 0), [step, str(added)])
    report.check("no Job Card time: minutes are not shown as measured", view["comparison"] is None or not view["comparison"]["operations"][0]["timed"], view["comparison"] and view["comparison"]["operations"])

    held = f.work_order("DRIVER-ASSEMBLY-STANDARD", 10)
    f.stock(held, "Material Transfer for Manufacture", 10)
    with s.acting("manager"):
        card = frappe.get_doc("Job Card", frappe.db.get_value("Job Card", {"work_order": held, "docstatus": 0}))
        card.append("time_logs", {"from_time": f"{nowdate()} 13:00:00", "to_time": f"{nowdate()} 13:30:00", "completed_qty": 10})
        s.save(card)
    view = cost(held)
    report.check("a Job Card that is not submitted is declared and not counted", "draft_time" in codes(view, "missing") and view["recorded"]["work_recorded"] == "0", view["operations"])

    # A revaluation: freight of 520,000 on the receipt of batch D, spread over its materials
    before = cost(order)
    receipt = frappe.get_doc("Purchase Receipt", known["D_receipt"])
    account = frappe.db.get_value("Account", {"company": s.COMPANY, "account_type": "Expenses Included In Valuation", "is_group": 0}) or \
        frappe.db.get_value("Account", {"company": s.COMPANY, "root_type": "Expense", "is_group": 0}, "name")
    voucher = frappe.get_doc({"doctype": "Landed Cost Voucher", "company": s.COMPANY, "posting_date": nowdate(), "distribute_charges_based_on": "Amount",
        "purchase_receipts": [{"receipt_document_type": "Purchase Receipt", "receipt_document": receipt.name, "supplier": receipt.supplier, "grand_total": receipt.base_grand_total}],
        "taxes": [{"description": "Vận chuyển (tình huống kiểm thử)", "expense_account": account, "amount": 520000}]})
    voucher.run_method("get_items_from_purchase_receipts")
    voucher.insert()
    voucher.submit()
    frappe.db.commit()
    waiting = cost(order)
    queued = frappe.get_all("Repost Item Valuation", filters={"status": ["in", ["Queued", "In Progress"]], "voucher_no": ["in", [receipt.name]]}, pluck="name") or \
        frappe.get_all("Repost Item Valuation", filters={"status": "Queued", "creation": [">=", voucher.creation]}, pluck="name")
    report.check("a waiting revaluation is declared", queued and "repost" in codes(waiting, "missing"), [queued, codes(waiting)])
    from erpnext.stock.doctype.repost_item_valuation.repost_item_valuation import repost
    for name in queued:
        repost(frappe.get_doc("Repost Item Valuation", name))
        frappe.db.commit()
    moved = cost(order)
    value = one("""SELECT SUM(l.stock_value_difference) FROM `tabStock Ledger Entry` l JOIN `tabStock Entry Detail` d ON d.name = l.voucher_detail_no AND d.is_finished_item = 1
        WHERE l.voucher_no IN (%s, %s) AND l.is_cancelled = 0""", *known["D_made"])[0]
    report.check("after the revaluation the value follows the Stock Ledger", close(value, moved["recorded"]["value"]) and D(moved["recorded"]["value"]) > D(before["recorded"]["value"]),
                 [before["recorded"]["value"], moved["recorded"]["value"], str(value)])
    report.check("after the revaluation only the price part moved", all(moved["comparison"]["variances"][k] == before["comparison"]["variances"][k] for k in ("usage", "time", "rate")),
                 [before["comparison"]["variances"], moved["comparison"]["variances"]])
    bridge(report, "after the revaluation", moved)
    report.check("after the revaluation nothing is waiting", "repost" not in codes(moved), codes(moved))

    with s.acting("Administrator"):  # No LED role may cancel a posted stock entry.
        s.api("frappe.client.cancel", doctype="Stock Entry", name=known["D_made"][1])
        frappe.db.commit()
    less = cost(order)
    report.check("a cancelled receipt of goods leaves the output and is declared", less["recorded"]["good"] == "30" and less["state"] == "Interim" and "cancelled" in codes(less)
                 and known["D_made"][1] not in [d["name"] for d in less["documents"]], [less["state"], less["recorded"]])
    bridge(report, "after the cancellation", less)
    report.check("after the cancellation the work of 20 lamps is in process", close(less["process"]["work_value"], "34700"), less["process"]["work_value"])


# Loss and disassembly with native documents. Run as `trial limits`, so nothing stays. -----------------

def limits(report):
    known = f.facts()
    leaves = {"RM-LED-PCB-ALUMINUM": 20, "RM-LED-CHIP-3030": 120, "RM-THERMAL-PASTE": 20}
    f.buy(leaves, **{"RM-LED-PCB-ALUMINUM": 18000, "RM-LED-CHIP-3030": 2500, "RM-THERMAL-PASTE": 3000})  # the chip costs 100 more than its standard
    module = known["D_module"]
    content = f.prepare("master", "LED-MODULE-STANDARD", 10)
    f.decide("manager", content)

    lot = f.work_order("LED-MODULE-STANDARD", 10)
    f.stock(lot, "Material Transfer for Manufacture", 10)
    submit_cards(lot, 10)
    with s.acting("warehouse"):
        doc = s.api("erpnext.manufacturing.doctype.work_order.work_order.make_stock_entry", work_order_id=lot, purpose="Manufacture", qty=10)
        doc.process_loss_qty = 1
        for row in doc.get("items"):
            if row.is_finished_item:
                row.qty = row.transfer_qty = 9
        s.submit(s.insert(doc))
    view, wo = cost(lot), frappe.db.get_value("Work Order", lot, ["status", "produced_qty", "process_loss_qty"], as_dict=True)
    report.check("loss: the native order has 9 good units and 1 lost", [wo.status, float(wo.produced_qty), float(wo.process_loss_qty)] == ["Completed", 9, 1] and view["recorded"]["good"] == "9", wo)
    c = view["comparison"]
    # One lost module holds 35,400 of material by the standard; 60 chips x 100 = 6,000 of price
    report.equal("loss: its material by hand, apart from the normal quantity", [c["abnormal_units"], c["variances"]["abnormal_loss"], c["variances"]["usage"], c["variances"]["price"]], ["1", "35400", "0", "6000"])
    report.check("loss: it is declared", "abnormal_loss" in codes(view), codes(view))
    bridge(report, "loss", view)

    whole = f.work_order("LED-MODULE-STANDARD", 10)
    f.stock(whole, "Material Transfer for Manufacture", 10)
    submit_cards(whole, 10)
    made = f.stock(whole, "Manufacture", 10)
    before = cost(whole)
    with s.acting("warehouse"):
        doc = s.api("erpnext.manufacturing.doctype.work_order.work_order.make_stock_entry", work_order_id=whole, purpose="Disassemble", qty=4, source_stock_entry=made)
        s.submit(s.insert(doc))
    view = cost(whole)
    report.check("disassembly: the batch compared before it", before["comparison"] is not None and before["recorded"]["good"] == "10")
    report.check("disassembly: the page names it and gives no difference", view["comparison"] is None and not view["conclusive"] and "disassembled" in codes(view, "missing")
                 and view["state"] == "Recorded, with gaps", [view["state"], codes(view)])
    report.equal("disassembly: the units by hand", [i["qty"] for i in view["issues"] if i["code"] == "disassembled"], ["4"])

    # Four lamps from a store that holds modules of two batches with different work in each unit: the ledger cannot say which ones went in.
    n = 4
    f.buy({"RM-DRIVER-PCB": n, "RM-DRIVER-IC-ACDC": n, "RM-WIRE-CONNECTOR": 2 * n, "RM-SILICONE-WIRE": 2 * n, "RM-ALUMINUM-HOUSING": n, s.SINK: n, "RM-POLYCARBONATE-DIFFUSER": n, "RM-PACKAGING-CARTON": n},
          **{"RM-DRIVER-PCB": 35000, "RM-DRIVER-IC-ACDC": 28000, "RM-WIRE-CONNECTOR": 3500, "RM-SILICONE-WIRE": 5000, "RM-ALUMINUM-HOUSING": 42000, s.SINK: 38000, "RM-POLYCARBONATE-DIFFUSER": 12000,
             "RM-PACKAGING-CARTON": 6000})
    driver = f.work_order("DRIVER-ASSEMBLY-STANDARD", n)
    lamp = f.work_order(s.ITEM_A, n)
    for order in (driver, lamp):
        f.stock(order, "Material Transfer for Manufacture", n)
        submit_cards(order, n)
        f.stock(order, "Manufacture", n)
    view = cost(lamp)
    report.equal("mixed modules: no order is named for them, the driver is traced", view["makers"], {"LED-MODULE-STANDARD": None, "DRIVER-ASSEMBLY-STANDARD": [driver]})
    report.check("mixed modules: the work inside is missing, and the total is still explained", view["comparison"]["levels"]["inside"]["recorded"] is None and "inside_unknown" in codes(view), view["comparison"]["levels"])
    bridge(report, "mixed modules", view)
    report.check("an earlier batch keeps its figures", cost(module)["recorded"]["value"] == "1819200")


# Reading changes nothing, waits for nobody, and is quick ----------------------------------------

def reading(report):
    import pymysql

    known, cfg = f.facts(), frappe.conf
    before, rows = f.ledger_state(), frappe.db.sql("SELECT COUNT(*), MAX(modified) FROM `tabLED Standard Cost Baseline`")
    calls = {"get_cost B": lambda: api.get_cost(known["B"]), "get_cost D": lambda: api.get_cost(known["D"]), "get_cost D, other baseline": lambda: api.get_cost(known["D"], known["baseline_9w_assumed"]),
             "get_standard 12W": lambda: api.get_standard(s.COMPANY, s.ITEM_B), "get_orders 12W": lambda: api.get_orders(s.COMPANY, s.ITEM_B)}
    other = pymysql.connect(host=cfg.db_host or "127.0.0.1", port=int(cfg.db_port or 3306), user=cfg.db_name, password=cfg.db_password, database=cfg.db_name)
    with other, other.cursor() as cursor:
        # Another transaction holds the order, its stock and ledger rows for writing.
        cursor.execute("SELECT name FROM `tabWork Order` WHERE name = %s FOR UPDATE", (known["D"],))
        cursor.execute("SELECT name FROM `tabStock Ledger Entry` WHERE voucher_no = %s FOR UPDATE", (known["D_made"][0],))
        cursor.execute("SELECT name FROM tabBin WHERE warehouse = %s FOR UPDATE", (f.WIP,))
        frappe.db.commit()
        started = time.perf_counter()
        with s.acting("manager"):
            api.get_cost(known["D"])
        report.check("the view does not wait for a writer", time.perf_counter() - started < 1, round(time.perf_counter() - started, 3))
        other.rollback()
        # The reading transaction is still open here. A writer can lock every row that it read at once.
        taken, rows_read = [], {"Work Order": [known["D"]], "Stock Entry": [known["D_issue"], *known["D_made"]], "BOM": frappe.get_all("BOM", {"item": s.ITEM_A}, pluck="name"),
            "Job Card": frappe.get_all("Job Card", {"work_order": known["D"]}, pluck="name"), BASELINE: [known["baseline_9w"]],
            "Stock Ledger Entry": frappe.get_all("Stock Ledger Entry", {"voucher_no": ["in", known["D_made"]]}, pluck="name"), "Bin": frappe.get_all("Bin", {"warehouse": f.WIP}, pluck="name")}
        try:
            for doctype, names in rows_read.items():
                cursor.execute(f"SELECT name FROM `tab{doctype}` WHERE name IN %s FOR UPDATE NOWAIT", (names,))
                taken.append(f"{doctype}: {len(cursor.fetchall())}")
        except pymysql.err.OperationalError as error:
            taken.append(str(error))
        report.check("a writer can lock every row while the view is still open", len(taken) == len(rows_read) and not any("error" in x.lower() or x.endswith(": 0") for x in taken), taken)
        other.rollback()
    timing = {}
    for label, call in calls.items():
        spent = []
        for _ in range(20):
            frappe.db.commit()
            with s.acting("manager"):
                frappe.local.response = frappe._dict(docs=[])
                begin = time.perf_counter()
                call()
                spent.append((time.perf_counter() - begin) * 1000)
        timing[label] = {"first_ms": round(spent[0], 1), "median_ms": round(sorted(spent)[10], 1), "max_ms": round(max(spent), 1)}
    report.check("each read of the page answers within 1 second", all(t["max_ms"] < 1000 for t in timing.values()), timing)
    print(json.dumps(timing, indent=1))
    frappe.db.commit()
    after = f.ledger_state()
    report.equal("no document, Bin, stock ledger or general ledger row changed", [k for k in before if before[k] != after[k]], [])
    report.equal("no baseline changed", frappe.db.sql("SELECT COUNT(*), MAX(modified) FROM `tabLED Standard Cost Baseline`"), rows)
    for name in ("get_cost", "get_standard", "get_orders", "get_baseline", "get_components"):
        report.check(f"{name} accepts GET only", frappe.allowed_http_methods_for_whitelisted_func[getattr(api, name)] == ["GET"])


# The demonstration accounts read Vietnamese ------------------------------------------------------

def language(report):
    for key in json.loads((s.RUNTIME / "users.json").read_text()):
        frappe.db.set_value("User", s.email(key), "language", "vi")
    frappe.db.commit()
    frappe.clear_cache()
    report.check("the demonstration accounts use Vietnamese", frappe.db.get_value("User", s.email("manager"), "language") == "vi")
