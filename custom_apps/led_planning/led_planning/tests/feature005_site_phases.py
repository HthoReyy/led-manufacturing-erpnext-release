"""Phases of the isolated Feature 005 acceptance run (see feature005_site_suite)."""
from datetime import timedelta
from decimal import ROUND_CEILING, Decimal
import json

import frappe
from frappe.utils import getdate, nowdate

from led_planning.adapters import procurement_planning as api
from led_planning.services import procurement_proposal as service
from led_planning.tests.feature005_site_suite import (A, APP, B, C, CARTON, CHIP, COMPANY, HOUSE, HOUSING, OTHER, SITE, SITES, STORES,
    calculate_run, connect, counts, email, hand_over as site_hand_over, new_forecast, require)

DOC = service.DOCTYPE
D = lambda v: Decimal(str(v))


def ceiling(value, step):
    return (D(value) / D(step)).to_integral_value(rounding=ROUND_CEILING) * D(step)


def day(offset):
    return str(getdate(nowdate()) + timedelta(days=offset))


def modified(name):
    return str(frappe.db.get_value(DOC, name, "modified", cache=False))


def cleanup_open(suite):
    """Close proposals of an earlier run through the normal actions."""
    for row in frappe.get_all(DOC, filters={"state": ["in", ["Draft", "Pending Approval", "Approved"]]}, fields=["name", "state"]):
        doc = frappe.get_doc(DOC, row.name)
        history = json.loads(doc.history_json)
        key = {email(k): k for k in ("planner", "officer", "officer2", "combined")}
        if doc.state == "Pending Approval":
            who = next(e["user"] for e in reversed(history) if e["action"] == "Submitted")
            suite.call(key[who], api.withdraw, row.name, str(doc.modified))
            doc.reload()
        who = "manager" if doc.state == "Approved" else key[history[0]["user"]]
        suite.call(who, api.cancel, row.name, str(doc.modified), "Earlier test run closed")
    for name in frappe.get_all("Stock Entry", filters={"docstatus": 1, "creation": [">", "2026-12-19"]}, pluck="name"):
        frappe.get_doc("Stock Entry", name).cancel()
        frappe.db.commit()


def close_orders(suite):
    """Take independent orders of an earlier run out of supply by the native Close action.

    An order linked to a Material Request stays open: a closed one makes its planning lineage ambiguous.
    """
    from erpnext.buying.doctype.purchase_order.purchase_order import update_status
    linked = set(frappe.get_all("Purchase Order Item", filters={"docstatus": 1, "material_request": ["is", "set"]}, pluck="parent"))
    for name in frappe.get_all("Purchase Order", filters={"docstatus": 1, "status": ["not in", ["Closed", "Completed"]],
                                                           "supplier": ["like", "F005 Payment%"]}, pluck="name"):
        if name not in linked:
            suite.call("officer", update_status, "Closed", name)


def rule(suite, supplier, minimum, packing, item=CHIP, company=COMPANY, **extra):
    if frappe.db.exists("LED Supplier Order Rule", {"supplier": supplier, "item_code": item, "company": company, "disabled": 0}):
        return
    def create():
        return frappe.get_doc({"doctype": "LED Supplier Order Rule", "company": company, "supplier": supplier, "item_code": item,
            "uom": "Nos", "minimum_qty": minimum, "packing_multiple": packing, "evidence_type": "Supplier email",
            "evidence_reference": "Synthetic F005 test evidence", "valid_from": "2026-12-01", **extra}).insert().name
    return suite.call("officer", create)


def lead_price(supplier, item, rate, lead):
    """Test master data: a supplier-specific lead time on the existing price."""
    name = frappe.db.get_value("Item Price", {"supplier": supplier, "item_code": item})
    if frappe.db.get_value("Item Price", name, "lead_time_days") != lead:
        doc = frappe.get_doc("Item Price", name)
        doc.update({"lead_time_days": lead, "price_list_rate": rate})
        doc.save()
        frappe.db.commit()


def spec(key, supplier, *lines, **extra):
    return {"key": key, "supplier": supplier, "deliveries": [{"order_date": d, **({"qty": q} if q else {})} for d, q in lines], **extra}


def approved(suite, run, item, supplier, first=None, last=None, officer="officer", manager="manager", specs=None, selected="A",
             reason="Test selection", advance=None, replace=None):
    name = suite.call("planner", site_hand_over, run, [item], first, last)[0]["name"]
    specs = specs or [spec("A", supplier, (nowdate(), None))]
    suite.call(officer, api.save_alternatives, name, specs, modified(name), selected, reason, advance)
    suite.call(officer, api.submit_proposal, name, modified(name))
    suite.call(manager, api.decide, name, "Approved", modified(name), "Agreed", replace)
    return name


def phase_a(suite):
    cleanup_open(suite)
    close_orders(suite)
    suite.check("Setup: earlier received housings used by a native stock issue", lambda: use_stock(HOUSING), required=True)
    start, state = counts(), {}
    first, last = day(16), day(32)
    for supplier, minimum, packing in ((A, 500, 500), (B, 5000, 1000), (C, 200, 200)):
        rule(suite, supplier, minimum, packing)
    lead_price(A, CHIP, 2400, 9)
    lead_price(HOUSE, HOUSING, 42000, 5)
    specs = [spec("A", A, (nowdate(), None)), spec("B", B, (nowdate(), None)), spec("C", C, (nowdate(), None))]

    def requirement():
        state["run"] = calculate_run(suite)["run"]
        shown = suite.call("planner", api.get_requirements, state["run"])
        chip = next(i for i in shown["items"] if i["item"] == CHIP)
        require(D(chip["required_qty"]) == sum(D(r["qty"]) for r in chip["rows"]), "Rows do not sum to the Item")
        return {"run": state["run"], "items": len(shown["items"]), "chip_qty": chip["required_qty"], "chip_rows": len(chip["rows"]),
                "excluded": len(chip["excluded"]), "first": chip["first_required_date"], "last": chip["last_required_date"]}
    suite.check("AC-01 consolidated requirement from a genuine run", requirement, required=True)
    baseline = counts()

    def hand_over():
        name = suite.call("planner", site_hand_over, state["run"], [CHIP], first, last)[0]
        again = suite.call("planner", site_hand_over, state["run"], [CHIP], first, last)[0]
        require(again == {**name, "existing": True} and not name["existing"], "Repeated hand-over created another draft")
        state["p1"] = name["name"]
        doc = frappe.get_doc(DOC, name["name"])
        return {"proposal": doc.name, "required": doc.required_qty, "window": [doc.first_required_date, doc.last_required_date]}
    suite.check("AC-02 AC-18 hand-over and safe retry", hand_over, required=True)
    suite.check("AC-34 officer cannot hand over or read the run", lambda: [
        suite.denied("officer", "", site_hand_over, state["run"], [CHIP]), suite.denied("officer", "", api.get_requirements, state["run"])])

    def compare():
        shown = suite.call("officer", api.preview_alternatives, state["p1"], specs, commit=False)
        rows = {a["key"]: a for a in shown["alternatives"]}
        price = shown["pricing"]
        need = D(frappe.db.get_value(DOC, state["p1"], "required_qty"))
        up = lambda minimum, step: max(D(minimum), ceiling(need, step))
        for key, minimum, step, rate in (("A", 500, 500, 2400), ("B", 5000, 1000, 2150), ("C", 200, 200, 2550)):
            require(D(rows[key]["ordered_qty"]) == up(minimum, D(step)), f"{key}: order quantity")
            require(D(price[key]["net_amount"]) == up(minimum, D(step)) * rate, f"{key}: goods cost")
            require(D(rows[key]["excess_qty"]) == up(minimum, D(step)) - need, f"{key}: excess")
        in_time = [k for k in rows if rows[k]["delivery_fit"] == "Feasible"]
        cheapest = min(in_time, key=lambda k: D(price[k]["net_amount"]))
        require("B" not in in_time and shown["ranking"]["recommended"] == cheapest, "Wrong recommendation")
        return {k: {"order": rows[k]["ordered_qty"], "excess": rows[k]["excess_qty"], "fit": rows[k]["delivery_fit"],
                    "release": rows[k]["release_fit"], "delay_days": rows[k]["delay_days"], "goods_cost": price[k]["net_amount"],
                    "reason": shown["ranking"]["reasons"][k], "lead": rows[k]["evidence"]["lead"]} for k in rows}
    suite.check("AC-03..AC-09 supplier comparison on real run quantities", compare)

    def split():
        need = D(frappe.db.get_value(DOC, state["p1"], "required_qty"))
        half = int(ceiling(need / 2, 500))
        shown = suite.call("officer", api.preview_alternatives, state["p1"],
            [spec("early", A, (nowdate(), half), (day(12), half)), spec("late", A, (nowdate(), 500), (day(20), 2 * half - 500))], commit=False)
        rows = {a["key"]: a for a in shown["alternatives"]}
        require(rows["early"]["delivery_fit"] == "Feasible" and rows["late"]["shortages"], "Split delivery result")
        return {k: [rows[k]["delivery_fit"], rows[k]["shortages"][:2]] for k in rows}
    suite.check("AC-10 split deliveries show shortage between receipts", split)

    def prices_hidden():
        suite.call("officer", api.save_alternatives, state["p1"], specs, modified(state["p1"]), "A", "Lowest cost in time",
                   {"percent": 30, "reason": "Supplier usually asks for a deposit"})
        planner = json.dumps(suite.call("planner", api.get_proposal, state["p1"]), default=str)
        officer = json.dumps(suite.call("officer", api.get_proposal, state["p1"]), default=str)
        listed = json.dumps(suite.call("planner", api.list_proposals, COMPANY), default=str)
        for word in ("unit_price", "net_amount", "gross_amount", "2400", "pricing", "planned_advance"):
            require(word not in planner and word not in listed, f"Planner received {word}")
        require("unit_price" in officer and "fingerprint" not in officer, "Officer view")
        with suite.actor("planner"):
            raw = frappe.get_list(DOC, filters={"name": state["p1"]}, fields=["*"])[0]
        require(not any(raw.get(f) for f in ("pricing_json", "decision_json", "net_amount", "gross_amount")), "Native list leaked prices")
        return "Prices absent in page, list and native list for the planner"
    suite.check("AC-45 planner never receives prices", prices_hidden)

    def native_writes():
        def edit():
            doc = frappe.get_doc(DOC, state["p1"])
            doc.order_qty = 1
            doc.save()
        def edit_forced():
            doc = frappe.get_doc(DOC, state["p1"])
            doc.order_qty = 1
            doc.save(ignore_permissions=True)
        def share():
            frappe.share.add(DOC, state["p1"], email("outsider"))
        return [suite.denied("officer", "", edit), suite.denied("officer", "only through", edit_forced), suite.denied("officer", "", share),
                suite.denied("officer", "", lambda: frappe.delete_doc(DOC, state["p1"])),
                suite.denied("officer", "", lambda: frappe.delete_doc(DOC, state["p1"], ignore_permissions=True))]
    suite.check("AC-35 direct edit, forced edit, share and delete refused", native_writes)

    def submit():
        stamp = modified(state["p1"])
        denied = suite.denied("planner", "", api.submit_proposal, state["p1"], stamp)
        stale = suite.denied("officer", "changed this proposal", api.submit_proposal, state["p1"], "2026-01-01 00:00:00")
        suite.call("officer", api.submit_proposal, state["p1"], stamp)
        return [denied, stale, frappe.db.get_value(DOC, state["p1"], "state")]
    suite.check("AC-14 AC-52 submission by role and revision", submit)

    def approve():
        stamp = modified(state["p1"])
        refused = [suite.denied(who, "", api.decide, state["p1"], "Approved", stamp) for who in ("planner", "officer", "auditor", "accounts")]
        suite.call("manager", api.decide, state["p1"], "Approved", stamp, "Agreed")
        again = suite.call("manager", api.decide, state["p1"], "Approved", stamp, "Agreed")
        require(again["existing"], "Retry was not idempotent")
        other = suite.denied("manager2", "while the proposal is Approved", api.decide, state["p1"], "Approved", stamp, "Agreed")
        return {"refused": refused, "retry": again, "second_manager": other, "state": frappe.db.get_value(DOC, state["p1"], "state")}
    suite.check("AC-15 AC-17 AC-18 approval, retry and second manager", approve)

    def duplicate():
        name = suite.call("planner", site_hand_over, state["run"], [CHIP], first, last)[0]
        require(not name["existing"], "An approved proposal must not be returned as a draft")
        p2 = name["name"]
        suite.call("officer", api.save_alternatives, p2, specs, modified(p2), "C", "Faster supplier")
        suite.call("officer", api.submit_proposal, p2, modified(p2))
        refused = suite.denied("manager", state["p1"], api.decide, p2, "Approved", modified(p2))
        result = suite.call("manager", api.decide, p2, "Approved", modified(p2), "Replace", [state["p1"]])
        require(frappe.db.get_value(DOC, state["p1"], "state") == "Superseded", "P1 was not superseded")
        state["p2"] = p2
        return {"refused": refused, "result": result}
    suite.check("S4 AC-19 AC-20 duplicate approval and replacement", duplicate)

    def self_approval():
        name = suite.call("combined", site_hand_over, state["run"], [HOUSING], first, last)[0]["name"]
        suite.call("combined", api.save_alternatives, name, [spec("A", HOUSE, (nowdate(), None))], modified(name), "A", "Only supplier")
        suite.call("combined", api.submit_proposal, name, modified(name))
        refused = suite.denied("combined", "Another manager must decide", api.decide, name, "Approved", modified(name))
        state["h1"] = name
        return refused
    suite.check("AC-16 AC-51 self-approval refused with combined roles", self_approval)

    def race():
        stamp = modified(state["h1"])
        both = suite.together([("manager", api.decide, (state["h1"], "Approved", stamp, "One")),
                               ("manager2", api.decide, (state["h1"], "Approved", stamp, "Two"))])
        require(sum(r["ok"] for r in both) == 1, f"Expected one decision: {both}")
        return both
    suite.check("AC-20 two managers decide at the same time", race)

    def competing():
        """Two different proposals with overlapping periods, approved together."""
        names = []
        for end, key, supplier in ((day(28), "A", A), (day(25), "C", C)):
            name = suite.call("planner", site_hand_over, state["run"], [CHIP], first, end)[0]["name"]
            suite.call("officer", api.save_alternatives, name, [spec(key, supplier, (nowdate(), None))], modified(name), key, "Competing choice")
            suite.call("officer", api.submit_proposal, name, modified(name))
            names.append(name)
        both = suite.together([(who, api.decide, (n, "Approved", modified(n), "Race", [state["p2"]]))
                               for who, n in zip(("manager", "manager2"), names)])
        require(sum(r["ok"] for r in both) == 1, f"Expected one approval: {both}")
        require(frappe.db.count(DOC, {"item_code": CHIP, "state": "Approved"}) == 1, "More than one approved proposal")
        return both
    suite.check("AC-20 AC-52 competing proposals approved together", competing)

    def restrictions():
        name = frappe.db.get_value(DOC, {"item_code": HOUSING, "state": "Approved"})
        result = {}
        for who in ("restricted", "warehouse_limited", "outsider", "accounts"):
            result[who] = suite.denied(who, "", api.get_proposal, name)
            require(name not in result[who], "The refusal names the proposal")
        missing = suite.denied("restricted", "", api.get_proposal, "LED-PP-99999")
        require(missing == result["restricted"], "Missing and forbidden records differ")
        with suite.actor("warehouse_limited"):
            require(not frappe.get_list(DOC), "Warehouse restriction ignored in list")
        listed = suite.denied("restricted", "", api.list_proposals, COMPANY)
        return {**result, "list": listed}
    suite.check("AC-35 AC-51 Company and warehouse restrictions, no name leaks", restrictions)

    def revoked():
        name = frappe.db.get_value(DOC, {"item_code": HOUSING, "state": "Approved"})
        user = frappe.get_doc("User", email("officer2"))
        suite.call("officer2", api.get_proposal, name)
        user.remove_roles(service.OFFICER)
        frappe.db.commit()
        try:
            return suite.denied("officer2", "", api.get_proposal, name)
        finally:
            user.reload()
            user.add_roles(service.OFFICER)
            frappe.db.commit()
    suite.check("AC-51 withdrawn role takes effect on the next request", revoked)

    def rules():
        overlap = lambda: frappe.get_doc({"doctype": "LED Supplier Order Rule", "company": COMPANY, "supplier": A, "item_code": CHIP,
            "uom": "Nos", "minimum_qty": 1, "evidence_type": "Supplier email", "evidence_reference": "x", "valid_from": nowdate()}).insert()
        refused = suite.denied("officer", "", overlap)
        other = frappe.db.get_value("LED Supplier Order Rule", {"supplier": A, "item_code": CHIP, "company": OTHER})
        if not other:
            other = frappe.get_doc({"doctype": "LED Supplier Order Rule", "company": OTHER, "supplier": A, "item_code": CHIP, "uom": "Nos",
                "minimum_qty": 9000, "evidence_type": "Contract", "evidence_reference": "Synthetic other Company", "valid_from": "2026-12-01"}).insert().name
            frappe.db.commit()
        with suite.actor("restricted"):
            visible = frappe.get_list("LED Supplier Order Rule", pluck="name")
        require(visible == [other], f"Rule scope: {visible}")
        hidden = frappe.db.get_value("LED Supplier Order Rule", {"supplier": A, "item_code": CHIP, "company": COMPANY})
        read = suite.denied("restricted", "", lambda: frappe.get_doc("LED Supplier Order Rule", hidden).check_permission("read"))
        from led_planning.adapters import procurement_sources as sources
        picked = suite.call("officer", sources.order_rule, COMPANY, A, CHIP, "Nos", getdate(nowdate()), getdate(nowdate()))
        require(picked.name == hidden, "Rule of another Company selected")
        return {"overlap": refused, "other_company_read": read, "selected_minimum": picked.minimum_qty}
    suite.check("AC-47 supplier order rule scope by Company", rules)

    def stale_source():
        run = state["run"]
        name = suite.call("planner", site_hand_over, run, [CARTON], first, last)[0]["name"]
        lead_price(HOUSE, CARTON, 6000, 3)
        suite.call("officer", api.save_alternatives, name, [spec("A", HOUSE, (nowdate(), None))], modified(name), "A", "Only supplier")
        suite.call("officer", api.submit_proposal, name, modified(name))
        lead_price(HOUSE, CARTON, 6600, 4)
        refused = suite.denied("manager", "A source is no longer valid", api.decide, name, "Approved", modified(name))
        require("6600" not in refused and "6000" not in refused, "The refusal shows a price")
        lead_price(HOUSE, CARTON, 6000, 3)
        suite.call("officer", api.withdraw, name, modified(name))
        suite.call("planner", api.cancel, name, modified(name), "End of check")
        return refused
    suite.check("AC-21 changed source stops approval without showing values", stale_source)

    def stale_requirement():
        """S5: a genuine stock receipt changes the requirement before approval."""
        name = suite.call("planner", site_hand_over, state["run"], [CARTON], first, last)[0]["name"]
        suite.call("officer", api.save_alternatives, name, [spec("A", HOUSE, (nowdate(), None))], modified(name), "A", "Only supplier")
        suite.call("officer", api.submit_proposal, name, modified(name))
        entry = frappe.get_doc({"doctype": "Stock Entry", "stock_entry_type": "Material Receipt", "company": COMPANY,
            "items": [{"item_code": CARTON, "qty": 300, "t_warehouse": STORES, "basic_rate": 6000}]})
        entry.insert()
        entry.submit()
        frappe.db.commit()
        refused = suite.denied("manager", "The requirement changed since submission", api.decide, name, "Approved", modified(name))
        checked = suite.call("planner", api.refresh_requirement, name, modified(name))
        require(checked["freshness"] == "Changed" and checked["changes"], "Refresh did not detect the change")
        entry.cancel()
        frappe.db.commit()
        back = suite.call("planner", api.refresh_requirement, name, modified(name))
        require(back["freshness"] == "Current", "Restored stock must restore the requirement")
        suite.call("officer", api.withdraw, name, modified(name))
        suite.call("planner", api.cancel, name, modified(name), "End of check")
        return {"refused": refused, "differences": len(checked["changes"])}
    suite.check("AC-36 no native record, Claim, release or ledger row changed", lambda: require(
        counts() == baseline, "A watched record changed") or baseline)
    suite.check("S5 AC-22 changed stock stops approval", stale_requirement)


# Native purchasing and payment documents ---------------------------------------

def native(doctype, **values):
    def create():
        doc = frappe.get_doc({"doctype": doctype, "company": COMPANY, **values})
        doc.insert()
        doc.submit()
        return doc.name
    return create


VAT = [{"charge_type": "On Net Total", "account_head": "VAT - LMD", "description": "VAT 10%", "rate": 10, "category": "Total", "add_deduct_tax": "Add"}]


def order(suite, supplier, item, qty, rate, due, **extra):
    return suite.call("officer", native("Purchase Order", supplier=supplier, transaction_date=nowdate(), schedule_date=due, taxes=VAT,
        items=[{"item_code": item, "qty": qty, "rate": rate, "warehouse": STORES, "schedule_date": due}], **extra))


def pay(suite, supplier, amount, references=(), deductions=(), **extra):
    values = {"payment_type": "Pay", "party_type": "Supplier", "party": supplier, "posting_date": nowdate(), "paid_from": "Cash - LMD",
        "paid_to": "Creditors - LMD", "paid_amount": amount, "received_amount": amount, "reference_no": "F005", "reference_date": nowdate(),
        "references": [{"reference_doctype": t, "reference_name": n, "allocated_amount": a} for t, n, a in references],
        "deductions": list(deductions), **extra}
    # The Accounts User cannot read orders, and the Accounts Manager cannot read Items: one person holds both roles.
    return suite.call("chief_accountant", native("Payment Entry", **values))


def bill(suite, source, rate=None, qty=None, advances=0, **extra):
    """A native invoice made from a Purchase Order by a user with both Accounts roles."""
    def create():
        from erpnext.buying.doctype.purchase_order.purchase_order import make_purchase_invoice
        doc = make_purchase_invoice(source)
        doc.update({"posting_date": nowdate(), "bill_no": f"F005-{frappe.generate_hash(length=8)}", "bill_date": nowdate(), **extra})
        if qty:
            doc.items[0].qty = qty
        if rate:
            doc.items[0].rate = doc.items[0].price_list_rate = rate
        doc.allocate_advances_automatically = 0
        doc.set_missing_values()
        doc.calculate_taxes_and_totals()
        if advances:
            doc.set_advances()
            for row in doc.advances:
                row.allocated_amount = min(advances, row.advance_amount)
        doc.insert()
        doc.submit()
        return doc.name
    return suite.call("chief_accountant", create)


def figures(shown):
    return {**{k: shown["lines"][k] for k in ("projected_verified", "projected_pending", "projected_advisory", "committed", "payable")}, "paid": shown["paid"]}


def phase_c(suite):
    cleanup_open(suite)
    close_orders(suite)
    suite.check("Setup: earlier received housings used by a native stock issue", lambda: use_stock(HOUSING), required=True)
    stamp = frappe.generate_hash(length=6)
    supplier = frappe.get_doc({"doctype": "Supplier", "supplier_name": f"F005 Payment {stamp}", "supplier_group": "LED Component Suppliers",
                               "country": "Vietnam", "payment_terms": "F005 Net 30"}).insert().name
    frappe.db.commit()
    state = {}

    def see(who="accounts_manager", **extra):
        return suite.call(who, api.get_payment_projection, COMPANY, supplier=supplier, commit=False, **extra)

    def expect(committed, payable, paid, unresolved=0):
        shown = see()
        got = [D(shown["lines"]["committed"]), D(shown["lines"]["payable"]), D(shown["paid"])]
        require(got == [D(committed), D(payable), D(paid)], f"Expected {committed}/{payable}/{paid}; received {got}")
        require(len(shown["unresolved"]) == unresolved, f"Unresolved: {shown['unresolved']}")
        return {**figures(shown), "weeks": [[w["bucket"], w["total"]] for w in shown["weeks"]], "everything": shown["totals"]["everything"],
                "advances": shown["advances"], "reconciliation": [[g["status"], g.get("price_variance"), g.get("tax_variance"), g.get("unresolved")]
                for g in shown["reconciliation"]], "unresolved": shown["unresolved"], "unallocated": shown["unallocated"]}

    def step_projected():
        """S14 with approved proposals and the native quotation tax."""
        run = calculate_run(suite)["run"]
        quote = suite.call("officer", native("Supplier Quotation", supplier=supplier, transaction_date=nowdate(), valid_till=day(60), taxes=VAT,
            items=[{"item_code": HOUSING, "qty": 500, "rate": 42000, "warehouse": STORES, "lead_time_days": 5},
                   {"item_code": CHIP, "qty": 2000, "rate": 2400, "warehouse": STORES, "lead_time_days": 9}]))
        house = approved(suite, run, HOUSING, supplier, day(16), day(32), advance={"percent": 30, "reason": "Deposit asked by the supplier"})
        need = int(D(frappe.db.get_value(DOC, house, "required_qty")))
        chip = suite.call("planner", site_hand_over, run, [CHIP], day(16), day(32))[0]["name"]
        chips = int(D(frappe.db.get_value(DOC, chip, "required_qty"))) + 70
        suite.call("officer", api.save_alternatives, chip, [spec("A", supplier, (nowdate(), chips))], modified(chip), "A", "Packing by hand")
        suite.call("officer", api.submit_proposal, chip, modified(chip))
        suite.call("manager", api.decide, chip, "Approved", modified(chip), "Agreed")
        runs = frappe.db.count("LED MRP Run")
        first = see()
        value, extra = D(need) * 46200, D(chips) * 2640
        require(D(first["lines"]["projected_verified"]) == value and D(first["lines"]["projected_advisory"]) == extra, f"Projected {figures(first)}")
        # The calendar cannot be moved on this site, so yesterday's check is written directly.
        frappe.db.set_value(DOC, house, "checked_at", day(-1) + " 10:00:00", update_modified=False)
        frappe.db.commit()
        second = see()
        require(D(second["lines"]["projected_pending"]) == value and D(second["lines"]["projected_verified"]) == 0, "Pending line")
        totals = {k: D(v) for k, v in second["totals"].items()}
        require(totals["everything"] == D(first["totals"]["everything"]) and totals["everything"] - totals["without_pending"] == value
                and totals["everything"] - totals["without_advisory"] == extra and totals["everything"] - totals["without_both"] == value + extra, f"Totals {totals}")
        require(frappe.db.count("LED MRP Run") == runs, "Opening the page created a run")
        parts = [[e["part"], e["date"], e["amount"]] for e in second["entries"] if e["category"] == "projected"]
        hidden = json.dumps(see("accounts"), default=str)
        require(house not in hidden and "Deposit asked" not in hidden and "42000" not in hidden, "Accounts User received proposal detail")
        refreshed = suite.call("planner", api.refresh_requirement, house, modified(house))
        require(refreshed["freshness"] == "Current" and D(see()["lines"]["projected_verified"]) == value, "Refresh")
        return {"quotation": quote, "housing": [need, str(value)], "chips": [chips, str(extra)], "lines": figures(second), "totals": second["totals"], "parts": parts}
    suite.check("S8 S14 AC-31 AC-50 verified, pending and advisory lines", step_projected)

    def step_order():
        state["po"] = order(suite, supplier, HOUSING, 300, 42000, day(16))
        return expect(13860000, 0, 0)
    suite.check("S7 order submitted: Committed 13,860,000", step_order, required=True)

    def step_advance():
        pay(suite, supplier, 4158000, [("Purchase Order", state["po"], 4158000)])
        return expect(9702000, 0, 4158000)
    suite.check("S7 advance paid: Committed 9,702,000, Paid 4,158,000", step_advance, required=True)

    def step_invoice():
        state["pi"] = bill(suite, state["po"], rate=43000, qty=200, advances=2772000)
        result = expect(3234000, 6688000, 4158000)
        require(D(result["reconciliation"][0][1]) == 200000 and D(result["reconciliation"][0][2]) == 20000, "Variance")
        row = result["advances"][0]
        require([D(row[k]) for k in ("cash_paid", "on_order", "on_invoices")] == [4158000, 1386000, 2772000], f"Advance position {row}")
        return result
    suite.check("S7 S13 AC-27 partial invoice at 43,000 with allocated advance", step_invoice)

    def step_payment():
        pay(suite, supplier, 3000000, [("Purchase Invoice", state["pi"], 3000000)])
        return expect(3234000, 3688000, 7158000)
    suite.check("S7 partial payment: Payable 3,688,000, Paid 7,158,000", step_payment)

    def step_cancel():
        """S13 and AC-29 on a second order."""
        before = see()
        po = order(suite, supplier, HOUSING, 300, 42000, day(16))
        pay(suite, supplier, 4158000, [("Purchase Order", po, 4158000)])
        pi = bill(suite, po, qty=200, advances=2772000)
        doc = frappe.get_doc("Purchase Invoice", pi)
        suite.call("chief_accountant", lambda: frappe.get_doc("Purchase Invoice", doc.name).cancel())
        after = see()
        delta = {k: str(D(after["lines"][k]) - D(before["lines"][k])) for k in ("committed", "payable")}
        row = next(a for a in after["advances"] if a["order"] == po)
        loose = sum(D(x["amount"]) for x in after["unallocated"]) - sum(D(x["amount"]) for x in before["unallocated"])
        require(D(row["cash_paid"]) + loose == 4158000, f"Cash disappeared: {row}, loose {loose}")
        require(D(delta["payable"]) == 0 and D(delta["committed"]) == D(13860000) - D(row["on_order"]), f"Commitment: {delta} {row}")
        require(D(row["expected"]) == 0, "A second planned advance appeared")
        return {"delta": delta, "advance": row, "unallocated": str(loose), "unresolved": after["unresolved"]}
    suite.check("S13 AC-29 invoice cancelled after an advance allocation", step_cancel)

    def step_lines():
        """AC-30: each special case on its own line."""
        before = see()
        pay(suite, supplier, 1000000)
        plain_invoice = suite.call("accounts", native("Purchase Invoice", supplier=supplier, posting_date=nowdate(), bill_no=f"X-{stamp}",
            items=[{"item_code": CARTON, "qty": 455, "rate": 6000, "warehouse": STORES}], taxes=VAT))
        deducted = suite.call("accounts", native("Purchase Invoice", supplier=supplier, posting_date=nowdate(), bill_no=f"Y-{stamp}",
            items=[{"item_code": CARTON, "qty": 100, "rate": 6000, "warehouse": STORES}]))
        write_off = frappe.db.get_value("Company", COMPANY, "write_off_account") or "Write Off - LMD"
        pay(suite, supplier, 590000, [("Purchase Invoice", deducted, 600000)], [{"account": write_off,
            "cost_center": frappe.db.get_value("Company", COMPANY, "cost_center"), "amount": -10000}])
        after = see()
        loose = [x for x in after["unallocated"] if x not in before["unallocated"]]
        require(sum(D(x["amount"]) for x in loose) == 1000000, f"Unallocated {loose}")
        require(D(after["lines"]["payable"]) - D(before["lines"]["payable"]) == 3003000, "Invoice without order")
        require(D(after["paid"]) - D(before["paid"]) == 590000, "Deduction counted as cash")
        require(any(D(x["amount"]) == 10000 for x in after["other_settlements"]), f"Settlements {after['other_settlements']}")
        require(len(after["unresolved"]) == len(before["unresolved"]), f"Unresolved {after['unresolved']}")
        state["plain"] = plain_invoice
        return {"unallocated": loose, "other": after["other_settlements"], "note": [e["note"] for e in after["entries"] if e["document"] == plain_invoice]}
    suite.check("AC-30 unallocated payment, invoice without order, deduction", step_lines)

    def step_debit():
        before = see()
        def create():
            from erpnext.accounts.doctype.purchase_invoice.purchase_invoice import make_debit_note
            doc = make_debit_note(state["plain"])
            doc.items[0].qty = -55
            doc.bill_no = f"DN-{stamp}"
            doc.update_outstanding_for_self = 0
            doc.insert()
            doc.submit()
            return doc.name
        name = suite.call("accounts", create)
        after = see()
        change = D(after["lines"]["payable"]) - D(before["lines"]["payable"])
        require(change == -363000, f"Payable change {change}")
        require([x for x in after["other_settlements"] if x["voucher"] == name], "Debit note is not listed as a settlement")
        require(D(after["paid"]) == D(before["paid"]), "Debit note counted as cash")
        return {"change": str(change), "unresolved": len(after["unresolved"]) - len(before["unresolved"])}
    suite.check("AC-30 debit note reduces the balance without being a payment", step_debit)

    def step_schedule():
        """S9 case b: a payment that names no term."""
        terms = [{"due_date": day(48), "invoice_portion": 50, "payment_amount": 5000000}, {"due_date": day(78), "invoice_portion": 50, "payment_amount": 5000000}]
        before = see()
        name = suite.call("accounts", native("Purchase Invoice", supplier=supplier, posting_date=nowdate(), bill_no=f"S-{stamp}",
            items=[{"item_code": CARTON, "qty": 1000, "rate": 10000, "warehouse": STORES}], payment_schedule=terms, ignore_default_payment_terms_template=1))
        full = [e for e in see()["entries"] if e["document"] == name]
        pay(suite, supplier, 2000000, [("Purchase Invoice", name, 2000000)])
        after = [e for e in see()["entries"] if e["document"] == name]
        require([e["date"] for e in full] == [day(48), day(78)], f"Schedule before payment {full}")
        require(sum(D(e["amount"]) for e in after) == 8000000, f"Balance {after}")
        rows = frappe.get_all("Payment Schedule", filters={"parent": name}, fields=["due_date", "outstanding", "paid_amount"], order_by="idx")
        return {"native_rows": rows, "before": [[e["date"], e["amount"]] for e in full], "after": [[e["date"], e["amount"], e["basis"]] for e in after],
                "undetermined_change": str(D(see()["undetermined"]) - D(before["undetermined"]))}
    suite.check("S9 AC-32 schedule with an unattributed payment", step_schedule)

    def step_closed():
        before = see()
        po = order(suite, supplier, CARTON, 100, 6000, day(16))
        middle = D(see()["lines"]["committed"]) - D(before["lines"]["committed"])
        def close():
            from erpnext.buying.doctype.purchase_order.purchase_order import update_status
            update_status("Closed", po)
        suite.call("officer", close)
        after = D(see()["lines"]["committed"]) - D(before["lines"]["committed"])
        require((middle, after) == (660000, 0), f"Closed order {middle} {after}")
        return [str(middle), str(after)]
    suite.check("Closed order leaves Committed", step_closed)

    def step_charges():
        before = see()
        fixed = [{"charge_type": "Actual", "account_head": "VAT - LMD", "description": "Freight", "tax_amount": 50000, "category": "Total", "add_deduct_tax": "Add"}]
        suite.call("officer", native("Purchase Order", supplier=supplier, transaction_date=nowdate(), schedule_date=day(16), taxes=fixed,
            items=[{"item_code": CARTON, "qty": 10, "rate": 6000, "warehouse": STORES, "schedule_date": day(16)}]))
        after = see()
        require(D(after["before_tax"]["committed"]) == 60000 and not after["complete"], "Fixed charge treated as determined tax")
        require(after["lines"]["committed"] == before["lines"]["committed"], "Undetermined tax entered the total")
        return after["before_tax"]
    suite.check("Tax not determined is kept out of the totals", step_charges)

    def step_rights():
        result = {}
        expected = {"accounts_manager": (True, True, True, True), "accounts": (True, False, True, True), "officer": (True, True, False, False),
                    "manager": (True, True, False, False), "planner": (False, True, False, False), "auditor": (True, True, False, False),
                    "officer_accounts": (True, True, True, True), "chief_accountant": (True, True, True, True)}
        for who, rights in expected.items():
            shown = see(who)
            require(tuple(shown["rights"].values()) == rights, f"{who}: {shown['rights']}")
            whole = all(rights[:3]) and shown["complete"]
            require(all((v is not None) == whole for v in shown["totals"].values()), f"{who}: total disclosed or withheld wrongly")
            if not rights[3]:
                require(shown["paid"] is None and not shown["payments"] and shown["unallocated"] is None, f"{who}: payments disclosed")
            if not rights[2]:
                require(shown["lines"]["payable"] is None and state["pi"] not in json.dumps(shown), f"{who}: invoice disclosed")
            result[who] = shown["rights"]
            if rights[1] and not rights[3]:
                affected = [row for row in shown["unresolved"] if row.get("excluded_from") == "committed"]
                require(shown["incomplete_committed"] and any(row["document"] == state["po"] for row in affected),
                        f"{who}: omitted commitment needs an explanation")
                require(not shown["complete"], f"{who}: incomplete commitment presented as complete")
        for who in ("restricted", "warehouse_limited", "outsider"):
            result[who] = suite.denied(who, "", api.get_payment_projection, COMPANY, supplier=supplier)
        return result
    suite.check("AC-35 AC-45 AC-51 rights by category", step_rights)

    def step_direct():
        """T3: Accounts Manager may read Purchase Orders natively, and nothing else of purchasing."""
        with suite.actor("accounts_manager"):
            able = {right: bool(frappe.has_permission("Purchase Order", right)) for right in ("read", "create", "write", "submit", "cancel", "delete", "export")}
            listed = frappe.get_list("Purchase Order", filters={"supplier": supplier}, pluck="name")
            others = {d: bool(frappe.has_permission(d, "read")) for d in ("Supplier Quotation", "Material Request", service.DOCTYPE, "LED Supplier Order Rule")}
        require(able == {k: k == "read" for k in able} and state["po"] in listed and not any(others.values()), f"{able} {others}")
        refused = suite.denied("accounts_manager", "", lambda: frappe.get_doc("Purchase Order", state["po"]).cancel())
        return {"purchase_order": able, "other": others, "cancel": refused}
    suite.check("T3 Accounts Manager holds Purchase Order Read only", step_direct)

    def step_ledger():
        """The projection itself writes nothing."""
        before = counts()
        for who in ("accounts_manager", "officer", "planner"):
            see(who)
        require(counts() == before, "Reading the projection changed a record")
        return before
    suite.check("AC-36 projection is read-only", step_ledger)


# Release qualification and native lineage ---------------------------------------

def configure(**changes):
    """Change only the isolated site's own private configuration, then reconnect."""
    path = SITES / SITE / "site_config.json"
    config = json.loads(path.read_text())
    for key, value in changes.items():
        config.pop(key, None) if value is None else config.update({key: value})
    path.write_text(json.dumps(config, indent=2) + "\n")
    path.chmod(0o600)
    frappe.destroy()
    connect()


def fresh(key, fn, *args):
    """One request in its own connection, as the release boundary requires."""
    frappe.destroy()
    connect(email(key))
    try:
        value = fn(*args)
        frappe.db.commit()
        return value
    except BaseException:
        frappe.db.rollback()
        raise
    finally:
        frappe.destroy()
        connect()


def refused(key, text, fn, *args):
    try:
        fresh(key, fn, *args)
    except Exception as error:
        require(text in str(error), f"Expected {text!r}; received {type(error).__name__}: {error}")
        return str(error) or type(error).__name__
    raise AssertionError("Unexpected success")


def indexes(run, item, first=None, last=None):
    """Actionable purchase rows of one Item, as MM Planning shows them."""
    from led_planning.engine.material_planning import purchase_rows
    doc = frappe.get_doc("LED MRP Run", run)
    rows = purchase_rows(json.loads(doc.snapshot_json), json.loads(doc.result_json))
    return [r["index"] for r in rows if r["item"] == item and r["actionable"] and (not first or first <= r["required_date"] <= last)]


def review_rows(run, rows, revision):
    return frappe.get_doc("LED MRP Run", run).review_material_purchases(rows, "Approved", revision)


def issue_rows(run, rows, revision):
    return [r["name"] for r in frappe.get_doc("LED MRP Run", run).create_material_purchase_requests(rows, revision)]


def buy(requests, supplier, rate=42000, taxes=VAT):
    """One native Purchase Order from several Material Requests."""
    from erpnext.stock.doctype.material_request.material_request import make_purchase_order
    doc = None
    for name in requests:
        doc = make_purchase_order(name, target_doc=doc)
    doc.update({"supplier": supplier, "transaction_date": nowdate()})
    for row in doc.items:
        row.rate = row.price_list_rate = rate
    doc.taxes = []
    for row in taxes:
        doc.append("taxes", row)
    doc.set_missing_values()
    doc.calculate_taxes_and_totals()
    doc.insert()
    doc.submit()
    return doc.name


def receive(order_name, lines):
    from erpnext.buying.doctype.purchase_order.purchase_order import make_purchase_receipt
    doc = make_purchase_receipt(order_name)
    doc.items = doc.items[:lines]
    doc.insert()
    doc.submit()
    return doc.name


def submit_request(name):
    doc = frappe.get_doc("Material Request", name)
    doc.submit()



def _housing_supplier(requests):
    """The supplier already used for these requests, so that a settled order matches its approved proposal."""
    order = frappe.db.get_value("Purchase Order Item", {"material_request": ["in", requests or [""]], "item_code": HOUSING, "docstatus": 1}, "parent")
    return frappe.db.get_value("Purchase Order", order, "supplier") if order else HOUSE


def settle_release_fixtures(suite, *, items=(CARTON,)):
    """Finish the outstanding obligations of the named Items with native orders and receipts.

    Every request must have been issued by Feature 003. Nothing is forced, deleted or written directly.
    """
    from led_planning.services.release_control import _all_issued

    if not frappe.db.exists("LED Operational Release", COMPANY):
        return {"requests": [], "orders": [], "receipts": []}
    domain = frappe.get_doc("LED Operational Release", COMPANY)
    requests, orders, receipts, item_of = [], set(), [], {}
    for entry in _all_issued(domain):
        request = frappe.get_doc("Material Request", entry["material_request"])
        require(request.company == COMPANY and len(request.items) == 1, "Unexpected release fixture")
        line = request.items[0]
        if D(line.received_qty) == D(line.stock_qty):
            continue
        require(line.item_code in items and request.docstatus in (0, 1), "An unrelated obligation needs completion")
        requests.append(request.name)
        item_of[request.name] = line.item_code
        require(not frappe.db.exists("Purchase Order Item", {"material_request_item": line.name, "docstatus": 0}),
                "A draft PO already exists for the qualification fixture")
        if request.docstatus == 0:
            suite.call("planner", submit_request, request.name)
        orders.update(frappe.get_all("Purchase Order Item", filters={"material_request_item": line.name, "docstatus": 1}, pluck="parent"))
    unordered = [name for name in requests if frappe.db.get_value("Material Request", name, "per_ordered") < 100]
    for item, supplier, rate, taxes in ((CARTON, HOUSE, 6000, []), (HOUSING, _housing_supplier(requests), 42000, VAT)):
        names = [name for name in unordered if item_of[name] == item]
        if names:
            orders.add(suite.call("officer", buy, names, supplier, rate=rate, taxes=taxes))
    for name in sorted(orders):
        doc = frappe.get_doc("Purchase Order", name)
        owned = {entry["material_request"] for entry in _all_issued(domain)}
        require(doc.company == COMPANY and all(row.item_code in items and row.material_request in owned for row in doc.items),
                "An order contains an unrelated obligation")
        if any(D(row.received_qty) < D(row.qty) for row in doc.items):
            receipts.append(suite.call("warehouse", receive, name, len(doc.items)))
    for name in requests:
        line = frappe.get_doc("Material Request", name).items[0]
        require(D(line.received_qty) == D(line.stock_qty), "An earlier qualification fixture is still open")
    return {"requests": requests, "orders": sorted(orders), "receipts": receipts}


def use_stock(item):
    """Receipts of earlier runs cover the demand of this one. Use them up as production would, with a native Stock Entry."""
    qty = frappe.db.get_value("Bin", {"item_code": item, "warehouse": STORES}, "actual_qty") or 0
    if not qty:
        return {"issued": 0}
    entry = frappe.get_doc({"doctype": "Stock Entry", "stock_entry_type": "Material Issue", "company": COMPANY,
                            "items": [{"item_code": item, "qty": qty, "s_warehouse": STORES}]}).insert()
    entry.submit()
    frappe.db.commit()
    require(not frappe.db.get_value("Bin", {"item_code": item, "warehouse": STORES}, "actual_qty"), "Stock is left")
    return {"issued": qty, "document": entry.name}


def phase_b(suite):
    """B1 qualifies the accepted release profile here; B2 uses it for genuine purchasing."""
    from contextlib import contextmanager
    from unittest.mock import patch

    from led_planning import api as release_api
    from led_planning.services import release_sources
    from led_planning.tests import feature003_isolation as guard

    cleanup_open(suite)
    close_orders(suite)
    suite.check("B0 recover earlier issued carton fixtures", lambda: settle_release_fixtures(suite, items=(CARTON, HOUSING)), required=True)
    suite.check("B0 earlier received housings used by a native stock issue", lambda: use_stock(HOUSING), required=True)
    state, stamp = {}, frappe.generate_hash(length=6)
    supplier = frappe.get_doc({"doctype": "Supplier", "supplier_name": f"F005 Payment {stamp}", "supplier_group": "LED Component Suppliers",
                               "country": "Vietnam", "payment_terms": "F005 Net 30"}).insert().name
    frappe.db.commit()
    first, last = day(16), day(32)

    def version():
        """A new approved forecast gives obligation identities that no earlier Claim holds."""
        return {"forecast": new_forecast(), "retained_claims": frappe.db.count("LED Replenishment Claim")}
    suite.check("B0 new approved forecast version", version, required=True)

    def prepare():
        """Approve the proposals before anything is released."""
        state["run"] = calculate_run(suite)["run"]
        suite.call("officer", native("Supplier Quotation", supplier=supplier, transaction_date=nowdate(), valid_till=day(60), taxes=VAT,
            items=[{"item_code": HOUSING, "qty": 500, "rate": 42000, "warehouse": STORES, "lead_time_days": 5}]))
        state["p1"] = approved(suite, state["run"], HOUSING, supplier, first, last, advance={"percent": 30, "reason": "Deposit asked by the supplier"})
        doc = frappe.get_doc(DOC, state["p1"])
        require(doc.release_fit == "Releasable" and D(doc.excess_qty) == 0, "The exact quantity must fit the release rules")
        state["need"] = D(doc.required_qty)
        rows = len(indexes(state["run"], HOUSING, first, last))
        require(rows >= 8, f"Only {rows} rows to buy; the purchasing cases need at least eight")
        return {"run": state["run"], "proposal": doc.name, "required": doc.required_qty, "rows": rows}
    suite.check("B0 approved releasable proposal before release", prepare, required=True)

    # The accepted Feature 003 harness admits a site through a private case file.
    owner = "Feature 005 technical design approval, 2026-12-19"
    config = json.loads((SITES / SITE / "site_config.json").read_text())
    (SITES / SITE / "private/feature003-authorization.json").write_text(json.dumps({"site": SITE, "owner_reference": owner, "database": config["db_name"],
        "db_host": config["db_host"], "database_absent_before": True, "site_absent_before": True, "application_source": str(APP),
        **{k: config[k] for k in ("redis_cache", "redis_queue", "redis_socketio")}}))
    configure(led_release_enabled=False, led_release_profile=None, feature003_owner_authorization=owner, feature003_isolated_test=True)
    guard.REPLAYS[SITE], guard.REPLAY_OWNER = config["db_name"], owner
    proofs = []
    original = release_sources.boundary

    @contextmanager
    def observed(*args, **kwargs):
        with original(*args, **kwargs) as proof:
            proofs.append(proof)
            yield proof

    def candidate(fn):
        def call(*args):
            with release_sources.candidate_profile(), patch.object(release_sources, "boundary", observed):
                return fn(*args)
        return call

    def closed():
        proof = proofs[-1]
        require(proof.cleanups_done and not proof.held and proof.reader_used, "The release boundary kept a lock or skipped its reader")
        return {k: proof.metrics.get(k) for k in ("rows_scanned", "fence_acquisition_seconds", "lock_hold_seconds")}

    suite.check("B1 disabled release refuses activation", lambda: refused("manager", "Operational release is unavailable",
        release_api.activate_operational_release, state["run"], 0))

    def available_carton_rows():
        from led_planning.services.replenishment import base_identity

        run = frappe.get_doc("LED MRP Run", state["run"])
        recommendations = json.loads(run.result_json)["recommendations"]
        candidates = indexes(run.name, CARTON, first, last)
        identities = {i: base_identity(COMPANY, recommendations[i], STORES) for i in candidates}
        issued = set(frappe.get_all("LED Replenishment Claim", filters={"base_key": ["in", list(identities.values())]}, pluck="base_key"))
        unused = [i for i in candidates if identities[i] not in issued]
        require(len(unused) >= 5, "Five unclaimed carton obligations are needed for qualification")
        state["qualification_rows"] = unused[:5]
        return {"selected": state["qualification_rows"], "already_claimed": len(candidates) - len(unused)}
    suite.check("B1 select requests with new obligation identities", available_carton_rows, required=True)

    def qualify_activation():
        planner = refused("planner", "", candidate(release_api.activate_operational_release), state["run"], 0)
        status = frappe.db.get_value("LED Operational Release", COMPANY, ["active_run", "revision"], as_dict=True) if frappe.db.exists("LED Operational Release", COMPANY) else None
        result = fresh("manager", candidate(release_api.activate_operational_release), state["run"], int(status.revision) if status else 0)
        state["revision"] = result["revision"]
        return {"planner": planner, "result": result, **closed()}
    suite.check("B1 candidate activation under the complete source fence", qualify_activation, required=True)

    def qualify_issue():
        rows = state["qualification_rows"][:3]
        state["cartons"] = rows
        unreviewed = refused("planner", "Renew manager review", candidate(issue_rows), state["run"], rows, state["revision"])
        fresh("manager", candidate(review_rows), state["run"], rows, state["revision"])
        reviewed = closed()
        made = fresh("planner", candidate(issue_rows), state["run"], rows, state["revision"])
        issued = closed()
        again = fresh("planner", issue_rows, state["run"], rows, state["revision"])
        require(made == again and len(set(made)) == len(rows), "A retry created another request")
        require(frappe.db.count("LED Replenishment Claim", {"source_run": state["run"], "state": "Active"}) == len(rows), "Claim count")
        return {"unreviewed": unreviewed, "requests": made, "review": reviewed, "issue": issued}
    suite.check("B1 candidate review, issue and exact retry", qualify_issue, required=True)

    def qualify_stale():
        rows = state["qualification_rows"][3:4]
        fresh("manager", candidate(review_rows), state["run"], rows, state["revision"])
        entry = frappe.get_doc({"doctype": "Stock Entry", "stock_entry_type": "Material Receipt", "company": COMPANY,
            "items": [{"item_code": CARTON, "qty": 300, "t_warehouse": STORES, "basic_rate": 6000}]}).insert()
        entry.submit()
        frappe.db.commit()
        name = entry.name
        try:
            message = refused("planner", "changed", candidate(issue_rows), state["run"], rows, state["revision"])
        finally:
            frappe.get_doc("Stock Entry", name).cancel()
            frappe.db.commit()
        made = fresh("planner", candidate(issue_rows), state["run"], rows, state["revision"])
        return {"refused": message, "after_restore": made}
    suite.check("B1 candidate refuses a changed source and recovers", qualify_stale)

    def qualify_contention():
        """A native stock posting started inside the fence waits until it is released."""
        import time
        from concurrent.futures import ThreadPoolExecutor
        from threading import Event
        inside, posted, order_of = Event(), [], []
        rows = state["qualification_rows"][4:5]
        fresh("manager", candidate(review_rows), state["run"], rows, state["revision"])

        @contextmanager
        def slow(*args, **kwargs):
            with original(*args, **kwargs) as proof:
                inside.set()
                time.sleep(3)
                yield proof
            order_of.append("fence")

        def writer():
            connect()
            try:
                inside.wait(30)
                start = time.monotonic()
                entry = frappe.get_doc({"doctype": "Stock Entry", "stock_entry_type": "Material Receipt", "company": COMPANY,
                    "items": [{"item_code": "RM-THERMAL-PASTE", "qty": 1, "t_warehouse": STORES, "basic_rate": 3000}]}).insert()
                entry.submit()
                frappe.db.commit()
                order_of.append("writer")
                posted.append((entry.name, time.monotonic() - start))
            finally:
                frappe.destroy()

        frappe.destroy()
        with ThreadPoolExecutor(1) as pool:
            job = pool.submit(writer)
            connect(email("planner"))
            with release_sources.candidate_profile(), patch.object(release_sources, "boundary", slow):
                made = issue_rows(state["run"], rows, state["revision"])
            frappe.db.commit()
            frappe.destroy()
            job.result(60)
        connect()
        frappe.get_doc("Stock Entry", posted[0][0]).cancel()
        frappe.db.commit()
        require(order_of[0] == "fence" and posted[0][1] > 1, f"The writer did not wait: {order_of} {posted}")
        return {"order": order_of, "writer_seconds": round(posted[0][1], 2), "requests": made}
    suite.check("B1 native posting waits for the fence", qualify_contention)

    proven = all(v["status"] == "passed" for k, v in suite.results["checks"].items() if k.startswith("B1"))
    if not proven:
        for name in ("AC-24", "AC-26", "AC-42", "AC-44", "AC-48"):
            suite.not_run(name, "The release profile did not qualify; it was not enabled and no safeguard was weakened")
        return

    def enable():
        profile = {"site": SITE, "profile": release_sources.PROFILE, "manifest_digest": release_sources.manifest_digest(),
            "source_digest": release_sources.source_digest(), "runtime_digest": release_sources.runtime_digest(),
            "schema_digest": release_sources.schema_digest(frappe.db), "proof_reference": suite.report.name}
        frappe.db.rollback()
        wrong = {**profile, "source_digest": "0" * 64}
        configure(led_release_enabled=True, led_release_profile=wrong)
        before = service.release_available()
        configure(led_release_enabled=True, led_release_profile=profile)
        require(not before and service.release_available(), "The genuine profile check does not discriminate")
        return {"profile": profile, "wrong_source_refused": not before}
    def replan():
        # The qualification fixtures changed committed sources. Activate a plan calculated
        # after them and make its own proposal before issuing any B2 purchase requests.
        suite.call("manager", api.cancel, state["p1"], modified(state["p1"]), "Release qualification finished")
        settled = settle_release_fixtures(suite)
        state["run"] = calculate_run(suite)["run"]
        state["p1"] = approved(suite, state["run"], HOUSING, supplier, first, last,
                               advance={"percent": 30, "reason": "Deposit asked by the supplier"})
        state["need"] = D(frappe.db.get_value(DOC, state["p1"], "required_qty"))
        status = fresh("manager", release_api.activate_operational_release, state["run"], state["revision"])
        state["revision"] = status["revision"]
        return {"run": state["run"], "proposal": state["p1"], "required": str(state["need"]), "revision": state["revision"], "settled": settled}

    def see():
        return suite.call("chief_accountant", api.get_payment_projection, COMPANY, supplier=supplier, commit=False)

    def linked(name=None):
        frappe.db.rollback()
        return service.linkage(frappe.get_doc(DOC, name or state["p1"]))

    def current(name=None):
        name = name or state["p1"]
        result = suite.call("planner", api.refresh_requirement, name, modified(name))
        require(result["freshness"] == "Current", f"Own documents were not recognized: {result['changes'][:4]}")
        return result["freshness"]

    def stages(name=None):
        found = linked(name)
        return quantity_stage_summary(found)

    try:
        suite.check("B1 genuine profile accepted, wrong digest refused", enable, required=True)
        suite.check("B2 replan and activate after qualification fixtures", replan, required=True)
        _lineage(suite, state, supplier, first, last, see, linked, current, stages)
    finally:
        configure(led_release_enabled=False)


def quantity_stage_summary(linkage):
    keys = ("not_requested", "requested", "on_order", "received")
    return {key: service.engine.text(sum((row[key] for row in linkage["rows"].values()), D(0))) for key in keys} | {
        "status": linkage["status"]}


def resume_lineage(suite, previous_report):
    """Resume native purchasing from requests committed by a genuine release."""
    from led_planning.services import release_sources

    require(not frappe.conf.led_release_enabled, "Outstanding requests can be purchased with release disabled")
    evidence = json.loads(previous_report.read_text())
    require(evidence["site"] == SITE and evidence["database"] == frappe.conf.db_name and evidence["phase"] == "b",
            "The previous report is for a different case")
    proof = evidence["checks"]["B1 genuine profile accepted, wrong digest refused"]
    activation = evidence["checks"]["B2 replan and activate after qualification fixtures"]
    stage = evidence["checks"]["AC-48 released with the genuine profile: stages stay exclusive"]
    require(proof["status"] == activation["status"] == "passed" and proof["evidence"]["wrong_source_refused"],
            "Genuine qualification and activation are required")
    require(stage["status"] == "failed" and stage["evidence"]["error"] == "AssertionError"
            and stage["evidence"]["reason"].startswith("Stages "), "The interruption was outside the request stage")
    profile = proof["evidence"]["profile"]
    require(profile == frappe.conf.led_release_profile and profile["source_digest"] == release_sources.source_digest()
            and profile["manifest_digest"] == release_sources.manifest_digest()
            and profile["runtime_digest"] == release_sources.runtime_digest()
            and profile["schema_digest"] == release_sources.schema_digest(frappe.db), "The previous profile cannot prove this source")
    state = {"run": activation["evidence"]["run"], "p1": activation["evidence"]["proposal"]}
    proposal = frappe.get_doc(DOC, state["p1"])
    supplier = proposal.supplier
    state["need"] = D(proposal.required_qty)
    first, last = proposal.first_required_date.isoformat(), proposal.last_required_date.isoformat()

    def linked(name=None):
        frappe.db.rollback()
        return service.linkage(frappe.get_doc(DOC, name or state["p1"]))

    def verify_requests():
        found = linked()
        require(proposal.state == "Approved" and proposal.item_code == HOUSING and proposal.source_run == state["run"]
                and found["status"] == "Partial" and not found["orders"], "The committed state is no longer at submitted requests")
        claims = frappe.get_all("LED Replenishment Claim", filters={"source_run": state["run"], "state": "Active",
                               "item_code": HOUSING, "native_name": ["in", found["requests"]]}, fields=["name", "native_name"],
                               order_by="recommendation_index")
        state["requests"] = [claim.native_name for claim in claims]
        require(len(state["requests"]) > 4 and set(state["requests"]) == set(found["requests"])
                and all(frappe.db.get_value("Material Request", name, "docstatus") == 1 for name in state["requests"]),
                "Expected exactly the submitted release requests")
        require(not frappe.db.exists("Purchase Order Item", {"material_request": ["in", state["requests"]], "docstatus": ["<", 2]}),
                "Purchase order rows already exist. Inspect them before resuming.")
        stage = quantity_stage_summary(found)
        require(sum(D(stage[key]) for key in ("not_requested", "requested", "on_order", "received")) == state["need"],
                "The committed quantities do not sum to the requirement")
        return {"requests": state["requests"], "claims": [claim.name for claim in claims], "stages": stage}

    def see():
        return suite.call("chief_accountant", api.get_payment_projection, COMPANY, supplier=supplier, commit=False)

    def current(name=None):
        name = name or state["p1"]
        result = suite.call("planner", api.refresh_requirement, name, modified(name))
        require(result["freshness"] == "Current", f"Own documents were not recognized: {result['changes'][:4]}")
        return result["freshness"]

    suite.check("AC-48 recover exact committed native requests", verify_requests, required=True)
    _lineage(suite, state, supplier, first, last, see, linked, current, lambda name=None: quantity_stage_summary(linked(name)), resume=True)


def _replacement(state, see, linked):
    """The new proposal holds only what no request or open order covers.

    The accepted plan gives a receipt to the earliest demand first. A received row can therefore need its quantity again when
    its units served demand before the proposal window. Requested and ordered rows may never return.
    """
    unit = D(46200)
    doc, old, found = frappe.get_doc(DOC, state["p2"]), frappe.get_doc(DOC, state["p1"]), linked(state["p1"])
    new = {r["base_key"]: D(r["qty"]) for r in json.loads(doc.requirement_json)["rows"]}
    require((old.state, doc.state) == ("Superseded", "Approved") and set(new) <= set(found["rows"]), "Replacement states or rows")
    moved = D(0)
    for key, stage in found["rows"].items():
        never, received = D(stage["not_requested"]), D(stage["received"])
        require(never <= new.get(key, D(0)) <= never + received, f"Row {key}: {stage} asks for {new.get(key)} again")
        moved += new.get(key, D(0)) - never
    require(sum(new.values()) == D(doc.required_qty), "Rows do not add up")
    waiting = found["requested"] - found["ordered"]
    shown = see()
    released = sum(D(e["amount"]) for e in shown["entries"] if e["note"] == "Released, not ordered")
    require(released == waiting * unit, f"Released part {released}")
    require(D(shown["lines"]["projected_verified"]) == (waiting + D(doc.required_qty)) * unit, f"Quantity lost or doubled: {shown['lines']}")
    return {"old": old.name, "new": doc.name, "required": doc.required_qty, "never_requested": str(sum(D(x["not_requested"]) for x in found["rows"].values())),
            "received_units_used_by_earlier_demand": str(moved), "released_not_ordered": str(waiting), "projection": figures(shown)}


def _after_replacement(suite, state, supplier, see, stages):
    unit = D(46200)

    def cancellation():
        """A cancelled order returns to requested; a cancelled request leaves.

        No LED purchasing role holds native Cancel, so the isolated Administrator cancels these fixtures.
        """
        def cancel(name):
            frappe.get_doc("Purchase Order", name).cancel()
            frappe.db.commit()
        extra = state.get("extra") or suite.call("officer", buy, state["requests"][-2:-1], supplier)
        ordered = stages(state["p1"])
        refused_to_officer = suite.denied("officer", "", lambda: frappe.get_doc("Purchase Order", extra).cancel())
        cancel(extra)
        returned = stages(state["p1"])
        require(D(ordered["on_order"]) - D(returned["on_order"]) == D(returned["requested"]) - D(ordered["requested"]) > 0, f"{ordered} {returned}")
        amended = suite.call("officer", _amend, extra)
        review = stages(state["p1"])
        shown = see()
        cancel(amended)
        restored = stages(state["p1"])
        require(review["status"] == "Needs Review", f"Amended order {review}")
        require(any(r["reason"] for r in shown["review"]), "The projection still counts an unclear proposal")
        require(restored == returned, f"Cancelled amendment left a trace: {restored}")
        return {"order": extra, "officer": refused_to_officer, "ordered": ordered, "after_cancel": returned, "amended": review, "restored": restored}
    suite.check("AC-26 AC-44 AC-48 cancelled and amended order", cancellation)

    def unlinked():
        before, figures_before = stages(state["p2"]), see()
        name = order(suite, supplier, HOUSING, 10, 42000, day(16))
        after = stages(state["p2"])
        require(before == after, "An independent order was linked by similarity")
        require(D(see()["lines"]["committed"]) - D(figures_before["lines"]["committed"]) == 10 * unit, "Independent commitment")
        check = suite.call("planner", api.refresh_requirement, state["p2"], modified(state["p2"]))
        require(check["freshness"] == "Changed", "An independent order must change the requirement")
        from erpnext.buying.doctype.purchase_order.purchase_order import update_status
        suite.call("officer", update_status, "Closed", name)
        return {"order": name, "freshness": check["freshness"], "changes": check["changes"][:3]}
    suite.check("AC-25 independent order is committed but never linked", unlinked)


def phase_b_lifecycle(suite, previous_report):
    """Finish the native order cases on the documents of one completed release. Release stays disabled."""
    from led_planning.services import release_sources

    require(not frappe.conf.led_release_enabled, "These cases need no release")
    evidence = json.loads(previous_report.read_text())
    checks = evidence["checks"]
    proof = checks["B1 genuine profile accepted, wrong digest refused"]
    require(evidence["site"] == SITE and evidence["phase"] == "b" and proof["status"] == "passed"
            and proof["evidence"]["profile"]["source_digest"] == release_sources.source_digest(), "The report belongs to another source")
    state = {"p1": checks["B2 replan and activate after qualification fixtures"]["evidence"]["proposal"]}
    old = frappe.get_doc(DOC, state["p1"])
    state["p2"] = frappe.db.get_value(DOC, {"state": "Approved", "item_code": HOUSING, "supplier": old.supplier}, "name")
    first_order = checks["S6 AC-24 one order for several requests"]["evidence"]["order"]

    def see():
        return suite.call("chief_accountant", api.get_payment_projection, COMPANY, supplier=old.supplier, commit=False)

    def linked(name):
        frappe.db.rollback()
        return service.linkage(frappe.get_doc(DOC, name))
    extra = {o["purchase_order"] for o in linked(old.name)["orders"]} - {first_order}
    require(len(extra) == 1, f"Expected the one order placed before the interruption: {extra}")
    state["extra"] = extra.pop()
    suite.check("S10 AC-42 replacement after a partial purchase", lambda: _replacement(state, see, linked), required=True)
    _after_replacement(suite, state, old.supplier, see, lambda name: quantity_stage_summary(linked(name)))


def _lineage(suite, state, supplier, first, last, see, linked, current, stages, *, resume=False):
    unit = D(46200)

    def release():
        rows = indexes(state["run"], HOUSING, first, last)
        state["rows"] = rows
        part = rows[:-2]  # Two rows stay unrequested until the replacement scenario.
        before = figures(see())
        fresh("manager", review_rows, state["run"], part, state["revision"])
        state["requests"] = fresh("planner", issue_rows, state["run"], part, state["revision"])
        draft = stages()
        for name in state["requests"]:
            suite.call("planner", submit_request, name)
        submitted, after = stages(), figures(see())
        require(draft == submitted and D(draft["requested"]) > 0 and D(draft["on_order"]) == 0, f"Stages {draft} {submitted}")
        require(before == after, "A Material Request moved an amount")
        require(sum(D(submitted[k]) for k in ("not_requested", "requested", "on_order", "received")) == state["need"], "Stages do not add up")
        return {"requests": len(state["requests"]), "stages": submitted, "projection": after, "freshness": current()}
    if not resume:
        suite.check("AC-48 released with the genuine profile: stages stay exclusive", release, required=True)

    def partial_order():
        chosen = state["requests"][:-2]
        state["po"] = suite.call("officer", buy, chosen, supplier)
        found, shown = linked(), see()
        ordered = found["ordered"]
        require(D(shown["lines"]["committed"]) == ordered * unit, "Committed")
        require(D(shown["lines"]["projected_verified"]) == (state["need"] - ordered) * unit, "Projected remainder")
        require(D(shown["totals"]["everything"]) == state["need"] * unit, "Total changed without a price difference")
        advance = shown["advances"][0]
        require(D(advance["planned"]) == ordered * unit * 30 / 100 == D(advance["expected"]), f"Planned advance {advance}")
        return {"order": state["po"], "rows": len(chosen), "stages": stages(), "projection": figures(shown), "advance": advance,
                "reconciliation": shown["reconciliation"], "freshness": current()}
    suite.check("S6 AC-24 one order for several requests", partial_order, required=True)

    def over_order():
        """ERPNext owns the limit: an order above its Material Request is refused and changes no stage."""
        from erpnext.stock.doctype.material_request.material_request import make_purchase_order

        def attempt():
            doc = make_purchase_order(state["requests"][-1])
            doc.update({"supplier": supplier, "transaction_date": nowdate()})
            doc.items[0].qty += 1
            doc.items[0].rate = doc.items[0].price_list_rate = 42000
            doc.set_missing_values()
            doc.insert()
            doc.submit()
        earlier, orders = stages(), frappe.db.count("Purchase Order")
        reason = refused("officer", "limit", attempt)
        require(stages() == earlier and frappe.db.count("Purchase Order") == orders, "The refused order left an effect")
        return {"reason": reason, "stages": earlier}
    suite.check("T021 AC-24 order above the request refused by ERPNext", over_order)

    def advance():
        planned = D(see()["advances"][0]["planned"])
        half = planned // 2
        pay(suite, supplier, float(half), [("Purchase Order", state["po"], float(half))])
        shown = see()
        row = shown["advances"][0]
        require(D(row["expected"]) == planned - half and D(row["cash_paid"]) == half, f"Advance {row}")
        require(D(shown["totals"]["everything"]) + D(shown["paid"]) == state["need"] * unit, "Value lost")
        return {"advance": row, "projection": figures(shown)}
    suite.check("S11 AC-43 planned advance, then part of it paid", advance)

    def receipt():
        state["pr"] = suite.call("warehouse", receive, state["po"], 4)
        first_check = stages()
        second = [current(), current()]
        require(D(first_check["received"]) > 0 and stages() == first_check, "Repeated refresh changed the stages")
        require(sum(D(first_check[k]) for k in ("not_requested", "requested", "on_order", "received")) == state["need"], "Stages do not add up")
        return {"stages": first_check, "freshness": second, "projection": figures(see())}
    suite.check("S12 AC-48 partial receipt and repeated refresh", receipt)

    def invoice():
        before = see()
        paid = D(before["advances"][0]["cash_paid"])
        state["pi"] = suite.call("chief_accountant", _bill_received, state["pr"], 42000, float(paid))
        shown = see()
        group = next(g for g in shown["reconciliation"] if state["pi"] in g["documents"])
        require(group["status"] == "Reconciled" and state["p1"] not in group["proposals"], f"Reconciliation {group}")
        require(D(group["unresolved"]) == 0 and D(group["price_variance"]) == 0, f"Variance {group}")
        require(D(shown["advances"][0]["expected"]) == 0 and D(shown["advances"][0]["cash_paid"]) == paid, "Advance projected again")
        return {"invoice": state["pi"], "reconciliation": group, "advance": shown["advances"][0], "projection": figures(shown), "freshness": current()}
    suite.check("S7 S13 AC-27 AC-49 invoice with moved advance on a linked order", invoice)

    def confidential():
        shown = suite.call("planner", api.get_proposal, state["p1"])
        text = json.dumps(shown, default=str)
        require("42000" not in text and state["pi"] not in text, "Planner view")
        outside = suite.call("chief_accountant", api.get_payment_projection, COMPANY, supplier=supplier, commit=False)
        require(state["p1"] not in json.dumps(outside, default=str), "An accountant received a proposal name")
        return {"documents_named_to_planner": len(shown["linkage"]["documents"])}
    suite.check("T4 linkage shows documents by native right only", confidential)

    def revise_part():
        """A revision of a partly bought proposal keeps the old quantity, so it cannot be approved; the original stays in force."""
        earlier, shown = stages(), figures(see())
        draft = suite.call("officer", api.revise, state["p1"])["name"]
        check = suite.call("planner", api.refresh_requirement, draft, modified(draft))
        require(check["freshness"] == "Changed" and check["changes"], f"The bought part was not noticed: {check}")
        reason = refused("officer", "requirement", api.submit_proposal, draft, modified(draft))
        require(frappe.db.get_value(DOC, state["p1"], "state") == "Approved", "The original left force")
        require(stages() == earlier and figures(see()) == shown, "The unapproved revision changed quantities or amounts")
        suite.call("officer", api.cancel, draft, modified(draft), "Replaced through a new material plan")
        return {"revision": draft, "changes": check["changes"][:3], "refused": reason, "original": stages()}
    suite.check("AC-21 revision after a partial purchase is refused, original unchanged", revise_part)

    def replace():
        """S10: a new proposal for the rows never requested replaces the first one."""
        run = calculate_run(suite)["run"]
        name = approved(suite, run, HOUSING, supplier, first, last, replace=[state["p1"]], advance=None)
        state["p2"], state["run2"] = name, run
        return _replacement(state, see, linked)
    suite.check("S10 AC-42 replacement after a partial purchase", replace)

    _after_replacement(suite, state, supplier, see, stages)

    def tomorrow():
        """V10: how the requirement reacts when the planning day moves."""
        from freezegun import freeze_time
        doc = frappe.get_doc(DOC, state["p2"])
        with suite.actor("planner"), freeze_time(day(1) + " 09:00:00", tick=True):
            try:
                changes = service.requirement_changes(doc)
                result = {"changes": len(changes), "sample": changes[:3]}
            except frappe.ValidationError as error:
                result = {"refused": str(error)}
        frappe.db.rollback()
        return result
    try:
        import freezegun  # noqa: F401
        suite.check("V10 requirement after the day moves (simulated clock, read only)", tomorrow)
    except ImportError:
        suite.not_run("V10 requirement after the day moves", "No clock simulation is installed; the check needs a second calendar day")


def verify_existing_receipt(suite, previous_report):
    """Check the recovery correction against the actual receipt and bill that receipt once."""
    require(not frappe.conf.led_release_enabled, "Keep release disabled for native accounting follow-up")
    evidence = json.loads(previous_report.read_text())
    require(evidence["site"] == SITE and evidence["phase"] == "b-lineage-resume", "The previous report is for a different case")
    partial = evidence["checks"]["S6 AC-24 one order for several requests"]
    require(partial["status"] == "passed", "Verified partial ordering must precede a receipt check")
    po = frappe.get_doc("Purchase Order", partial["evidence"]["order"])
    require(po.company == COMPANY and all(line.item_code == HOUSING for line in po.items), "Unexpected purchase order")
    run = frappe.db.get_value("LED Operational Release", COMPANY, "active_run")
    names = frappe.get_all(DOC, filters={"source_run": run, "supplier": po.supplier, "item_code": HOUSING,
                           "approved_at": ["is", "set"]}, pluck="name")
    require(len(names) == 1, "Expected the original proposal for the active release")
    name = names[0]
    rows = [line.name for line in po.items]
    receipts = set(frappe.get_all("Purchase Receipt Item", filters={"purchase_order_item": ["in", rows],
                                  "docstatus": 1}, pluck="parent"))
    require(len(receipts) == 1, "Expected exactly one submitted receipt")
    receipt = receipts.pop()
    pr = frappe.get_doc("Purchase Receipt", receipt)

    def calculate():
        def differences():
            return service.requirement_changes(frappe.get_doc(DOC, name))
        changes = [suite.call("planner", differences, commit=False) for _ in range(2)]
        stages = quantity_stage_summary(service.linkage(frappe.get_doc(DOC, name)))
        require(changes == [[], []] and D(stages["received"]) > 0, f"Receipt reconciliation {changes}")
        return {"proposal": name, "order": po.name, "receipt": receipt, "stages": stages, "freshness_differences": changes}

    def invoice():
        def see():
            return suite.call("chief_accountant", api.get_payment_projection, COMPANY, supplier=po.supplier, commit=False)
        before = see()
        advance = next(row for row in before["advances"] if row["order"] == po.name)
        existing = frappe.get_all("Purchase Invoice Item", filters={"pr_detail": ["in", [row.name for row in pr.items]],
                                 "docstatus": ["<", 2]}, pluck="parent")
        if existing:
            require(len(set(existing)) == 1 and frappe.db.get_value("Purchase Invoice", existing[0], "docstatus") == 1,
                    "A draft or competing invoice needs review")
            pi = existing[0]
        else:
            pi = suite.call("chief_accountant", _bill_received, receipt, 42000, float(advance["on_order"]))
        after = see()
        group = next(group for group in after["reconciliation"] if pi in group["documents"])
        require(group["unresolved"] == "0" and group["status"] == "Reconciled", f"Unresolved native balance: {group}")
        planner = suite.call("planner", api.get_proposal, name, commit=False)["linkage"]
        finance = suite.call("combined_finance", api.get_proposal, name, commit=False)["linkage"]
        require(planner["invoiced"] is None and all(doc["name"] != pi for doc in planner["documents"]), "Invoice was disclosed")
        require(D(finance["invoiced"]) == sum(D(row.stock_qty) for row in pr.items)
                and any(doc["name"] == pi and doc["doctype"] == "Purchase Invoice" for doc in finance["documents"]),
                f"Invoice evidence did not follow the receipt: {finance}")
        return {"invoice": pi, "receipt": receipt, "order": po.name, "reconciliation": group,
                "planner_invoice_withheld": True, "finance_invoiced": finance["invoiced"]}

    suite.check("AC-48 native receipt refresh after replay correction", calculate)
    suite.check("FR-020 AC-49 linked native receipt invoiced once at PO rate", invoice)


def _bill_received(receipt, rate, advance):
    from erpnext.stock.doctype.purchase_receipt.purchase_receipt import make_purchase_invoice
    doc = make_purchase_invoice(receipt)
    doc.update({"posting_date": nowdate(), "bill_no": f"F005-{frappe.generate_hash(length=8)}", "bill_date": nowdate()})
    for row in doc.items:
        row.rate = row.price_list_rate = rate
    doc.allocate_advances_automatically = 0
    doc.set_missing_values()
    doc.calculate_taxes_and_totals()
    doc.set_advances()
    for row in doc.advances:
        row.allocated_amount = min(advance, row.advance_amount)
    doc.insert()
    doc.submit()
    return doc.name


def _amend(name):
    old = frappe.get_doc("Purchase Order", name)
    doc = frappe.copy_doc(old)
    doc.amended_from = name
    doc.insert()
    doc.submit()
    return doc.name


def phase_demo(suite):
    """Prepare the browser demonstration: no open proposals and one material plan of today."""
    cleanup_open(suite)
    suite.check("Demonstration plan", lambda: {"run": calculate_run(suite)["run"]}, required=True)
    print(suite.results["checks"]["Demonstration plan"]["evidence"]["run"])


def phase_full_advance(suite):
    """Verify the remaining S7 case with one separately labelled native order."""
    require(not frappe.conf.led_release_enabled, "Keep release disabled during the accounting check")

    def execute():
        stamp = frappe.generate_hash(length=6)
        supplier = frappe.get_doc({"doctype": "Supplier", "supplier_name": f"F005 Payment Full Advance {stamp}",
                                   "supplier_group": "LED Component Suppliers", "country": "Vietnam",
                                   "payment_terms": "F005 Net 30"}).insert().name
        frappe.db.commit()
        po = order(suite, supplier, HOUSING, 300, 42000, day(16))
        pe = pay(suite, supplier, 4158000, [("Purchase Order", po, 4158000)])
        pi = bill(suite, po, rate=43000, qty=200, advances=4158000)
        shown = suite.call("chief_accountant", api.get_payment_projection, COMPANY, supplier=supplier, commit=False)
        amounts = (D(shown["lines"]["committed"]), D(shown["lines"]["payable"]), D(shown["paid"]))
        require(amounts == (4620000, 5302000, 4158000) and not shown["unresolved"], f"Full allocation: {amounts}")
        advance = shown["advances"][0]
        require((D(advance["on_order"]), D(advance["on_invoices"]), D(advance["expected"])) == (0, 4158000, 0),
                f"Advance allocations disagree: {advance}")
        return {"purchase_order": po, "payment": pe, "invoice": pi, **figures(shown),
                "advance": advance, "reconciliation": shown["reconciliation"]}

    suite.check("S7 AC-28 AC-49 whole advance moves to the invoice", execute, required=True)


def phase_attachments(suite):
    """Test private evidence before and after withdrawing the uploader's Company scope."""
    from frappe.core.doctype.file.utils import find_file_by_url
    from frappe.utils.file_manager import save_file

    def scenario():
        require(not frappe.conf.led_release_enabled, "Keep release disabled during permission verification")
        require(not frappe.db.exists("User Permission", {"user": email("officer2"), "allow": "Company"}),
                "The test uploader already has a Company restriction")

        # Rules cannot be deleted, so every run needs its own supplier.
        supplier = frappe.get_doc({"doctype": "Supplier", "supplier_name": f"F005 Evidence {frappe.generate_hash(length=6)}",
                                   "supplier_group": "LED Component Suppliers", "country": "Vietnam"}).insert().name
        frappe.db.commit()

        def upload():
            stamp = frappe.generate_hash(length=8)
            evidence = save_file(f"F005-supplier-evidence-{stamp}.txt", f"F005 scoped evidence {stamp}".encode(),
                                 None, None, is_private=1)
            unrelated = save_file(f"F005-unrelated-file-{stamp}.txt", f"F005 ordinary file {stamp}".encode(),
                                  None, None, is_private=1)
            rule = frappe.get_doc({"doctype": "LED Supplier Order Rule", "company": COMPANY, "supplier": supplier,
                "item_code": CARTON, "uom": "Nos", "minimum_qty": 10, "evidence_type": "Catalogue",
                "evidence_reference": "F005 Company-scoped test evidence", "attachment": evidence.file_url,
                "valid_from": nowdate()}).insert()
            require(frappe.db.get_value("File", evidence.name, "attached_to_name") == rule.name, "File was not bound to the rule")
            return rule.name, evidence.file_url, unrelated.file_url

        rule_name, file_url, other_url = suite.call("officer2", upload)
        allowed = suite.call("officer2", find_file_by_url, file_url, commit=False)
        auditor = suite.call("auditor", find_file_by_url, file_url, commit=False)
        denied = suite.call("restricted", find_file_by_url, file_url, commit=False)
        require(allowed and auditor and not denied, "The file did not follow the Company's permissions")
        grant = frappe.get_doc({"doctype": "User Permission", "user": email("officer2"), "allow": "Company", "for_value": OTHER,
                               "apply_to_all_doctypes": 1}).insert().name
        frappe.db.commit()
        try:
            require(not suite.call("officer2", find_file_by_url, file_url, commit=False), "Company revocation did not take effect")
            require(suite.call("officer2", find_file_by_url, other_url, commit=False), "Ordinary owner access changed")
        finally:
            frappe.delete_doc("User Permission", grant)
            frappe.db.commit()
        require(suite.call("officer2", find_file_by_url, file_url, commit=False), "Restored permission was not applied")
        return {"rule": rule_name, "uploader_original": True, "unrestricted_auditor": True,
                "other_company": False, "uploader_after_revocation": False, "ordinary_owner_access": True, "uploader_restored": True}

    suite.check("AC-47 evidence follows the rule after Company access is withdrawn", scenario, required=True)


PHASES = {"a": phase_a, "b": phase_b, "c": phase_c, "c-full-advance": phase_full_advance,
          "demo": phase_demo, "attachments": phase_attachments}
