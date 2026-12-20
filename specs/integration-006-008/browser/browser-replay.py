"""Browser demonstration of Features 006 -> 007 -> 008 on the isolated demo site.

Restore the opening snapshot and start serve-isolated.py first. Usage: browser-replay.py --output DIRECTORY
Buttons are clicked with the mouse. Numbers are compared with native documents that the same user reads over REST.
Steps 4, 11 and 12 are native ERPNext actions; they run over the native API as the user who owns the document.
"""
import argparse
from contextlib import suppress
import importlib.util
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time

import requests
from websockets.sync.client import connect

HERE = Path(__file__).resolve().parent
RUNTIME = Path("/workspace/development/lmd-bench/verification/f006-runtime-20261221")
STATION, SINK = "Electrical Test Bench", "RM-ALUMINUM-HEAT-SINK"

# The browser driver of the accepted Feature 005 demonstration is reused unchanged.
_spec = importlib.util.spec_from_file_location("f005_browser", HERE.parents[1] / "005-procurement-cash-flow-planning/integration/browser-replay.py")
f005 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(f005)
f005.RUNTIME, f005.base.BASE = RUNTIME, "http://127.0.0.1:18506"

RECORDER = """(() => {
    if (window.__calls) return true;
    window.__calls = []; window.__errors = []; window.__changed = Date.now();
    window.addEventListener('error', e => window.__errors.push(e.message));
    window.addEventListener('unhandledrejection', e => window.__errors.push('Unhandled: ' + (e.reason?.message || e.reason)));
    const original = frappe.call;
    frappe.call = function (options, ...rest) {
        const method = typeof options === 'string' ? options : options?.method;
        const answer = original.call(this, options, ...rest);
        // The older dashboard queues load on their own; one of them needs about 33 s with this site's Feature 005 workload.
        if (!/^led_planning\\.adapters\\.(execution|production_)/.test(String(method))) return answer;
        const entry = {method, args: options?.args || {}, started: performance.now()};
        window.__calls.push(entry); window.__changed = Date.now();
        const end = (key, value) => { entry.ms = performance.now() - entry.started; entry[key] = value; window.__changed = Date.now(); };
        answer?.then?.(r => end('result', r?.message), e => end('error', String(e?.status || e?.message || 'failed')));
        return answer;
    };
    return true;
})()"""
VISIBLE = "x => x.getClientRects().length"


class Browser(f005.Browser):
    def wait(self, expression, stage, limit=60):
        return super().wait(expression, stage, limit)

    def sign_in(self, key):
        super().sign_in(key)
        self.open_desk()
        self.evaluate(RECORDER)

    def idle(self, limit=60):
        self.wait("window.__calls.every(c => 'ms' in c) && Date.now() - window.__changed > 350 && !document.body.innerText.includes('Checking orders')", "Requests answered", limit)

    def go(self, *route):
        before = self.evaluate("window.__calls.length")
        self.evaluate(f"void frappe.set_route(...{json.dumps(route)}); true")
        self.wait(f"frappe.get_route()[0] === {json.dumps(route[0])} && window.__calls.length > {before}", f"Page {route}")
        self.idle()

    def form(self, doctype, name):
        self.evaluate(f"void frappe.set_route('Form', {json.dumps(doctype)}, {json.dumps(name)}); true")
        self.wait(f"window.cur_frm?.docname === {json.dumps(name)} && !cur_frm.is_new() && Boolean([...document.querySelectorAll('.form-layout')].find({VISIBLE}))", f"Form {name}")
        time.sleep(1)

    def text(self):
        return self.evaluate(f"[...document.querySelectorAll('.page-container')].filter({VISIBLE}).map(x => x.innerText).join('\\n')")

    def click(self, element, label):
        """A real mouse click in the middle of one visible, enabled element."""
        self.wait(f"(el => Boolean(el && !el.disabled))({element})", label)
        box = self.evaluate(f"(el => {{ el.scrollIntoView({{block: 'center'}}); const r = el.getBoundingClientRect(); return {{x: r.x + r.width / 2, y: r.y + r.height / 2}}; }})({element})")
        for event in ("mousePressed", "mouseReleased"):
            self.call("Input.dispatchMouseEvent", {**box, "type": event, "button": "left", "clickCount": 1})

    def press(self, label, row=None, scope=".page-container"):
        """Click a button by its text or accessible name, optionally inside the table row that contains a text."""
        inside = f".filter(b => b.closest('tr')?.innerText.includes({json.dumps(row)}))" if row else ""
        self.click(f"[...document.querySelectorAll({json.dumps(scope + ' button')})].filter({VISIBLE}){inside}"
                   f".find(b => [b.innerText.trim(), b.getAttribute('aria-label')].includes({json.dumps(label)}))", label)

    def has(self, label, row=None):
        inside = f".filter(b => b.closest('tr')?.innerText.includes({json.dumps(row)}))" if row else ""
        return self.evaluate(f"Boolean([...document.querySelectorAll('.page-container button')].filter({VISIBLE}){inside}.find(b => b.innerText.trim() === {json.dumps(label)} && !b.disabled))")

    def modal(self, value, label):
        """Type in the open dialog and press its main button."""
        box = f"[...document.querySelectorAll('.modal.show')].filter({VISIBLE}).pop()"
        self.wait(f"Boolean({box}?.querySelector('textarea'))", "Dialog")
        time.sleep(.5)  # The dialog slides in; a click at its first position would miss the button.
        if value:
            self.evaluate(f"(el => {{ el.focus(); el.value = {json.dumps(value)}; el.dispatchEvent(new Event('input', {{bubbles: true}})); el.dispatchEvent(new Event('change', {{bubbles: true}})); }})({box}.querySelector('textarea'))")
        self.click(f"[...{box}.querySelectorAll('button')].filter({VISIBLE}).find(b => b.innerText.trim() === {json.dumps(label)})", label)

    def done(self, method):
        """The last answered request of one endpoint, after the page became quiet."""
        self.wait(f"window.__calls.some(c => c.method.endsWith({json.dumps('.' + method)}))", method)
        self.idle()
        call = self.last(method)
        assert call and "error" not in call, f"{method}: {call}"
        return call["result"], round(call["ms"] / 1000, 3)

    def act(self, method, action):
        count = f"window.__calls.filter(c => c.method.endsWith({json.dumps('.' + method)}) && 'ms' in c).length"
        before = self.evaluate(count)
        action()
        self.wait(f"{count} > {before}", method)
        return self.done(method)

    def native(self, doctype, name):
        return self.evaluate(f"fetch('/api/resource/' + encodeURIComponent({json.dumps(doctype)}) + '/' + encodeURIComponent({json.dumps(name)})).then(r => r.json()).then(r => r.data || null)")

    def status(self, path):
        return self.evaluate(f"fetch({json.dumps(path)}).then(r => r.status)")


def native_step(name):
    answer = subprocess.run([sys.executable, "-W", "ignore", "-B", "-m", "led_planning.tests.feature006_site_suite", "step", name], capture_output=True, text=True)
    assert answer.returncode == 0, f"Native step {name}: {answer.stderr[-600:]}"
    return json.loads(answer.stdout.strip().splitlines()[-1])


def run(browser, steps, perform=native_step, opening=True, shown=0):
    """`perform` does steps 4, 11 and 12. `opening` shows the saved 004 and 005 records of the short demonstration."""
    d = json.loads((RUNTIME / "demo.json").read_text())
    a, b, c, po = d["A"], d["B"], d["C"], d["purchase_order"]

    def step(name, picture=None, top=True, **facts):
        nonlocal shown
        if picture:
            shown += 1
            if top:
                browser.evaluate("window.scrollTo(0, 0)")
            time.sleep(.4)
            browser.screenshot(f"{shown:02d}-{picture}.png")
            facts["picture"] = f"{shown:02d}-{picture}.png"
        facts["console_errors"] = browser.evaluate("window.__errors || []")
        steps.append({"step": name, **facts})
        print("OK", name, json.dumps(facts, ensure_ascii=False, default=str)[:260], flush=True)

    def says(*texts):
        for text in texts:
            browser.wait(f"[...document.querySelectorAll('.page-container')].some(x => x.getClientRects().length && x.innerText.includes({json.dumps(text)}))", f"Not displayed: {text}")

    def control_rows():
        return {row["name"]: row for row in browser.done("production_control")[0]["work_orders"]}

    # 0-3. Planner: saved Features 004 and 005 records, where the orders come from, then readiness
    browser.sign_in("planner")
    if opening:
        browser.form("LED Forecast Version", d["forecast"])
        assert browser.native("LED Forecast Version", d["forecast"])["status"] == "Approved"
        step("0a saved forecast (no automatic link to the orders below)", "saved-forecast")
        browser.evaluate(f"void frappe.set_route('procurement-payment-planning', {json.dumps(d['saved_proposal'])}); true")
        browser.wait("document.body.innerText.includes('Approved as a purchasing decision. Nothing has been ordered.')", "Saved purchase proposal", 180)
        step("0b saved Feature 005 purchase proposal", "saved-purchase-proposal", proposal=d["saved_proposal"])
    browser.form("Production Plan", d["plan"])
    step("1 native Production Plan", "native-production-plan")
    browser.go("production-control")
    rows, seconds = browser.done("production_control")
    rows = {row["name"]: row for row in rows["work_orders"]}
    says("No stock is reserved in ERPNext", f"Missing 220 Nos of {SINK}", "100 of 320 Nos", "Only part of it", "Yes, all of it", "Yes, continue")
    compared = {}
    for name in (a, b, c):
        native = browser.native("Work Order", name)
        assert float(rows[name]["qty"]) == native["qty"] and float(rows[name]["produced"]) == native["produced_qty"], name
        says(f"{native['produced_qty']:g} / {native['qty']:g} Nos")
        compared[name] = {"qty": native["qty"], "produced": native["produced_qty"], "material": rows[name]["material_state"], "can_make_now": rows[name]["can_make_now"]}
    step("2 Planner reads Production Control", "production-control", seconds=seconds, compared_with_native=compared)
    browser.press("Materials", b)
    says("Materials of " + b, f"400 goes first to {a}", "It is not a reservation", po)
    stock = native_step("stock")  # The Planner may not read Bin, so the comparison reads it outside the browser.
    sink = next(m for m in rows[b]["materials"] if m["item"] == SINK)
    assert float(sink["stock"]) == stock["actual_qty"] == 500 and not stock["reserved_stock"], stock
    step("3 Materials of B, stock equals the native Bin", "materials-of-b", top=False, native_bin=stock, held_earlier=sink["held_earlier"])

    perform("delay")
    step("4 native: supplier later, customer earlier")

    # 5. Manager: the exception list
    browser.sign_in("manager")
    browser.go("planning-dashboard")
    view = browser.evaluate("window.__calls.filter(c => c.method.includes('production_exceptions.get_view')).pop().result")
    found = sorted((r["rule"], r["source_name"]) for r in view["rows"])
    assert found == sorted([("Material shortage", b), ("Late order", b), ("Late purchase", po)]), found
    says("Production problems", "Check Now", "Material shortage", "Late order", "Late purchase")
    browser.act("check_now", lambda: browser.press("Check Now"))
    says("0 new, 0 opened again, 0 solved")
    step("5 Manager sees three problems", "three-problems", problems=found)

    # 6-8. Planner: take, note, plan again
    browser.sign_in("planner")
    browser.go("planning-dashboard")
    browser.act("take", lambda: browser.press("Take", "Material shortage"))
    browser.press("Add Note", "Material shortage")
    card, _ = browser.act("add_note", lambda: browser.modal("Supplier confirmed the later date.", "Save"))
    says("In Progress")
    step("6a Planner takes the problem and adds a note", "taken-and-noted", history=[h["action"] for h in card["history"]])
    browser.press("View Materials", "Material shortage")
    browser.wait("frappe.get_route()[1] === 'order'", "One order")
    browser.idle()
    says("Materials of " + b)
    browser.press("Plan Again")
    plan, first = browser.done("get_plan")
    late = next(r for r in plan["plan"]["rows"] if r["name"] == b)["before"]["late_days"]
    says("If the order is kept", f"{late} days late")
    step("6b Plan Again: what happens if the order is kept", "plan-again-kept", seconds=first, late_days=late)
    browser.press(f"Move {b} up")
    says("Calculate first")
    assert not browser.has("Save Draft"), "A plan that was not calculated can be saved"
    result, seconds = browser.act("preview", lambda: browser.press("Calculate Plan"))
    after = {r["name"]: r["after"] for r in result["rows"]}
    assert after[b]["late_days"] == 0 and after[a]["late_days"] == 0 and after[a]["can_make_now"] == "180", after
    says("On time", "A new order of work does not create material")
    step("7 the proposal", "plan-again-proposal", seconds=seconds, before=result["before"], after=result["after"])
    browser.field("What changed?", "Forecast")
    assert browser.has("Open MM Planning") and not browser.has("Save Draft")
    step("7b a changed forecast is sent to planning", "forecast-goes-to-planning", top=False)
    browser.field("What changed?", "Supply")
    browser.field("Explanation", "The supplier moved the heat sinks; the second customer needs an earlier date.")
    draft, _ = browser.act("save_draft", lambda: browser.press("Save Draft"))
    sent, _ = browser.act("submit", lambda: browser.press("Submit for Approval"))
    name = sent["name"]
    assert not browser.has("Approve") and browser.has("Withdraw")
    says("Waiting for a Production Manager who did not prepare this plan.")
    refused = browser.evaluate("fetch('/api/method/led_planning.adapters.production_replan.decide', {method: 'POST', headers: {'Content-Type': 'application/json', 'X-Frappe-CSRF-Token': frappe.csrf_token}, "
                               f"body: JSON.stringify({{name: {json.dumps(name)}, decision: 'Approved', modified: {json.dumps(sent['modified'])}}})}}).then(r => r.status)")
    assert refused == 403, f"Planner approval returned {refused}"
    step("8 submitted; the Planner cannot approve", "submitted-no-approve-button", plan=name, direct_request_status=refused)

    # 9. Manager approves; nothing native changes
    before = {n: browser.native("Work Order", n)["modified"] for n in (a, b, c)}
    proof = native_step("state")
    browser.sign_in("manager")
    browser.go("production-control", "replan")
    browser.press(name)
    browser.done("get_replan")
    says("Before and after", "Waiting" if browser.has("Withdraw") else "Approve")
    step("9a Manager compares before and after", "manager-decision")
    browser.press("Approve")
    result, seconds = browser.act("decide", lambda: browser.modal("Agreed", "Approve"))
    assert result["state"] == "Approved"
    says("The approval did not change any Work Order", "Not changed")
    assert before == {n: browser.native("Work Order", n)["modified"] for n in (a, b, c)}, "A Work Order changed"
    changed = [k for k, v in native_step("state").items() if v != proof[k]]
    assert not changed, f"Native records changed: {changed}"
    step("9b approved, no native record changed", "approved-nothing-changed", seconds=seconds, protected_seconds=result.get("timing"), native_records_changed=changed)
    browser.go("planning-dashboard")
    says("Approved plan not carried out")
    step("9c the plan that waits for its native edit is listed", "plan-not-carried-out")

    # 10. Manager edits the native forms
    targets = {r["name"]: r["after"] for r in result["result"]["rows"]}
    for order in (b, a):
        browser.form("Work Order", order)
        start, end = targets[order]["start"] + " 08:00:00", targets[order]["end"] + " 17:00:00"
        browser.evaluate(f"cur_frm.set_value({{planned_start_date: {json.dumps(start)}, planned_end_date: {json.dumps(end)}}}).then(() => true)")
        browser.evaluate("cur_frm.save('Update').then(() => true)")
        saved = browser.native("Work Order", order)
        assert saved["planned_end_date"].startswith(targets[order]["end"]), saved["planned_end_date"]
    step("10a Manager changes the dates on the native Work Order form", "native-work-order")
    browser.go("production-control", "replan", name)
    browser.act("get_replan", lambda: browser.press("Check Progress"))
    says("Carried out in ERPNext", "Updated")
    step("10b the plan is carried out", "carried-out")
    browser.go("planning-dashboard")
    browser.act("check_now", lambda: browser.press("Check Now"))
    says("No open problem. Every source was read.")
    step("10c every problem was closed by its source", "no-open-problem")

    perform("produce")
    browser.sign_in("shopfloor")
    browser.go("production-control")
    rows = control_rows()
    native = browser.native("Work Order", b)
    assert native["produced_qty"] == 100 == float(rows[b]["produced"]) and rows[b]["material_state"] == "Ready"
    says("100 / 320 Nos", "Yes, continue")
    assert not browser.has("Plan Again") and not browser.has("Review Plans")
    step("11 Shop Floor follows the partial completion of B", "partial-completion", native_produced=native["produced_qty"])
    perform("receive")
    browser.sign_in("manager")
    browser.go("production-control")
    rows = control_rows()
    assert rows[a]["material_state"] == "Ready" and rows[a]["can_make_now"] == "400"
    step("12 the receipt makes A ready", "a-is-ready", a=rows[a]["material_state"], can_make_now=rows[a]["can_make_now"])
    browser.go("planning-dashboard")
    browser.press("Resolved")
    browser.idle()
    says("Material shortage", "Late purchase")
    browser.evaluate("[...document.querySelectorAll('.led-exceptions details')].forEach(x => { x.open = true; }); true")
    says("Supplier confirmed the later date.", "Source confirms it is solved")
    step("13 the history is complete", "resolved-history")

    # Other roles
    browser.size(420, 900)
    browser.go("production-control")
    overflow = browser.evaluate("document.documentElement.scrollWidth - window.innerWidth")
    step("narrow width 420 px", "narrow-production-control", page_overflow_px=overflow)
    browser.size(1440, 1100)
    browser.sign_in("purchasing")
    browser.go("planning-dashboard")
    assert not browser.has("Check Now") and not browser.has("Plan Again")
    page = browser.status("/api/method/led_planning.adapters.production_replan.get_plan?company=LED%20Manufacturing%20Demo")
    assert page == 403, page
    step("Purchasing has no check and no plans", "purchasing-view", plan_request_status=page)
    browser.sign_in("auditor")
    browser.go("planning-dashboard")
    assert not any(browser.has(x) for x in ("Take", "Add Note", "Check Now"))
    step("Auditor reads only", plan_readable=browser.status(f"/api/method/led_planning.adapters.production_replan.get_replan?name={name}"))
    for key in ("outsider", "limited"):
        browser.sign_in(key)
        answers = {m: browser.status(f"/api/method/led_planning.adapters.{m}&company=LED%20Manufacturing%20Demo") for m in
                   ("execution.production_control?x=1", "production_exceptions.get_view?x=1", "production_replan.get_plan?x=1")}
        plan_status = browser.status(f"/api/method/led_planning.adapters.production_replan.get_replan?name={name}")
        assert plan_status in (403, 404), f"{key}: {plan_status}"
        step(f"{key} is refused", requests=answers, plan=plan_status)
    return name


def run_other_buttons(browser, steps):
    """The buttons that the main story does not use, from the same opening position."""
    d = json.loads((RUNTIME / "demo.json").read_text())
    a, b = d["A"], d["B"]

    def step(name, **facts):
        facts["console_errors"] = browser.evaluate("window.__errors || []")
        steps.append({"step": name, **facts})
        print("OK", name, json.dumps(facts, ensure_ascii=False, default=str)[:200], flush=True)

    def route():
        return browser.evaluate("frappe.get_route()")

    def order():
        return [r["name"] for r in browser.last("preview")["result"]["rows"]]

    native_step("delay")
    before = native_step("state")
    browser.sign_in("planner")
    browser.go("planning-dashboard")
    browser.act("take", lambda: browser.press("Take", "Material shortage"))
    for label, row, target in (("Open Work Order", "Late order", ["Form", "Work Order", b]), ("Open Purchase Order", "Late purchase", ["Form", "Purchase Order", d["purchase_order"]])):
        browser.press(label, row)
        browser.wait(f"window.cur_frm?.docname === {json.dumps(target[2])}", label)
        assert route() == target, route()
        browser.go("planning-dashboard")
    step("dashboard: Open Work Order, Open Purchase Order")
    browser.act("production_control", lambda: browser.click(
        "[...document.querySelectorAll('.led-kpi-action')].find(x => x.getClientRects().length && x.innerText.includes('Orders short of material'))", "Tile"))
    assert route()[1:] == ["show", "short"], route()
    assert b in browser.text() and browser.has("Show All") and not browser.has("Materials", a)
    browser.press("Show All")
    assert browser.has("Materials", a)
    step("dashboard tile opens the filtered orders; Show All")
    browser.go("planning-dashboard")
    browser.press("Plan Again", "Late order")
    browser.done("get_plan")
    browser.press(f"Move {b} up")
    browser.press(f"Move {b} down")
    browser.press(f"Move {b} up")
    browser.act("preview", lambda: browser.press("Calculate Plan"))
    assert order() == [b, a]
    browser.field("What changed?", "Supply")
    browser.field("Explanation", "Synthetic test of the other buttons")
    draft, _ = browser.act("save_draft", lambda: browser.press("Save Draft"))
    step("exception list: Plan Again; Move Up, Move Down, Calculate Plan, Save Draft", plan=draft["name"])
    result, _ = browser.act("preview", lambda: browser.press("Change Plan"))
    assert order() == [b, a] and result["after"]["late_days"] == 0, "Figures of another order of work"
    browser.act("save_draft", lambda: browser.press("Save Draft"))
    browser.act("submit", lambda: browser.press("Submit for Approval"))
    back, _ = browser.act("withdraw", lambda: browser.press("Withdraw"))
    assert back["state"] == "Draft"
    browser.act("submit", lambda: browser.press("Submit for Approval"))
    step("Change Plan keeps the saved order and its figures; Submit, Withdraw, Submit again")
    browser.press("Back to Work Orders")
    browser.wait("frappe.get_route().length === 1", "Back")
    browser.go("production-control", "replan")
    browser.field("What changed?", "Forecast")
    browser.press("Open MM Planning")
    browser.wait("Boolean(document.querySelector('#page-demand-forecast-explorer')?.getClientRects().length)", "MM Planning")
    browser.go("production-control", "replan")
    browser.field("What changed?", "Forecast")
    browser.press("Open MTS Planning")
    browser.wait("Boolean(document.querySelector('#page-mts-inventory-planning')?.getClientRects().length)", "MTS Planning")
    step("Back to Work Orders; Open MM Planning; Open MTS Planning")

    browser.sign_in("manager")
    browser.go("planning-dashboard")
    card, _ = browser.act("take", lambda: browser.press("Take Over", "Material shortage"))
    assert [h["action"] for h in card["history"]].count("Taken") == 2
    step("Manager takes the problem over", history=[(h["user"], h["action"]) for h in card["history"]])
    browser.go("production-control", "replan", draft["name"])
    result, _ = browser.act("decide", lambda: (browser.press("Reject"), browser.modal("Not needed now", "Reject")))
    assert result["state"] == "Rejected"
    step("Reject with a reason", reason=result["decision_reason"])

    browser.sign_in("planner")
    browser.go("production-control", "replan")
    browser.press(f"Move {b} up")
    browser.act("preview", lambda: browser.press("Calculate Plan"))
    browser.field("What changed?", "Priority")
    browser.field("Explanation", "Synthetic test of the cancellation")
    browser.act("save_draft", lambda: browser.press("Save Draft"))
    sent, _ = browser.act("submit", lambda: browser.press("Submit for Approval"))
    browser.sign_in("manager")
    browser.go("production-control", "replan", sent["name"])
    browser.act("decide", lambda: (browser.press("Approve"), browser.modal("", "Approve")))
    result, _ = browser.act("cancel", lambda: (browser.press("Cancel Plan"), browser.modal("Customer agreed to wait", "Cancel Plan")))
    assert result["state"] == "Cancelled"
    changed = [k for k, v in native_step("state").items() if v != before[k]]
    assert not changed, changed
    step("Approve without a note, then Cancel Plan with a reason; no native record changed", native_records_changed=changed)

    native_step("other-problems")
    browser.go("planning-dashboard")
    text = browser.text()
    assert "9 hours planned on" in text and "ordered 450 Nos, planned 400 Nos" in text and "Data needs review" in text, "Problem text"
    browser.act("capacity_by_day", lambda: browser.press("View Workload", "Overload"))
    assert route()[1] == "day" and "Overloaded" in browser.text(), route()
    browser.screenshot("overload-workload.png")
    step("View Workload opens the day of the overload", route=route())
    browser.go("planning-dashboard")
    browser.press("Open Sales Order", "Demand differs from plan")
    browser.wait(f"window.cur_frm?.docname === {json.dumps(d['sales_a'])}", "Sales Order")
    step("Open Sales Order")
    return sent["name"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="Directory for the report and the screenshots")
    parser.add_argument("--other-buttons", action="store_true", help="Press the buttons that the main story does not use")
    options = parser.parse_args()
    f005.base.OUTPUT = options.output / "screenshots"
    f005.base.OUTPUT.mkdir(parents=True, exist_ok=True)
    steps, outcome = [], {"site": "led-f006-demo.localhost", "synthetic_data": True, "browser": "Chromium headless shell", "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    with tempfile.TemporaryDirectory(prefix="f006-browser-", ignore_cleanup_errors=True) as profile:
        process = subprocess.Popen(["/usr/bin/chromium-headless-shell", "--no-sandbox", "--disable-dev-shm-usage", "--remote-debugging-port=0",
            f"--user-data-dir={profile}", "--disable-background-networking", "--no-first-run", "--window-size=1440,1100", "about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        try:
            for _ in range(70):
                try:
                    port = int((Path(profile) / "DevToolsActivePort").read_text().splitlines()[0])
                    target = next(t["webSocketDebuggerUrl"] for t in requests.get(f"http://127.0.0.1:{port}/json/list", timeout=1).json() if t["type"] == "page")
                    break
                except (FileNotFoundError, IndexError, requests.RequestException, StopIteration, ValueError):
                    time.sleep(.14)
            else:
                raise RuntimeError("Chromium did not open its debugging port")
            with connect(target, max_size=32 * 1024 * 1024, open_timeout=8) as socket:
                browser = Browser(socket)
                browser.call("Page.enable")
                try:
                    outcome["plan"] = (run_other_buttons if options.other_buttons else run)(browser, steps)
                    outcome["result"] = "passed"
                except Exception as error:
                    outcome.update({"result": "failed", "error": f"{type(error).__name__}: {error}"[:900]})
                    with suppress(Exception):
                        outcome.update({"page": browser.evaluate("(document.body.innerText || '').slice(0, 3000)"), "console_errors": browser.evaluate("window.__errors || []"),
                                        "requests": browser.evaluate("(window.__calls || []).map(({method, ms, error}) => ({method, ms, error}))")})
                        browser.screenshot("failed.png")
        finally:
            if process.poll() is None:
                with suppress(ProcessLookupError):
                    os.killpg(process.pid, signal.SIGTERM)
                process.wait(timeout=8)
            outcome["steps"] = steps
            (options.output / "browser-journey.json").write_text(json.dumps(outcome, indent=2, ensure_ascii=False, default=str) + "\n")
    print(outcome["result"], outcome.get("error", ""), json.dumps(outcome.get("console_errors", "")), outcome.get("page", "")[:1500])
    if outcome["result"] != "passed":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
