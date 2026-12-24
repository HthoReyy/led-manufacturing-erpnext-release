"""The integrated journey 001 -> 008 in the browser: every user signs in and presses the real buttons.

Restore the integrated opening snapshot and start serve-isolated.py first.
Usage: integrated-journey.py --output DIRECTORY [--from STAGE] [--until STAGE]
Stages: plan, propose, release, buy, produce, orders, follow, trace. The Feature 003 release is enabled only inside stage "release",
with the profile that `integrated_journey_site certify` qualified for this exact source.
"""
import argparse
from contextlib import suppress
from datetime import date, timedelta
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
_spec = importlib.util.spec_from_file_location("forms", HERE.parent / "rehearsal/forms.py")
forms = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(forms)
replay = forms.replay
DEMO = replay.RUNTIME / "demo.json"
SINK, STORES, FG = "RM-ALUMINUM-HEAT-SINK", "Demo Stores - LMD", "Demo Finished - LMD"
SUPPLIER, RIVAL = "Saigon Industrial Materials Co., Ltd.", "Demo Metal Works (synthetic)"
STAGES = ("plan", "propose", "release", "buy", "produce", "orders", "follow", "trace")
MODAL = forms.MODAL


def phase(name):
    """One phase of the API driver, in its own process: the release switch and the final reconciliation."""
    answer = subprocess.run([sys.executable, "-W", "ignore", "-B", "-m", "led_planning.tests.integrated_journey_site", name], capture_output=True, text=True)
    assert answer.returncode == 0 and '"failed": 0' in answer.stdout, f"{name}: {answer.stdout[-600:]} {answer.stderr[-600:]}"


class Journey:
    def __init__(self, browser, output, steps):
        self.b, self.output, self.steps, self.shots = browser, output, steps, 0
        self.desk = forms.Desk(browser, output, {"notes": [], "popups": [], "steps": []})

    @property
    def d(self):
        return json.loads(DEMO.read_text())

    def remember(self, **values):
        DEMO.write_text(json.dumps({**self.d, **values}, indent=1))

    def step(self, name, picture=None, **facts):
        if picture:
            self.shots += 1
            time.sleep(.5)
            facts["picture"] = f"{self.shots:02d}-{picture}.png"
            self.b.screenshot(facts["picture"])
        facts["console_errors"] = self.b.evaluate("window.__errors || []")
        self.steps.append({"step": name, **facts})
        print("OK", name, json.dumps(facts, ensure_ascii=False, default=str)[:300], flush=True)

    def timed(self, action, ready, stage, limit=240):
        begin = time.monotonic()
        action()
        self.b.wait(ready, stage, limit)
        return round(time.monotonic() - begin, 2)

    def says(self, *texts):
        page = self.b.evaluate("document.body.innerText")
        for text in texts:
            assert text in page, f"Not displayed: {text}"

    def control(self, fieldname):
        return f"[...document.querySelectorAll('.page-container [data-fieldname={fieldname}]')].find(x => x.getClientRects().length)"

    def choose(self, fieldname, wanted):
        """Tick exactly these values in a multi-select list."""
        button = f"{self.control(fieldname)}.querySelector('.form-control')"
        self.b.click(button, fieldname)
        option = f"[...{self.control(fieldname)}.querySelectorAll('.selectable-item')]"
        self.b.wait(f"{option}.length > 0", "Options")
        for _ in range(12):
            state = self.b.evaluate(f"{option}.map(x => [decodeURIComponent(x.dataset.value), x.classList.contains('selected')])")
            wrong = next((v for v, on in state if on != (v in wanted)), None)
            if wrong is None:
                break
            self.b.click(f"{option}.find(x => decodeURIComponent(x.dataset.value) === {json.dumps(wrong)})", wrong)
            time.sleep(.4)
        self.b.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Escape", "code": "Escape", "windowsVirtualKeyCode": 27})
        self.b.click("[...document.querySelectorAll('.page-container h3, .page-container summary, .page-title')].find(x => x.getClientRects().length && x.closest('.page-head'))", "Page title")
        time.sleep(.5)

    def tick(self, label):
        self.b.click(f"[...document.querySelectorAll('input[type=checkbox]')].filter(x => x.getClientRects().length).find(x => x.getAttribute('aria-label') === {json.dumps(label)})", label)

    # Stages ---------------------------------------------------------------------

    def plan(self):
        b, d, today = self.b, self.d, date.fromisoformat(self.d["date"])
        b.sign_in("planner")
        seconds = self.timed(lambda: b.form("LED Forecast Version", d["forecast"]), "cur_frm.doc.status === 'Approved'", "Approved forecast")
        self.step("1 approved Forecast Version", "approved-forecast", open_seconds=seconds, forecast=d["forecast"])
        self.desk.press("MM Planning", menu="Open in planning")
        self.desk.dismiss()
        shown = f"{self.control('version')}?.querySelector('input')?.value === {json.dumps(d['forecast'])} && Boolean({self.control('purchase_warehouse')}.querySelector('input').value)"
        seconds = self.timed(lambda: None, shown, "Linked forecast")
        self.choose("warehouses", {FG, STORES, "Stores - LMD"})
        self.desk.type_into(f"{self.control('purchase_warehouse')}.querySelector('input')", STORES)
        self.desk.type_into(f"{self.control('to_date')}.querySelector('input')", (today + timedelta(days=12)).strftime("%d-%m-%Y"))
        self.step("2 planning filters", "planning-filters", open_seconds=seconds)
        seconds = self.timed(lambda: b.button("Calculate Material Plan"), "document.body.innerText.includes('Material plan preview')", "Plan")
        self.says(SINK, "Purchase Recommendations")
        self.step("3 material plan calculated", "material-plan", seconds=seconds)
        seconds = self.timed(lambda: b.press("Save Material Plan"), "document.body.innerText.includes('Saved material plan')", "Saved plan")
        self.says("Operational release is unavailable on this site. No purchase request can be created.")
        assert not b.has("Create Purchase Request"), "A request can be created before the release"
        self.step("4 material plan saved, no request possible yet", "saved-plan", seconds=seconds)
        self.desk.press("View MRP Run")
        b.wait("cur_frm?.doctype === 'LED MRP Run' && !cur_frm.is_new()", "MRP Run")
        self.remember(run=b.evaluate("cur_frm.docname"))

    def propose(self):
        b, d = self.b, self.d
        page = "document.querySelector('#page-procurement-payment-planning')?.innerText || ''"
        b.sign_in("planner")
        seconds = self.timed(lambda: b.evaluate(f"void frappe.set_route('procurement-payment-planning', {json.dumps(d['run'])}); true"),
                             f"({page}).includes('Hand over to Purchasing')", "Requirements")
        self.tick(f"Select {SINK}")
        time.sleep(.5)
        if b.evaluate(f"Boolean(document.querySelector('[aria-label=\"Use {d['forecast']} for this purchase\"]'))"):
            self.tick(f"Use {d['forecast']} for this purchase")
        self.step("5 purchase requirement", "purchase-requirement", open_seconds=seconds)
        seconds = self.timed(lambda: b.press("Hand over to Purchasing"), f"/LED-PP-\\d+ · /.test({page})", "Proposal")
        name = b.evaluate(f"/LED-PP-\\d+/.exec([...document.querySelectorAll('h3')].find(x => x.getClientRects().length && /LED-PP-/.test(x.innerText)).innerText)[0]")
        self.remember(proposal=name)
        self.step("6 handed over to Purchasing", seconds=seconds, proposal=name)

        opened = f"({page}).includes({json.dumps(name + ' · ')}) && !({page}).includes('Loading')"
        b.sign_in("purchasing")
        self.timed(lambda: b.evaluate(f"void frappe.set_route('procurement-payment-planning', {json.dumps(name)}); true"), opened, "Proposal")
        suppliers = "[...document.querySelectorAll('input[aria-label=Supplier]')].filter(x => x.getClientRects().length).map(x => x.value)"
        b.wait(f"{suppliers}.length >= 2", "Suppliers")
        found = b.evaluate(suppliers)
        assert {SUPPLIER, RIVAL} <= set(found), found
        seconds = self.timed(lambda: b.press("Compare"), f"({page}).includes('Five checks')", "Comparison")
        key = b.evaluate(f"[...[...document.querySelectorAll('[aria-label=\"Selected supplier\"]')].find(x => x.getClientRects().length).options].find(x => x.text === {json.dumps(SUPPLIER)}).value")
        b.field("Selected supplier", key)
        b.field("Reason", "On time for both customer orders")
        self.step("7 Purchasing compares two suppliers", "supplier-comparison", seconds=seconds, suppliers=found)
        self.timed(lambda: b.press("Save comparison"), f"({page}).includes('Submit for approval')", "Saved")
        time.sleep(1)
        self.timed(lambda: b.press("Submit for approval"), f"({page}).includes('Pending Approval')", "Submitted")
        self.step("8 submitted for approval", "proposal-submitted")

        b.sign_in("manager")
        self.timed(lambda: b.evaluate(f"void frappe.set_route('procurement-payment-planning', {json.dumps(name)}); true"), opened, "Proposal")
        b.field("Comment", "Agreed")
        seconds = self.timed(lambda: b.press("Approve"), f"({page}).includes('Approved as a purchasing decision. Nothing has been ordered.')", "Approved")
        self.step("9 Manager approves; nothing is ordered", "proposal-approved", seconds=seconds)

    def select_rows(self, rows):
        for label in rows:
            self.tick(label)

    def switched(self, on):
        """A running web server keeps the site configuration for up to a minute; wait for its own answer."""
        ask = "frappe.xcall('led_planning.api.get_release_status', {company: 'LED Manufacturing Demo'}, 'GET').then(r => r.available === %s)" % json.dumps(on)
        begin = time.monotonic()
        while not self.b.evaluate(ask):
            assert time.monotonic() - begin < 120, f"The web server did not notice: {on}"
            time.sleep(2)
        return round(time.monotonic() - begin, 1)

    def release(self):
        b, d = self.b, self.d
        boxes = "[...document.querySelectorAll('input[type=checkbox][aria-label^=\"Select RM-\"]')].filter(x => x.getClientRects().length).map(x => x.getAttribute('aria-label'))"
        try:
            b.sign_in("manager")
            b.form("LED MRP Run", d["run"])
            b.wait("document.body.innerText.includes('Operational release is unavailable on this site')", "Release is off")
            assert not b.has("Use for operational release"), "The release can be used while it is off"
            self.step("10 the release is off: no button", "release-off")
            phase("enable")
            b.sign_in("manager")
            waited = self.switched(True)
            b.form("LED MRP Run", d["run"])
            self.desk.b.wait(f"Boolean({self.desk.button('Use for operational release')})", "Release button", 90)
            seconds = self.timed(lambda: self.desk.press("Use for operational release"), "/Operational release revision \\d+/.test(document.body.innerText)", "Activated")
            self.step("11 Manager selects the plan for operational release", "release-activated", seconds=seconds, web_server_noticed_after_seconds=waited)
            rows = b.evaluate(boxes)
            assert len(set(rows)) == 6, rows
            self.select_rows(rows)
            seconds = self.timed(lambda: b.press("Approve Selected"), f"Object.values(JSON.parse(cur_frm.doc.review_json || '{{}}')).filter(x => x.status === 'Approved' && x.release_revision).length === 6", "Reviewed")
            self.step("12 Manager reviews the six rows", "release-reviewed", seconds=seconds, rows=rows)
            b.sign_in("planner")
            b.form("LED MRP Run", d["run"])
            b.wait(f"{boxes}.length === 6", "Rows")
            self.select_rows(rows)
            drafts = "Object.values(JSON.parse(cur_frm.doc.review_json || '{}')).map(x => x.draft).filter(Boolean)"
            seconds = self.timed(lambda: b.press("Create Purchase Request"), f"{drafts}.length === 6", "Requests")
            made = sorted(b.evaluate(drafts))
            self.remember(requests=made, indexes=sorted(int(k) for k in b.evaluate("Object.keys(JSON.parse(cur_frm.doc.review_json))")))
            self.step("13 Planner creates the purchase requests", "requests-created", seconds=seconds, requests=made)
        finally:
            phase("disable")
        self.step("14 the release is off again, answered by the web server", web_server_noticed_after_seconds=self.switched(False))

    def buy(self):
        b, d, desk = self.b, self.d, self.desk
        b.sign_in("planner")
        for name in d["requests"]:
            b.form("Material Request", name)
            desk.submit()
        self.step("15 Planner submits the six Material Requests", "material-request")

        b.sign_in("purchasing")
        b.form("Material Request", d["requests"][0])
        desk.press("Purchase Order", menu="Create")
        b.wait("cur_frm?.doctype === 'Purchase Order' && cur_frm.is_new() && cur_frm.doc.items.length > 0", "New Purchase Order")
        time.sleep(2)
        desk.press("Material Request", menu="Get Items From")
        b.wait(f"Boolean({MODAL}?.querySelector('.results input[type=checkbox]'))", "Requests to add")
        time.sleep(1)
        for name in d["requests"][1:]:
            b.click(f"{MODAL}.querySelector('[data-item-name={json.dumps(name)}] input[type=checkbox]')", name)
            time.sleep(.2)
        desk.shot("requests-into-one-order")
        desk.confirm("Get Items")
        b.wait("cur_frm.doc.items.length === 6", "Six order rows")
        time.sleep(1.5)
        desk.dismiss()
        desk.type_into("cur_frm.fields_dict.supplier.$wrapper[0].querySelector('input')", SUPPLIER)
        b.wait("cur_frm.doc.supplier && cur_frm.doc.currency", "Supplier")
        time.sleep(2)
        desk.dismiss()
        # Six equal rows: price and date of the approved supplier are set through the form's own model, not typed row by row.
        arrival = (date.fromisoformat(d["date"]) + timedelta(days=3)).isoformat()
        b.evaluate(f"""(async () => {{
            await cur_frm.set_value('schedule_date', {json.dumps(arrival)});
            for (const row of cur_frm.doc.items) await frappe.model.set_value(row.doctype, row.name, {{schedule_date: {json.dumps(arrival)}, rate: 38000}});
            if (!(cur_frm.doc.taxes || []).length) Object.assign(cur_frm.add_child('taxes'), {{charge_type: 'On Net Total', account_head: 'VAT - LMD', description: 'VAT 10%', rate: 10, category: 'Total', add_deduct_tax: 'Add'}});
            cur_frm.refresh_field('items'); cur_frm.refresh_field('taxes'); return true;
        }})()""")
        desk.press("Save")
        b.wait("!cur_frm.is_new()", "Order saved")
        order = desk.submit()
        self.remember(purchase_order=order)
        rows = b.evaluate("cur_frm.doc.items.map(r => [r.material_request, r.qty, r.rate])")
        assert sorted(r[0] for r in rows) == sorted(d["requests"]) and sum(r[1] for r in rows) == d["need"], rows
        self.step("16 one Purchase Order from the six requests", "purchase-order", order=order, total=b.evaluate("cur_frm.doc.grand_total"))

        b.sign_in("warehouse")
        b.form("Purchase Order", order)
        desk.press("Purchase Receipt", menu="Create")
        b.wait("cur_frm?.doctype === 'Purchase Receipt' && cur_frm.doc.items.length === 6", "New receipt")
        time.sleep(2)
        desk.dismiss()
        self.b.evaluate("""(async () => { let left = 500;
            for (const row of cur_frm.doc.items) { const take = Math.min(row.qty, left); left -= take; if (take !== row.qty) await frappe.model.set_value(row.doctype, row.name, 'qty', take); }
            return true; })()""")
        time.sleep(1.5)
        forms.saved_form(desk, "Purchase Receipt", "Receipt form")
        receipt = desk.submit()
        self.remember(first_receipt=receipt)
        assert b.evaluate("cur_frm.doc.items.reduce((s, r) => s + r.qty, 0)") == 500
        self.step("17 partial receipt of 500 of 776", "partial-receipt", receipt=receipt)

    def produce(self):
        b, d, desk = self.b, self.d, self.desk
        today = date.fromisoformat(d["date"])
        at = lambda days, clock: f"{today + timedelta(days=days)} {clock}"  # noqa: E731
        b.sign_in("planner")
        b.evaluate("void frappe.new_doc('Production Plan'); true")
        b.wait("cur_frm?.doctype === 'Production Plan' && cur_frm.is_new()", "New Production Plan")
        time.sleep(2)
        # The two orders and the planned dates are set through the form's own model; the buttons are real clicks.
        b.evaluate(f"""(async () => {{
            await cur_frm.set_value({{company: 'LED Manufacturing Demo', get_items_from: 'Sales Order', for_warehouse: {json.dumps(STORES)}}});
            cur_frm.clear_table('sales_orders');
            for (const name of {json.dumps([d['sales_a'], d['sales_b']])}) {{
                const row = cur_frm.add_child('sales_orders');
                await frappe.model.set_value(row.doctype, row.name, 'sales_order', name);
            }}
            cur_frm.refresh_field('sales_orders'); return true; }})()""")
        desk.press("Get Finished Goods")
        b.wait("(cur_frm.doc.po_items || []).length === 2 && cur_frm.doc.po_items.every(r => r.item_code)", "Two finished goods")
        desk.dismiss()
        starts = {d["sales_a"]: at(3, "08:00:00"), d["sales_b"]: at(5, "08:00:00")}
        b.evaluate(f"""(async () => {{ const starts = {json.dumps(starts)};
            for (const row of cur_frm.doc.po_items) await frappe.model.set_value(row.doctype, row.name, {{planned_start_date: starts[row.sales_order], include_exploded_items: 0, warehouse: {json.dumps(FG)}}});
            return true; }})()""")
        desk.press("Save")
        b.wait("!cur_frm.is_new()", "Plan saved")
        plan = desk.submit()
        self.remember(plan=plan)
        self.step("18 Planner: Production Plan of the two Sales Orders", "production-plan", plan=plan)

    def orders(self):
        b, d, desk = self.b, self.d, self.desk
        today, plan = date.fromisoformat(d["date"]), d["plan"]
        at = lambda days, clock: f"{today + timedelta(days=days)} {clock}"  # noqa: E731
        b.sign_in("manager")
        b.form("Production Plan", plan)
        desk.press("Work Order / Subcontract PO", menu="Create")
        drafts = f"frappe.db.get_list('Work Order', {{filters: {{production_plan: {json.dumps(plan)}}}, fields: ['name', 'sales_order']}})"
        b.wait(f"{drafts}.then(r => r.length === 2)", "Two Work Orders")
        desk.dismiss()
        made = {row["sales_order"]: row["name"] for row in b.evaluate(drafts)}
        for key, order, start, end in (("A", d["sales_a"], 3, "18:00:00"), ("B", d["sales_b"], 5, "17:00:00")):
            name = made[order]
            b.form("Work Order", name)
            b.evaluate(f"""(async () => {{
                await cur_frm.set_value({{source_warehouse: {json.dumps(STORES)}, wip_warehouse: 'Demo WIP - LMD', fg_warehouse: {json.dumps(FG)}, planned_start_date: {json.dumps(at(start, "08:00:00"))}}});
                for (const row of cur_frm.doc.required_items) await frappe.model.set_value(row.doctype, row.name, 'source_warehouse', {json.dumps(STORES)});
                return true; }})()""")
            time.sleep(1)
            if b.evaluate("cur_frm.is_dirty()"):
                desk.press("Save")
                b.wait("!cur_frm.is_dirty()", "Order saved")
            desk.submit()
            b.evaluate(f"cur_frm.set_value({{planned_start_date: {json.dumps(at(start, '08:00:00'))}, planned_end_date: {json.dumps(at(start, end))}}}).then(() => true)")
            desk.press("Update")
            b.wait(f"!cur_frm.is_dirty() && cur_frm.doc.planned_end_date.startsWith({json.dumps(at(start, '')[:10])})", "Dates updated")
            self.remember(**{key: name})
        d = self.d
        links = {key: b.native("Work Order", d[key]) for key in ("A", "B")}
        assert [links[k]["sales_order"] for k in ("A", "B")] == [d["sales_a"], d["sales_b"]]
        self.step("19 Manager: two native Work Orders", "work-orders", orders={k: d[k] for k in ("A", "B", "C")})

    def follow(self):
        actions = {"delay": forms.delay, "produce": forms.produce, "receive": forms.receive}
        replay.run(self.b, self.steps, perform=lambda name: actions[name](self.desk, self.d), opening=False, shown=self.shots)
        self.shots = max(int(p.name[:2]) for p in self.output.glob("[0-9][0-9]-*.png"))

    def trace(self):
        b, d = self.b, self.d
        b.sign_in("planner")
        b.go("production-control")
        b.press("Show All") if b.has("Show All") else None
        b.press("Materials", d["B"])
        b.wait(f"document.body.innerText.includes({json.dumps('Materials of ' + d['B'])})", "Materials")
        begin = time.monotonic()
        b.press("Planning Origin")
        b.wait(f"document.body.innerText.includes({json.dumps('Planning origin of ' + d['B'])})", "Origin")
        panel = b.evaluate(f"[...document.querySelectorAll('h4')].find(x => x.innerText.includes({json.dumps('Planning origin of ' + d['B'])})).parentElement.innerText")
        request = next(r for r in d["requests"] if r in panel)
        for name in (d["sales_b"], d["forecast"], d["run"], d["proposal"], d["purchase_order"], d["first_receipt"]):
            assert name in panel, f"{name}: {panel}"
        b.evaluate(f"[...document.querySelectorAll('h4')].find(x => x.innerText.includes({json.dumps('Planning origin of ' + d['B'])})).scrollIntoView({{block: 'center'}}); true")
        self.step("20 Planner follows order B back to its forecast plan and purchase", "planning-origin", seconds=round(time.monotonic() - begin, 2), request=request)
        phase("reconcile")
        self.step("21 identities and quantities reconciled in the native tables")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--from", dest="first", choices=STAGES, default=STAGES[0])
    parser.add_argument("--until", dest="last", choices=STAGES, default=STAGES[-1])
    options = parser.parse_args()
    shots = options.output / "screenshots"
    shots.mkdir(parents=True, exist_ok=True)
    replay.f005.base.OUTPUT = shots
    steps, log = [], {"result": "failed", "site": "led-f006-demo.localhost", "synthetic_data": True, "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    with tempfile.TemporaryDirectory(prefix="f008-browser-", ignore_cleanup_errors=True) as profile:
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
                browser = replay.Browser(socket)
                browser.call("Page.enable")
                journey = Journey(browser, shots, steps)
                try:
                    for name in STAGES[STAGES.index(options.first):STAGES.index(options.last) + 1]:
                        getattr(journey, name)()
                    log["result"] = "passed"
                except Exception as error:
                    log["error"] = f"{type(error).__name__}: {error}"[:900]
                    with suppress(Exception):
                        log["messages"], log["route"] = journey.desk.messages(), browser.evaluate("frappe.get_route()")
                        log["console_errors"] = browser.evaluate("window.__errors || []")
                        log["page"] = browser.evaluate("document.body.innerText.slice(0, 1500)")
                        browser.screenshot("failed.png")
                log.update(journey.desk.log | {"steps": steps})
        finally:
            if process.poll() is None:
                with suppress(ProcessLookupError):
                    os.killpg(process.pid, signal.SIGTERM)
                process.wait(timeout=8)
            (options.output / "integrated-browser-journey.json").write_text(json.dumps(log, indent=2, ensure_ascii=False, default=str) + "\n")
    print(log["result"], log.get("error", ""), log.get("messages", ""), log.get("route", ""), log.get("console_errors", ""), log.get("page", "")[:700])
    raise SystemExit(log["result"] != "passed")


if __name__ == "__main__":
    main()
