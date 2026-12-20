"""Closure phases of the isolated Feature 005 acceptance run: settlement, freshness, revision and real interleavings."""
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
import json
from threading import Event
import time
from unittest.mock import patch

import frappe
from frappe.utils import get_datetime, getdate, now_datetime, nowdate

from led_planning.adapters import procurement_planning as api
from led_planning.services import procurement_proposal as service
from led_planning.services.replenishment import _hash
from led_planning.tests import feature005_site_suite as site
from led_planning.tests.feature005_site_phases import (D, DOC, VAT, approved, cleanup_open, close_orders, day, modified, native, quantity_stage_summary,
    settle_release_fixtures, spec)
from led_planning.tests.feature005_site_suite import CARTON, CHIP, COMPANY, HOUSING, STORES, calculate_run, connect, counts, email, hand_over as site_hand_over, require

HEATSINK, DIFFUSER, CONNECTOR = "RM-ALUMINUM-HEAT-SINK", "RM-POLYCARBONATE-DIFFUSER", "RM-WIRE-CONNECTOR"
PCB = "RM-LED-PCB-ALUMINUM"  # Housing is covered by the settled receipts.
RATES = {CHIP: 2400, PCB: 42000, CARTON: 6000, HEATSINK: 38000, DIFFUSER: 12000, CONNECTOR: 3500}


def phase_settle(suite):
    """Bring every obligation issued by Feature 003 to its accepted terminal state with native documents only."""
    from led_planning.services.release_control import _all_issued, _terminal

    require(not frappe.conf.led_release_enabled, "Keep release disabled while obligations are settled")
    authority = frappe.get_doc("LED Operational Release", COMPANY)

    def table():
        rows = []
        for entry in _all_issued(authority):
            line = frappe.get_doc("Material Request", entry["material_request"]).items[0]
            rows.append({"claim": entry["claim"], "request": line.parent, "child": line.name, "item": line.item_code, "requested": str(D(line.stock_qty)),
                         "ordered": str(D(line.ordered_qty)), "received": str(D(line.received_qty))})
        return rows

    def preflight():
        snapshot = json.loads(frappe.db.get_value("LED MRP Run", authority.active_run, "snapshot_json"))
        with suite.actor("manager"):
            try:
                return {"status": "terminal", "obligations": len(_terminal(authority, snapshot))}
            except (frappe.ValidationError, site.PlanningError) as error:
                return {"status": "blocked", "reason": str(error)}

    def reopen():
        """Earlier test cleanup closed linked orders by mistake. The native action opens them again."""
        from erpnext.buying.doctype.purchase_order.purchase_order import update_status
        requests = [entry["material_request"] for entry in _all_issued(authority)]
        orders = set(frappe.get_all("Purchase Order Item", filters={"docstatus": 1, "material_request": ["in", requests]}, pluck="parent"))
        closed, gate = frappe.get_all("Purchase Order", filters={"name": ["in", orders], "status": "Closed"}, pluck="name"), preflight()
        for name in closed:
            suite.call("officer", update_status, "Submitted", name)
        return {"reopened": {n: frappe.db.get_value("Purchase Order", n, "status") for n in closed}, "preflight_before": gate, "preflight_after": preflight()}
    suite.check("Linked orders closed by an earlier test cleanup are open again", reopen, required=True)

    def settle():
        before, gate = table(), preflight()
        claims = frappe.db.sql("SELECT name, state, covered_qty, native_name, modified FROM `tabLED Replenishment Claim` ORDER BY name")
        release = frappe.db.sql("SELECT revision, active_run, issued_manifest_json, modified FROM `tabLED Operational Release`")
        made = settle_release_fixtures(suite, items=(CARTON, HOUSING))
        frappe.db.rollback()
        after = table()
        require(all(r["requested"] == r["ordered"] == r["received"] for r in after), "An obligation is still open")
        require(claims == frappe.db.sql("SELECT name, state, covered_qty, native_name, modified FROM `tabLED Replenishment Claim` ORDER BY name")
                and release == frappe.db.sql("SELECT revision, active_run, issued_manifest_json, modified FROM `tabLED Operational Release`"),
                "Settlement changed a Claim or the release authority")
        final = preflight()
        require(final["status"] == "terminal", f"Preflight: {final}")
        return {"before": before, "preflight_before": gate, "native_documents": made, "after": after, "preflight_after": final}
    suite.check("T030 open obligations settled by native order and receipt", settle, required=True)

    def full():
        """The proposals behind the settled requests now show exactly what was received."""
        result = {}
        for name in frappe.get_all(DOC, filters={"source_run": authority.active_run, "item_code": HOUSING, "approved_at": ["is", "set"]}, pluck="name"):
            doc = frappe.get_doc(DOC, name)
            stages = quantity_stage_summary(service.linkage(doc))
            require(D(stages["requested"]) == D(stages["on_order"]) == 0 and D(stages["received"]) + D(stages["not_requested"]) == D(doc.required_qty), f"{name} {stages}")
            result[name] = stages
        return result
    suite.check("AC-24 AC-48 linkage after complete native receipt", full)


# Real interleavings ------------------------------------------------------------

def lock_names(item, supplier):
    keys = ({"kind": "procurement-proposal-v1", "company": COMPANY, "warehouse": STORES, "item": item}, {"purchase_workflow": COMPANY},
            {"kind": "supplier-order-rule-v1", "company": COMPANY, "supplier": supplier, "item_code": item, "uom": "Nos"})
    return ["led:" + _hash(key)[:60] for key in keys]


def held_locks(names):
    return [name for name in names if frappe.db.sql("SELECT IS_USED_LOCK(%s)", name)[0][0] is not None]


def interleaved(who, args, point, act, *, writer_waits=False):
    """Decide in one session; run `act` in another at the named point of the decision.

    `start`: the source view is open, the long calculation begins.
    `read`: the long calculation accepted; no source is protected yet.
    `held`: every source is held and checked, the decision is not yet saved.
    """
    target = {"start": "_current_plan", "read": "_check_unprotected", "held": "_check_protected"}[point]
    original, reached, acted, timeline = getattr(service, target), Event(), Event(), []
    mark = lambda text: timeline.append({"event": text, "at": str(now_datetime())})
    started = time.monotonic()

    def paused(*values):
        if reached.is_set():
            return original(*values)
        result = None if point == "start" else original(*values)
        mark(f"decision reached '{point}'")
        reached.set()
        if writer_waits:
            time.sleep(4)
        else:
            require(acted.wait(120), "The second session did not finish")
        return original(*values) if point == "start" else result

    def decide():
        connect(email(who))
        try:
            with patch.object(service, target, paused):
                try:
                    value = api.decide(*args)
                    mark("decision is committed next")
                    frappe.db.commit()
                    outcome = {"ok": True, "value": value}
                except Exception as error:
                    frappe.db.rollback()
                    outcome = {"ok": False, "error": type(error).__name__, "message": str(error)[:500]}
            doc = frappe.db.get_value(DOC, args[0], ["item_code", "supplier"], as_dict=True)
            outcome["locks_held_after"] = held_locks(lock_names(doc.item_code, doc.supplier))
            return outcome
        finally:
            reached.set()
            frappe.destroy()

    def write():
        connect()
        try:
            require(reached.wait(600), "The decision did not reach the point")
            begin = time.monotonic()
            value = act()
            frappe.db.commit()
            mark("second session committed")
            return {"value": value, "seconds": round(time.monotonic() - begin, 2)}
        finally:
            acted.set()
            frappe.destroy()

    frappe.db.rollback()
    with ThreadPoolExecutor(2) as pool:
        first, second = pool.submit(decide), pool.submit(write)
        outcome, other = first.result(), second.result()
    require(not outcome["locks_held_after"], f"A lock survived the request: {outcome}")
    return {"decision": outcome, "second_session": other, "timeline": timeline, "seconds": round(time.monotonic() - started, 1)}


def hold_supplier(name, on):
    """The native supplier block. Returns the native status."""
    doc = frappe.get_doc("Supplier", name)
    doc.update({"on_hold": int(on), "hold_type": "All" if on else "", "release_date": None})
    doc.save()
    return {"supplier": name, "blocked": bool(doc.is_blocked_for("All"))}


def history(name):
    return [e["action"] for e in json.loads(frappe.db.get_value(DOC, name, "history_json", cache=False))]


def phase_closure(suite):
    require(not frappe.conf.led_release_enabled, "These cases run with release disabled")
    cleanup_open(suite)
    close_orders(suite)
    stamp, state = frappe.generate_hash(length=6), {}
    first, last = day(16), day(32)

    def supplier(label):
        return frappe.get_doc({"doctype": "Supplier", "supplier_name": f"F005 Payment {label} {stamp}", "supplier_group": "LED Component Suppliers",
                               "country": "Vietnam", "payment_terms": "F005 Net 30"}).insert().name

    def quotation(name, items, until):
        return suite.call("officer", native("Supplier Quotation", supplier=name, transaction_date=nowdate(), valid_till=until, taxes=VAT,
            items=[{"item_code": item, "qty": 500, "rate": RATES[item], "warehouse": STORES, "lead_time_days": 4} for item in items]))

    def prepare(name, who_supplies, key="A", reason="Test selection", submit=True, **changes):
        specs = [spec(key, who_supplies, (nowdate(), changes.get("qty")))]
        suite.call("officer", api.save_alternatives, name, specs, modified(name), key, reason, changes.get("advance"))
        if submit:
            suite.call("officer", api.submit_proposal, name, modified(name))
        return name

    def decide(name, who="manager", replace=None, comment="Agreed"):
        return suite.call(who, api.decide, name, "Approved", modified(name), comment, replace)

    def figures_of(name):
        shown = suite.call("combined_finance", api.get_payment_projection, COMPANY, supplier=name, commit=False)
        return {**shown["lines"], "review": shown["review"], "proposals": sorted({e["document"] for e in shown["entries"] if e["category"] == "projected"})}

    def unchanged(before):
        frappe.db.rollback()
        require(counts() == before, "A native document, Claim, release record or ledger row changed")

    def setup():
        state["main"], state["expiring"], state["restricted"], state["second"] = (supplier(x) for x in ("Main", "Expiry", "Restriction", "Interleaving"))
        frappe.db.commit()
        quotation(state["main"], list(RATES), day(60))
        state["quote"] = quotation(state["expiring"], [DIFFUSER], nowdate())
        quotation(state["restricted"], [HEATSINK], day(60))
        quotation(state["second"], [CONNECTOR], day(60))
        state["run"] = calculate_run(suite)["run"]
        made = suite.call("planner", site_hand_over, state["run"], list(RATES), first, last)
        state["p"] = {row["item"]: row["name"] for row in made}
        version = frappe.db.get_value(DOC, made[0]["name"], "forecast_version")
        state["f1"] = version
        return {"run": state["run"], "forecast": version, "proposals": state["p"], "suppliers": [state[k] for k in ("main", "expiring", "restricted", "second")]}
    suite.check("Setup: six requirements of one genuine plan", setup, required=True)
    p = state["p"]

    def expiry():
        """The native expiry job marks the quotation; only the date that this job reads is injected."""
        from erpnext.buying.doctype.supplier_quotation import supplier_quotation as native_quotation

        name = prepare(p[DIFFUSER], state["expiring"])
        before = {"state": frappe.db.get_value(DOC, name, "state"), "quotation": frappe.db.get_value("Supplier Quotation", state["quote"], "status"),
                  "valid_till": frappe.db.get_value("Supplier Quotation", state["quote"], "valid_till")}
        with patch.object(native_quotation, "nowdate", lambda: day(1)):
            native_quotation.set_expired_status()
        frappe.db.commit()
        require(frappe.db.get_value("Supplier Quotation", state["quote"], "status", cache=False) == "Expired", "The native job did not expire the quotation")
        watched = counts()
        refused = suite.denied("manager", "price changed or is no longer valid", api.decide, name, "Approved", modified(name), "Agreed")
        unchanged(watched)
        doc = frappe.get_doc(DOC, name)
        require(doc.state == "Pending Approval" and not doc.approved_at and "Approved" not in history(name), "A refused approval changed the proposal")
        require(service.linkage(doc)["status"] == "None" and state["quote"] not in refused, "Obligation or source name in the refusal")
        suite.call("officer", api.withdraw, name, modified(name))
        again = suite.denied("officer", "", api.submit_proposal, name, modified(name))
        prepare(name, state["main"], reason="The first quotation expired")
        return {"before": before, "native_status": "Expired", "refused": refused, "resubmission_refused": again,
                "recovered_with": state["main"], "state": frappe.db.get_value(DOC, name, "state"), "history": history(name)}
    suite.check("AC-16 quotation expires between submission and approval", expiry)

    def restriction():
        name = prepare(p[HEATSINK], state["restricted"])
        blocked = hold_supplier(state["restricted"], True)
        frappe.db.commit()
        watched = counts()
        refused = suite.denied("manager", "supplier is no longer eligible", api.decide, name, "Approved", modified(name), "Agreed")
        unchanged(watched)
        doc = frappe.get_doc(DOC, name)
        require(doc.state == "Pending Approval" and not doc.approved_at and service.linkage(doc)["status"] == "None", "A refused approval changed the proposal")
        hold_supplier(state["restricted"], False)
        frappe.db.commit()
        accepted = decide(name)
        unchanged(watched)
        return {"native_block": blocked, "refused": refused, "after_release": accepted, "history": history(name)}
    suite.check("AC-16 supplier restricted between submission and approval", restriction)

    def revision():
        """AC-21: the approved content stays, a new revision replaces it in one transaction."""
        original = prepare(p[CHIP], state["main"], advance={"percent": 20, "reason": "Deposit"})
        decide(original)
        frozen = frappe.db.sql(f"SELECT order_qty, supplier, alternatives_json, pricing_json, requirement_json, net_amount FROM `tab{DOC}` WHERE name=%s", original)
        value = figures_of(state["main"])["projected_verified"]

        def edit(force):
            doc = frappe.get_doc(DOC, original)
            doc.order_qty = 1
            doc.save(ignore_permissions=force)
        refused = {"native edit": suite.denied("officer", "", edit, False), "forced edit": suite.denied("manager", "only through", edit, True),
                   "service edit": suite.denied("officer", "while the proposal is Approved", api.save_alternatives, original, [], modified(original))}
        made = suite.call("officer", api.revise, original)
        again = suite.call("officer", api.revise, original)
        new = made["name"]
        require(again == {"name": new, "existing": True}, "A second working revision was created")
        need = int(D(frappe.db.get_value(DOC, original, "required_qty")))
        prepare(new, state["main"], qty=need + 30, reason="Packing agreed with the supplier")
        rev = frappe.get_doc(DOC, new)
        require((rev.root_proposal, rev.revision, rev.state) == (original, 2, "Pending Approval") and frappe.db.get_value(DOC, original, "state") == "Approved",
                "The approved revision must stay in force")
        require(figures_of(state["main"])["projected_verified"] == value, "A pending revision entered Projected")
        unnamed = suite.denied("manager", original, api.decide, new, "Approved", modified(new), "Agreed")
        require(frappe.db.get_value(DOC, original, "state", cache=False) == "Approved", "A failed replacement changed the approved revision")

        saved, calls = service._save, []

        def failing(doc):
            calls.append((doc.name, doc.state))
            if doc.name == new:
                raise frappe.ValidationError("Injected failure after the old revision was superseded")
            return saved(doc)
        with patch.object(service, "_save", failing):
            broken = suite.denied("manager", "Injected failure", api.decide, new, "Approved", modified(new), "Agreed", [original])
        require(calls == [(original, "Superseded"), (new, "Approved")], f"The failure did not fall between both writes: {calls}")
        states = {n: frappe.db.get_value(DOC, n, "state", cache=False) for n in (original, new)}
        require(states == {original: "Approved", new: "Pending Approval"}, f"The replacement was not atomic: {states}")
        result = decide(new, who="manager2", replace=[original])
        old, rev = frappe.get_doc(DOC, original), frappe.get_doc(DOC, new)
        require((old.state, rev.state) == ("Superseded", "Approved") and old.closed_at == rev.approved_at, "Supersession and approval differ in time")
        require(frozen == frappe.db.sql(f"SELECT order_qty, supplier, alternatives_json, pricing_json, requirement_json, net_amount FROM `tab{DOC}` WHERE name=%s", original),
                "Historical content changed")
        seen = suite.call("auditor", api.get_proposal, original, commit=False)
        require(seen["state"] == "Superseded" and seen["pricing"] and seen["decision"]["selected"], "The old revision is no longer readable")
        shown = figures_of(state["main"])
        require(shown["projected_verified"] == "0" and D(shown["projected_advisory"]) == (need + 30) * D(2640), f"Projected {shown}")
        require(frappe.db.count(DOC, {"item_code": CHIP, "state": "Approved"}) == 1, "Two approved revisions")
        state["chip"] = new
        return {"original": original, "revision": new, "refused": refused, "unnamed_replacement": unnamed, "injected_failure": broken, "states_after_failure": states,
                "result": result, "projected": {"before": value, "after_advisory": shown["projected_advisory"]}, "history_old": history(original), "history_new": history(new)}
    suite.check("AC-21 immutable approval, new revision and atomic replacement", revision)

    # AC-52 -------------------------------------------------------------------
    args = lambda name, comment="Agreed", replace=None: (name, "Approved", modified(name), comment, replace)

    def evidence_after_read():
        prepare(p[CONNECTOR], state["second"])
        watched = counts()
        result = interleaved("manager", args(p[CONNECTOR]), "read", lambda: hold_supplier(state["second"], True))
        frappe.db.rollback()
        require(not result["decision"]["ok"] and "no longer eligible" in result["decision"]["message"], f"{result}")
        require(frappe.db.get_value(DOC, p[CONNECTOR], "state", cache=False) == "Pending Approval", "Changed evidence was approved")
        hold_supplier(state["second"], False)
        frappe.db.commit()
        unchanged(watched)
        return result
    suite.check("AC-52 supplier blocked after the source read: refused", evidence_after_read)

    def role_withdrawn():
        user = email("manager2")

        def remove():
            frappe.get_doc("User", user).remove_roles(service.MANAGER)
            return "role removed"
        try:
            result = interleaved("manager2", args(p[CONNECTOR]), "read", remove)
        finally:
            frappe.db.rollback()
            frappe.get_doc("User", user).add_roles(service.MANAGER)
            frappe.db.commit()
        require(result["decision"]["error"] == "PermissionError", f"{result}")
        require(frappe.db.get_value(DOC, p[CONNECTOR], "state", cache=False) == "Pending Approval", "Approved without the role")
        return result
    suite.check("AC-52 AC-51 approver role withdrawn during the approval: refused", role_withdrawn)

    def evidence_held():
        result = interleaved("manager", args(p[CONNECTOR]), "held", lambda: hold_supplier(state["second"], True), writer_waits=True)
        frappe.db.rollback()
        require(result["decision"]["ok"] and result["second_session"]["seconds"] > 3, f"The native writer did not wait: {result}")
        require([e["event"] for e in result["timeline"]][-1] == "second session committed", f"Order {result['timeline']}")
        shown = figures_of(state["second"])
        require(shown["projected_verified"] == "0" and any("no longer eligible" in (r["reason"] or "") for r in shown["review"]), f"Later block ignored {shown}")
        retry = suite.call("manager", api.decide, *args(p[CONNECTOR]))
        require(retry["existing"] and history(p[CONNECTOR]).count("Approved") == 1, "The retry was not idempotent")
        hold_supplier(state["second"], False)
        frappe.db.commit()
        return {**result, "projection_after_block": {k: shown[k] for k in ("projected_verified", "review")}, "retry": retry}
    suite.check("AC-52 supplier blocked after the evidence lock: waits for the decision", evidence_held)

    def stock_after_read():
        """The earlier counterexample: stock posted after the long calculation, before the save."""
        prepare(p[PCB], state["main"])
        made = {}

        def receive():
            made["entry"] = stock_receipt(PCB, 400, 42000)
            return made["entry"]
        result = interleaved("manager", args(p[PCB]), "read", receive)
        frappe.db.rollback()
        doc = frappe.get_doc(DOC, p[PCB])
        require(not result["decision"]["ok"] and "changed since submission" in result["decision"]["message"], f"{result}")
        require(doc.state == "Pending Approval" and not doc.approved_at and "Approved" not in history(doc.name), "A changed source was approved")
        require(figures_of(state["main"])["projected_verified"] == "0", "A refused approval entered Projected")
        frappe.get_doc("Stock Entry", made["entry"]).cancel()
        frappe.db.commit()
        return {**result, "state": doc.state, "approved_after_restore": decide(doc.name)["state"]}
    suite.check("AC-52 stock posted after the long calculation: refused before the save", stock_after_read)

    def competing():
        other = suite.call("planner", site_hand_over, state["run"], [CARTON], first, day(27))[0]["name"]
        state["carton2"] = other
        prepare(p[CARTON], state["main"])
        prepare(other, state["main"])
        both = suite.together([("manager", api.decide, args(p[CARTON], "Race")), ("manager2", api.decide, args(other, "Race"))])
        frappe.db.rollback()
        require(sum(r["ok"] for r in both) == 1, f"Expected one approval: {both}")
        winner, loser = (p[CARTON], other) if both[0]["ok"] else (other, p[CARTON])
        refused = suite.denied("manager", winner, api.decide, *args(loser, "Second try"))
        require(not held_locks(lock_names(CARTON, state["main"])), "A lock survived")
        state["carton"], state["pending"] = winner, loser
        return {"together": both, "winner": winner, "loser_retry": refused}
    suite.check("AC-52 AC-17 competing proposals decided at the same moment", competing, required=True)

    def outdated():
        """An approval that still shows the content from before withdrawal and resubmission."""
        name, old = state["pending"], modified(state["pending"])
        suite.call("officer", api.withdraw, name, old)
        prepare(name, state["main"], reason="Prepared again")
        refused = suite.denied("manager", "changed this proposal", api.decide, name, "Approved", old, "Agreed", [state["carton"]])
        stamp_now, entries = modified(name), len(history(name))
        repeated = suite.call("officer", api.submit_proposal, name, old)
        require(repeated == name and modified(name) == stamp_now and len(history(name)) == entries, "The repeated submission was recorded twice")
        return {"outdated": refused, "repeated_submission": repeated}
    suite.check("AC-52 AC-18 outdated revision refused, repeated submission idempotent", outdated)

    # AC-19 -------------------------------------------------------------------
    def versions():
        fresh = site.new_forecast
        return {"later": fresh(first="2027-02-10", last="2027-02-28", method="weekday_mean"),
                "other_item": fresh(last="2027-02-28", items=("LED-DOWNLIGHT-9W",), method="weekday_mean"),
                "overlap": fresh(last="2027-02-28", method="weekday_mean", approve=False)}

    def unrelated():
        state["versions"] = versions()
        live = [p[HEATSINK], state["chip"], p[CONNECTOR], p[PCB], state["carton"], state["pending"]]
        shown = {n: suite.call("manager", api.get_proposal, n, commit=False) for n in live}
        require(all(v["freshness"] == "Current" and v["checked_today"] and not v["freshness_reason"] for v in shown.values()), "An unrelated version made a proposal stale")
        state["live"], state["before"] = live, figures_of(state["main"])
        return {"versions": state["versions"], "draft_overlap_ignored": True, "current": live, "projected": state["before"]}
    suite.check("AC-19 other period, other product and unapproved versions change nothing", unrelated, required=True)

    def race():
        """The overlapping version is approved while a manager decides on the older requirement."""
        result = interleaved("manager", args(state["pending"], "Replace", [state["carton"]]), "read", lambda: site.approve_forecast(state["versions"]["overlap"]))
        frappe.db.rollback()
        require(not result["decision"]["ok"] and "newer approved forecast" in result["decision"]["message"], f"{result}")
        require({frappe.db.get_value(DOC, state[k], "state", cache=False) for k in ("pending",)} == {"Pending Approval"}
                and frappe.db.get_value(DOC, state["carton"], "state", cache=False) == "Approved", "The refused replacement changed a proposal")
        return result
    suite.check("AC-19 AC-52 overlapping forecast approved during a decision: refused", race, required=True)

    def stale():
        watched = counts()
        for name in state["live"]:
            shown = suite.call("manager", api.get_proposal, name, commit=False)
            require(shown["freshness"] == "Changed" and not shown["checked_today"] and "newer approved" in shown["freshness_reason"], f"{name} still looks current")
        listed = {r["name"]: r for r in suite.call("officer", api.list_proposals, COMPANY, "Approved", commit=False)["rows"]}
        require(all(listed[n]["freshness"] == "Changed" for n in state["live"] if n in listed), "The list still shows Current")
        after = figures_of(state["main"])
        require(not after["proposals"] and all(after[k] == "0" for k in ("projected_verified", "projected_pending", "projected_advisory")), f"Projected {after}")
        require({r["document"] for r in after["review"]} >= {state["chip"], p[PCB], state["carton"]} and after["committed"] == state["before"]["committed"], f"{after}")
        require(frappe.db.get_value("LED Forecast Version", state["f1"], "status") == "Approved", "The earlier version must stay approved")
        checked = suite.call("planner", api.refresh_requirement, state["carton"], modified(state["carton"]))
        refused = {"approve": suite.denied("manager", "newer approved forecast", api.decide, *args(state["pending"], "Again", [state["carton"]])),
                   "hand over": suite.denied("planner", "newer approved forecast", site_hand_over, state["run"], [DIFFUSER], first, last)}
        suite.call("officer", api.withdraw, state["pending"], modified(state["pending"]))
        refused["submit"] = suite.denied("officer", "newer approved forecast", api.submit_proposal, state["pending"], modified(state["pending"]))
        unchanged(watched)
        return {"earlier_version": state["f1"], "new_version": state["versions"]["overlap"], "check": checked, "refused": refused, "projection": after}
    suite.check("AC-19 earlier proposals are stale, native records untouched", stale)

    def replacement():
        run = calculate_run(suite, version=state["versions"]["overlap"])["run"]
        made = {r["item"]: r["name"] for r in suite.call("planner", site_hand_over, run, [CARTON, CHIP], first, last)}
        prepare(made[CARTON], state["main"])
        unnamed = suite.denied("manager", state["carton"], api.decide, *args(made[CARTON]))
        decide(made[CARTON], replace=[state["carton"]])
        need = D(frappe.db.get_value(DOC, made[CARTON], "required_qty"))
        shown = figures_of(state["main"])
        require(shown["proposals"] == [made[CARTON]] and D(shown["projected_verified"]) == need * 6600, f"Projected twice or not at all: {shown}")
        require(frappe.db.get_value(DOC, state["carton"], "state", cache=False) == "Superseded", "The earlier proposal was not superseded")
        # A plan made after the new approval may still name the earlier version: the planner's explicit choice.
        old_plan = calculate_run(suite, version=state["f1"])["run"]
        choice = suite.call("planner", site_hand_over, old_plan, [CONNECTOR], first, last)[0]["name"]
        explicit = suite.call("planner", api.get_proposal, choice, commit=False)
        require(explicit["freshness"] == "Current", "An explicit later plan was rejected")
        return {"run": run, "proposal": made[CARTON], "superseded": state["carton"], "unnamed": unnamed, "projected": shown["projected_verified"],
                "explicit_earlier_version": {"run": old_plan, "proposal": choice, "freshness": explicit["freshness"]}}
    suite.check("AC-19 new plan replaces the earlier proposal and is projected once", replacement)

    def retired():
        """A version retired through its native form by a manager."""
        version = state["versions"]["overlap"]
        name = frappe.db.get_value(DOC, {"forecast_version": version, "state": "Approved"}, "name")
        frappe.set_user("led.f004.manager@example.invalid")
        doc = frappe.get_doc("LED Forecast Version", version)
        doc.status = "Superseded"
        doc.save()
        frappe.db.commit()
        frappe.set_user("Administrator")
        shown, figures = suite.call("manager", api.get_proposal, name, commit=False), figures_of(state["main"])
        require("no longer approved" in shown["freshness_reason"] and name not in figures["proposals"], f"{shown['freshness_reason']} {figures}")
        return {"version": version, "proposal": name, "reason": shown["freshness_reason"], "projection": figures}
    suite.check("AC-19 retired forecast version withdraws its proposal from Projected", retired)

    def effects():
        shown = [frappe.db.count(d) for d in ("LED Replenishment Claim", "LED Operational Release", "Material Request")]
        return {"claims_releases_requests": shown, "locks": [held_locks(lock_names(i, state["main"])) for i in RATES]}
    suite.check("Closure: no Claim, release or request created and no lock kept", effects)


def stock_receipt(item, qty, rate):
    entry = frappe.get_doc({"doctype": "Stock Entry", "stock_entry_type": "Material Receipt", "company": COMPANY,
        "items": [{"item_code": item, "qty": qty, "t_warehouse": STORES, "basic_rate": rate}]}).insert()
    entry.submit()
    return entry.name


def sales_order(qty):
    """Firm demand above the forecast of one day inside the proposal window."""
    due, warehouse = day(22), "Finished Goods - LMD"
    doc = frappe.get_doc({"doctype": "Sales Order", "company": COMPANY, "customer": "Hanoi Lighting Solutions Co., Ltd.", "transaction_date": nowdate(),
        "delivery_date": due, "items": [{"item_code": "LED-DOWNLIGHT-12W", "qty": qty, "rate": 100000, "delivery_date": due, "warehouse": warehouse}]}).insert()
    doc.submit()
    return doc.name


def purchase_order(supplier, item, qty):
    return native("Purchase Order", supplier=supplier, transaction_date=nowdate(), schedule_date=day(5), taxes=VAT,
                  items=[{"item_code": item, "qty": qty, "rate": RATES[item], "warehouse": STORES, "schedule_date": day(5)}])()


def undo(doctype, name):
    frappe.db.rollback()
    frappe.get_doc(doctype, name).cancel()
    frappe.db.commit()


def phase_protected(suite):
    """AC-52 after the correction: no approval is saved on changed sources, and its protection is short."""
    from contextlib import contextmanager
    import os
    import signal
    import subprocess
    import sys

    from led_planning.services import decision_guard as guard

    require(not frappe.conf.led_release_enabled, "These cases run with release disabled")
    cleanup_open(suite)
    close_orders(suite)
    first, last, state, measured = day(16), day(32), {}, []
    args = lambda name: (name, "Approved", modified(name), "Agreed", None)

    @contextmanager
    def observed():
        """Measure the real protection from its first source lock to the end of the transaction."""
        original = guard.protect

        def protect(*values):
            begin = time.monotonic()
            proof = original(*values)
            entry = {"waited_before": round(proof.metrics["hold_started"] - begin, 3), "acquired_in": round(proof.metrics["acquisition_seconds"], 3),
                     "rows": proof.metrics["rows_scanned"]}

            def ended():
                entry.setdefault("held_seconds", round(time.monotonic() - proof.metrics["hold_started"], 2))
            frappe.local.db.after_commit.add(ended)
            frappe.local.db.after_rollback.add(ended)
            measured.append(entry)
            return proof
        with patch.object(guard, "protect", protect):
            yield

    @contextmanager
    def short():
        """Skip only the provisional long calculation. The protected check alone must find the change."""
        with patch.object(service, "_check_unprotected", lambda *values: None):
            yield

    def see():
        shown = suite.call("combined_finance", api.get_payment_projection, COMPANY, supplier=state["supplier"], commit=False)
        return {**{k: shown["lines"][k] for k in ("projected_verified", "projected_pending")}, "review": [(r["document"], r["reason"], r["amount"]) for r in shown["review"]]}

    def untouched(name):
        frappe.db.rollback()
        doc = frappe.get_doc(DOC, name)
        require(doc.state == "Pending Approval" and not doc.approved_at and "Approved" not in history(name), f"{name} was decided")
        require(see()["projected_verified"] == state["projected"], "Projected changed")
        return doc.state

    def setup():
        state["supplier"] = frappe.get_doc({"doctype": "Supplier", "supplier_name": f"F005 Payment Guard {frappe.generate_hash(length=6)}",
            "supplier_group": "LED Component Suppliers", "country": "Vietnam", "payment_terms": "F005 Net 30"}).insert().name
        frappe.db.commit()
        items = (DIFFUSER, CONNECTOR, PCB, HEATSINK)
        suite.call("officer", native("Supplier Quotation", supplier=state["supplier"], transaction_date=nowdate(), valid_till=day(60), taxes=VAT,
            items=[{"item_code": i, "qty": 500, "rate": RATES[i], "warehouse": STORES, "lead_time_days": 4} for i in items]))
        state["run"], state["projected"] = calculate_run(suite)["run"], "0"
        shown = suite.call("planner", api.get_requirements, state["run"], commit=False)
        rivals = {i["item"]: i["other_forecasts"] for i in shown["items"]}
        require(all(rivals[i] for i in items), f"Competing approved forecasts are not shown: {rivals}")
        refused = {"no choice": suite.denied("planner", "more than one approved forecast", api.hand_over, state["run"], [PCB], first, last),
                   "other version": suite.denied("planner", "This plan uses", api.hand_over, state["run"], [PCB], first, last, "LED-FC-00001")}
        state["p"] = {r["item"]: r["name"] for r in suite.call("planner", site_hand_over, state["run"], list(items), first, last)}
        chosen = json.loads(frappe.db.get_value(DOC, state["p"][PCB], "history_json"))[0]
        require(chosen["forecast_chosen"] == shown["forecast_version"] and chosen["other_forecasts"] == rivals[PCB], f"{chosen}")
        for name in state["p"].values():
            suite.call("officer", api.save_alternatives, name, [spec("A", state["supplier"], (nowdate(), None))], modified(name), "A", "Test selection", None)
            suite.call("officer", api.submit_proposal, name, modified(name))
        return {**{k: state[k] for k in ("run", "p", "supplier")}, "refused": refused, "recorded_choice": chosen}
    suite.check("AC-19 competing forecasts need the planner's explicit choice", setup, required=True)
    p = state["p"]

    def reproduced():
        """Same steps as LED-PP-00059 on 2026-12-20: 1,000 units received when the calculation starts."""
        watched, made = [frappe.db.count(d) for d in ("Material Request", "LED Replenishment Claim", "Purchase Order")], {}
        with observed():
            result = interleaved("manager", args(p[DIFFUSER]), "start", lambda: made.setdefault("entry", stock_receipt(DIFFUSER, 1000, 12000)))
        require(not result["decision"]["ok"] and "changed since submission" in result["decision"]["message"], f"{result}")
        evidence = {**result, "state": untouched(p[DIFFUSER]), "projection": see(), "protection": measured[-1]}
        undo("Stock Entry", made["entry"])
        require([frappe.db.count(d) for d in ("Material Request", "LED Replenishment Claim", "Purchase Order")] == watched, "A native document appeared")
        return evidence
    suite.check("AC-52 earlier defect repeated: stock changed at the start of the calculation, refused", reproduced, required=True)

    def matrix():
        """Each kind of source changes after the provisional answer and before the protection."""
        name, rows = p[DIFFUSER], {}
        cases = {"stock receipt": (lambda: stock_receipt(DIFFUSER, 1000, 12000), "Stock Entry"), "sales demand": (lambda: sales_order(300), "Sales Order"),
                 "purchase order": (lambda: purchase_order(state["supplier"], DIFFUSER, 500), "Purchase Order"),
                 "material request": (lambda: native("Material Request", material_request_type="Purchase", transaction_date=nowdate(), schedule_date=day(20),
                     items=[{"item_code": DIFFUSER, "qty": 50, "warehouse": STORES, "schedule_date": day(20)}])(), "Material Request")}
        for label, (change, doctype) in cases.items():
            made = {}
            with short(), observed():
                result = interleaved("manager", args(name), "read", lambda: made.setdefault("name", change()))
            try:
                require(not result["decision"]["ok"] and "changed since submission" in result["decision"]["message"], f"{label}: {result}")
                rows[label] = {"document": made["name"], "refused": result["decision"]["message"], "state": untouched(name), "protection": measured[-1]}
            finally:
                undo(doctype, made["name"])
        return rows
    suite.check("AC-52 stock, demand and purchasing changes just before the protected check: refused", matrix)

    def before():
        """Already changed when the manager opens the approval: the first calculation refuses, nothing is protected."""
        entry, seen = stock_receipt(DIFFUSER, 1000, 12000), len(measured)
        frappe.db.commit()
        with observed():
            refused = suite.denied("manager", "changed since submission", api.decide, *args(p[DIFFUSER]))
        undo("Stock Entry", entry)
        require(len(measured) == seen, "The sources were protected for an early refusal")
        return {"refused": refused, "state": untouched(p[DIFFUSER])}
    suite.check("AC-52 source changed before the approval starts: refused without protection", before)

    def writers():
        """Native stock, demand and purchasing writers start while the sources are held."""
        name, inside, records = p[DIFFUSER], Event(), {}
        original = service._check_protected

        def slow(*values):
            result = original(*values)
            inside.set()
            time.sleep(2)
            return result

        def write(label, change):
            connect()
            try:
                inside.wait(60)
                begin = time.monotonic()
                document = change()
                frappe.db.commit()
                records[label] = {"document": document, "waited_seconds": round(time.monotonic() - begin, 2), "committed_at": str(now_datetime())}
            except Exception as error:
                frappe.db.rollback()
                records[label] = {"error": type(error).__name__, "message": str(error)[:300]}
            finally:
                frappe.destroy()

        def approve():
            connect(email("manager"))
            try:
                value = api.decide(*stamp)
                frappe.db.commit()
                return {"ok": True, "value": value, "committed_at": str(now_datetime())}
            finally:
                inside.set()
                frappe.destroy()
        stamp, other = args(name), state["supplier"]
        frappe.db.rollback()
        with short(), observed(), patch.object(service, "_check_protected", slow), ThreadPoolExecutor(4) as pool:
            jobs = [pool.submit(write, *job) for job in (("Stock Entry", lambda: stock_receipt(DIFFUSER, 1000, 12000)), ("Sales Order", lambda: sales_order(300)),
                                                          ("Purchase Order", lambda: purchase_order(other, CONNECTOR, 5)))]
            decision = pool.submit(approve).result()
            [job.result() for job in jobs]
        frappe.db.rollback()
        approved_at = get_datetime(frappe.db.get_value(DOC, name, "approved_at"))
        evidence = {"decision": decision, "writers": records, "approved_at": str(approved_at), "protection": measured[-1]}
        require(all("document" in r and r["waited_seconds"] > 1 for r in records.values()), f"A writer failed or did not wait: {evidence}")
        require(all(get_datetime(r["committed_at"]) > approved_at for r in records.values()), f"A change was committed during the decision: {evidence}")
        evidence["projection_after_approval"] = see()
        found = suite.call("planner", api.refresh_requirement, name, modified(name))
        evidence["next_check"] = {"freshness": found["freshness"], "projection": see()}
        for doctype, record in records.items():
            undo(doctype, record["document"])
        require(D(evidence["projection_after_approval"]["projected_verified"]) > 0 and found["freshness"] == "Changed"
                and evidence["next_check"]["projection"]["projected_verified"] == "0", f"{evidence}")
        return evidence
    suite.check("AC-52 native writers wait for the decision; their later change is found by the next check", writers)

    def open_writer(seconds, item, act):
        """A native transaction that is already open and uncommitted when the approval needs the sources."""
        started, outcome = Event(), {}

        def write():
            connect()
            try:
                document = act()
                started.set()
                time.sleep(seconds)
                # Touch a table that sorts before the first one: a waiting lock chain would deadlock here.
                frappe.db.sql("SELECT name FROM `tabBin` WHERE item_code=%s FOR UPDATE", item)
                frappe.db.commit()
                outcome.update({"document": document, "result": "committed"})
            except Exception as error:
                frappe.db.rollback()
                outcome.update({"result": type(error).__name__, "message": str(error)[:300]})
            finally:
                started.set()
                frappe.destroy()

        def approve():
            started.wait(60)
            connect(email("manager"))
            try:
                begin = time.monotonic()
                try:
                    value = api.decide(*stamp)
                    frappe.db.commit()
                    result = {"ok": True, "value": value}
                except Exception as error:
                    frappe.db.rollback()
                    result = {"ok": False, "error": type(error).__name__, "message": str(error)[:300]}
                return {**result, "seconds": round(time.monotonic() - begin, 2), "locks": held_locks(lock_names(CONNECTOR, state["supplier"]))}
            finally:
                frappe.destroy()
        stamp = args(p[CONNECTOR])
        frappe.db.rollback()
        with short(), observed(), ThreadPoolExecutor(2) as pool:
            job = pool.submit(write)
            decision = pool.submit(approve).result()
            job.result()
        frappe.db.rollback()
        require(outcome["result"] == "committed" and not decision["locks"], f"The native writer lost: {outcome} {decision}")
        undo("Stock Entry", outcome["document"])
        return {"approval": decision, "writer": outcome}

    def waits():
        state["projected"] = see()["projected_verified"]
        short_one = open_writer(3, CONNECTOR, lambda: stock_receipt(CONNECTOR, 1000, 3500))
        require("changed since submission" in short_one["approval"]["message"], f"{short_one}")
        long_one = open_writer(22, CONNECTOR, lambda: stock_receipt(CONNECTOR, 1000, 3500))
        require("Try again in a moment" in long_one["approval"]["message"] and long_one["approval"]["seconds"] < 21, f"{long_one}")
        return {"writer finishes in 3 s": short_one, "writer stays open for 22 s": long_one, "state": untouched(p[CONNECTOR])}
    suite.check("AC-52 open native transaction: never deadlocked; seen afterwards or approval times out", waits)

    def unrelated():
        """A change of another Item does not block this decision."""
        made = {}
        with short(), observed():
            result = interleaved("manager", args(p[CONNECTOR]), "read", lambda: made.setdefault("entry", stock_receipt(HOUSING, 1, 42000)))
        undo("Stock Entry", made["entry"])
        require(result["decision"]["ok"], f"{result}")
        state["projected"] = see()["projected_verified"]
        return {**result, "protection": measured[-1]}
    suite.check("AC-52 unrelated change is not a reason to refuse", unrelated)

    def child(name, marker):
        """Approve in a process of its own and tell when the named step is reached."""
        code = ("import sys, time\nfrom unittest.mock import patch\nfrom led_planning.tests.feature005_site_suite import admit, connect, email\n"
                "from led_planning.adapters import procurement_planning as api\nfrom led_planning.services import procurement_proposal as service\nimport frappe\n"
                "admit(); connect(email('manager'))\noriginal = getattr(service, sys.argv[3])\n"
                "def step(*a):\n    print('reached', flush=True)\n    time.sleep(3)\n    result = original(*a)\n    print('finished', flush=True)\n    time.sleep(60)\n    return result\n"
                "with patch.object(service, '_check_unprotected', lambda *a: None) if sys.argv[3] == '_check_protected' else patch.object(service, 'unused', None, create=True):\n"
                "    with patch.object(service, sys.argv[3], step):\n        api.decide(sys.argv[1], 'Approved', sys.argv[2], 'Agreed')\nfrappe.db.commit()\n")
        return subprocess.Popen([sys.executable, "-B", "-c", code, name, modified(name), marker], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)

    def killed():
        """The server process dies in the long calculation, then with every source held."""
        name, result = p[PCB], {}
        for label, marker, until in (("during the calculation", "_check_unprotected", "reached"), ("with the sources held", "_check_protected", "finished")):
            before, process = (modified(name), history(name)), child(name, marker)
            try:
                require(any(line.strip() == until for line in process.stdout), f"{label}: the approval did not reach the step")
                held = held_locks(lock_names(PCB, state["supplier"]))
                time.sleep(10 if until == "reached" else 0)  # Seven seconds into the long calculation.
                require(process.poll() is None, f"{label}: the approval ended before it was interrupted")
            finally:
                if process.poll() is None:
                    os.kill(process.pid, signal.SIGKILL)
                process.wait()
            begin = time.monotonic()
            entry = stock_receipt(HOUSING, 1, 42000)  # Works only when the source locks are gone.
            frappe.db.commit()
            freed = round(time.monotonic() - begin, 2)
            undo("Stock Entry", entry)
            require(held and (modified(name), history(name)) == before and not held_locks(lock_names(PCB, state["supplier"])), f"{label}: a trace of the decision stayed")
            result[label] = {"state": untouched(name), "locks_before": len(held), "locks_after": 0, "native_posting_afterwards_seconds": freed}
        return result
    suite.check("AC-52 interrupted approval: nothing saved, no lock kept", killed)

    def doubled():
        """The same manager approves twice at the same moment, then once more. The whole calculation runs."""
        stamp = args(p[PCB])
        with observed():
            both = suite.together([("manager", api.decide, stamp), ("manager", api.decide, stamp)])
            frappe.db.rollback()
            again = suite.call("manager", api.decide, *stamp)
        require(any(r["ok"] for r in both) and again["existing"] and history(p[PCB]).count("Approved") == 1, f"{both} {again}")
        refused = [r["message"] for r in both if not r["ok"]]
        require(refused == ["Another user is deciding on this Item. Try again in a moment."], f"{refused}")
        return {"together": both, "repeated": again, "history": history(p[PCB]), "protection": measured[-1]}
    suite.check("AC-52 double approval is recorded once", doubled)

    def summary():
        held = sorted(m["held_seconds"] for m in measured if "held_seconds" in m)
        return {"protections": len(held), "held_seconds": {"shortest": held[0], "median": held[len(held) // 2], "longest": held[-1]},
                "acquisition_seconds_longest": max(m["acquired_in"] for m in measured), "rows": measured[-1]["rows"], "all": measured}
    suite.check("AC-52 measured protection", summary)

    def leave_pending():
        locks = [held_locks(lock_names(i, state["supplier"])) for i in p]
        require(not any(locks) and not frappe.conf.led_release_enabled and not service.release_available(), f"{locks}")
        return {"for_browser": {"run": state["run"], "pending_proposal": p[HEATSINK]}, "release_enabled": False}
    suite.check("No lock kept, release disabled; one submitted proposal left for the browser", leave_pending)


PHASES = {"settle": phase_settle, "closure": phase_closure, "protected": phase_protected}
