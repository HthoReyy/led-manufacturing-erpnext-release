"""Rehearse demo steps 4, 11 and 12 on the ERPNext forms, with real mouse clicks, as the role that owns each step.

Restore the opening snapshot and start ../browser/serve-isolated.py first. Usage: forms.py --output DIRECTORY
An automated click is not a person's hand: it proves that the buttons and rights exist and what they produce.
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
_spec = importlib.util.spec_from_file_location("replay", HERE.parent / "browser/browser-replay.py")
replay = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(replay)

MODAL = "[...document.querySelectorAll('.modal.show')].filter(x => x.getClientRects().length).pop()"


def facts(command):
    answer = subprocess.run([sys.executable, "-W", "ignore", "-B", str(HERE / "facts.py"), command], capture_output=True, text=True)
    assert answer.returncode == 0, f"{command}: {answer.stderr[-600:]}"
    return json.loads(answer.stdout.strip().splitlines()[-1])


class Desk:
    def __init__(self, browser, output, log):
        self.b, self.output, self.log, self.shots = browser, output, log, 0

    def shot(self, name):
        self.shots += 1
        time.sleep(.5)
        self.b.screenshot(f"{self.shots:02d}-{name}.png")

    def messages(self):
        return self.b.evaluate("[...document.querySelectorAll('.modal.show .msgprint, .desk-alert .alert-message')].map(x => x.innerText.trim()).filter(Boolean)")

    def dismiss(self):
        """Close any ERPNext message popup as a person would, and record who saw it and where."""
        popup = "[...document.querySelectorAll('.modal.show')].find(x => x.querySelector('.msgprint'))"
        for _ in range(4):
            if not self.b.evaluate(f"Boolean({popup})"):
                return
            seen = self.b.evaluate(f"({{user: frappe.session.user, page: frappe.get_route().slice(0, 2).join('/'), text: {popup}.querySelector('.msgprint').innerText.trim()}})")
            self.log["popups"].append(seen)
            self.b.click(f"{popup}.querySelector('.btn-modal-close')", "Close message")
            time.sleep(1)

    def button(self, label):
        """A visible, enabled button or menu entry of the page, by its exact text."""
        return (f"[...document.querySelectorAll('.page-container button, .page-container a.btn, .page-container .dropdown-item')]"
                f".filter(x => x.getClientRects().length && !x.disabled).find(x => x.innerText.trim() === {json.dumps(label)})")

    def press(self, label, menu=None):
        self.dismiss()
        if menu:
            self.b.click(self.button(menu), menu)
            time.sleep(.6)
        entry = (f"[...document.querySelectorAll('[role=menuitem], .dropdown-item, [role=menu] a, [role=menu] button')]"
                 f".filter(x => x.getClientRects().length).find(x => x.innerText.trim() === {json.dumps(label)})")
        self.b.click(entry if menu else self.button(label), label)
        time.sleep(1.2)

    def confirm(self, label=None):
        """The main button of the open dialog."""
        self.b.wait(f"Boolean({MODAL})", "Dialog")
        time.sleep(.8)
        find = (f"[...{MODAL}.querySelectorAll('button')].filter(x => x.getClientRects().length).find(x => x.innerText.trim() === {json.dumps(label)})"
                if label else f"[...{MODAL}.querySelectorAll('.modal-footer button')].filter(x => x.getClientRects().length && x.innerText.trim()).pop()")
        self.log["notes"].append("Dialog: " + self.b.evaluate(MODAL + ".innerText.replace(/\\s+/g, ' ').slice(0, 160)"))
        self.b.click(find, label or "Dialog button")
        time.sleep(1.5)

    def submit(self):
        self.press("Submit")
        self.confirm("Yes")
        self.b.wait("cur_frm.doc.docstatus === 1", "Submitted")
        time.sleep(1.5)
        return self.b.evaluate("cur_frm.doc.name")

    def type_into(self, element, value):
        self.b.click(element, "Field")
        time.sleep(.5)
        self.b.evaluate(f"(() => {{ const el = document.activeElement; el.select && el.select(); }})()")
        self.b.call("Input.insertText", {"text": value})
        for event in ("keyDown", "keyUp"):
            self.b.call("Input.dispatchKeyEvent", {"type": event, "key": "Tab", "code": "Tab", "windowsVirtualKeyCode": 9})
        time.sleep(.8)

    def update_items(self, doctype, name, fieldname, value):
        """Move the date of every row that still waits for delivery, in ERPNext's own "Update Items" dialog."""
        self.b.form(doctype, name)
        waiting = self.b.evaluate("cur_frm.doc.items.map((r, i) => [i, (r.received_qty ?? r.delivered_qty ?? 0) < r.qty]).filter(x => x[1]).map(x => x[0])")
        self.press("Update Items")
        for index in waiting:
            cell = f"{MODAL}.querySelectorAll('.grid-body .rows .grid-row')[{index}].querySelector('[data-fieldname={fieldname}]')"
            self.b.wait(f"Boolean({MODAL}?.querySelectorAll('.grid-body .rows .grid-row')[{index}])", "Item row")
            time.sleep(.8)
            self.b.click(cell, "Date cell")
            field = f"{MODAL}.querySelectorAll('.grid-body .rows .grid-row')[{index}].querySelector('input[data-fieldname={fieldname}]')"
            self.b.wait(f"Boolean({field})", "Date field")
            self.type_into(field, value.strftime("%d-%m-%Y"))
        self.shot(f"update-items-{doctype.split()[0].lower()}")
        self.confirm("Update")
        self.b.wait(f"!{MODAL}", "Dialog closed")
        time.sleep(1.5)
        moved = self.b.evaluate(f"cur_frm.doc.items.map(r => r.{fieldname})")
        assert all(moved[index] == value.isoformat() for index in waiting), moved

    def job_card(self, name, qty, start, end):
        """Start Job needs an Employee, which the shop floor role cannot read, so the row is typed into Time Logs."""
        self.b.sign_in("shopfloor")
        self.b.form("Job Card", name)
        time.sleep(2)
        self.press("Time logs")
        grid = "cur_frm.fields_dict.time_logs.$wrapper[0]"
        self.dismiss()
        self.b.click(f"{grid}.querySelector('.grid-add-row')", "Add row")
        time.sleep(1.5)
        for fieldname, value in (("from_time", start), ("to_time", end), ("completed_qty", str(qty))):
            self.dismiss()
            self.b.click(f"{grid}.querySelector('.grid-body .grid-row [data-fieldname={fieldname}]')", fieldname)
            field = f"{grid}.querySelector('.grid-body input[data-fieldname={fieldname}]')"
            self.b.wait(f"Boolean({field})", fieldname)
            self.type_into(field, value)
        self.shot("job-card-time-log")
        self.press("Save")
        self.b.wait("!cur_frm.is_dirty()", "Time log saved")
        self.log["notes"].append(f"{name} saved by shop floor: " + self.b.evaluate(
            "JSON.stringify(cur_frm.doc.time_logs.map(r => [r.from_time, r.to_time, r.time_in_mins, r.completed_qty]))"))
        self.b.sign_in("manager")
        self.b.form("Job Card", name)
        time.sleep(2)
        self.submit()


def saved_form(desk, doctype, stage):
    """The new native form that ERPNext opened; save it when it is not saved yet."""
    desk.b.wait(f"frappe.get_route()[0] === 'Form' && frappe.get_route()[1] === {json.dumps(doctype)} && cur_frm.doctype === {json.dumps(doctype)}", stage)
    time.sleep(2)
    if desk.b.evaluate("cur_frm.is_new()"):
        desk.press("Save")
        desk.b.wait("!cur_frm.is_new()", "Saved")


def delay(desk, d):
    """Step 4: the supplier is late, and the second customer needs an earlier date."""
    today = date.fromisoformat(d["date"])
    desk.b.sign_in("purchasing")
    desk.update_items("Purchase Order", d["purchase_order"], "schedule_date", today + timedelta(days=9))
    desk.b.sign_in("sales")
    desk.update_items("Sales Order", d["sales_b"], "delivery_date", today + timedelta(days=4))


def produce(desk, d):
    """Step 11: material transfer, three Job Cards, 100 of 320 finished."""
    b, log, today = desk.b, desk.log, date.fromisoformat(d["date"])
    b.sign_in("warehouse")
    b.form("Work Order", d["B"])
    desk.press("Start")
    desk.confirm()
    saved_form(desk, "Stock Entry", "Transfer form")
    desk.submit()
    desk.shot("transfer-submitted")

    b.sign_in("shopfloor")
    b.open_desk()
    cards = b.evaluate(f"frappe.db.get_list('Job Card', {{filters: {{work_order: {json.dumps(d['B'])}, docstatus: 0}}, order_by: 'sequence_id asc', limit: 20}}).then(r => r.map(x => x.name))")
    log["notes"].append(f"Job Cards of B: {cards}")
    worked = (today - timedelta(days=1)).strftime("%d-%m-%Y")
    for name, (start, end) in zip(cards, (("11:00", "11:30"), ("11:35", "12:05"), ("12:10", "12:40")), strict=True):
        desk.job_card(name, 320, f"{worked} {start}:00", f"{worked} {end}:00")

    b.sign_in("warehouse")
    b.form("Work Order", d["B"])
    desk.press("Finish")
    b.wait(f"Boolean({MODAL})", "Finish dialog")
    time.sleep(1)
    desk.type_into(f"{MODAL}.querySelector('input[data-fieldname=qty]')", "100")
    desk.confirm()
    saved_form(desk, "Stock Entry", "Manufacture form")
    desk.submit()


def receive(desk, d):
    """Step 12: the rest of the Purchase Order arrives."""
    desk.b.sign_in("warehouse")
    desk.b.form("Purchase Order", d["purchase_order"])
    desk.press("Purchase Receipt", menu="Create")
    saved_form(desk, "Purchase Receipt", "Receipt form")
    return desk.submit()


def run(desk, d):
    b, log = desk.b, desk.log

    def step(name):
        desk.dismiss()
        figures = facts("record")
        log["steps"].append({"step": name, "facts": figures, "messages": desk.messages(), "console_errors": b.evaluate("window.__errors || []")})
        desk.shot(name)
        print("OK", name, flush=True)

    delay(desk, d)
    step("step4")
    log["replan"] = facts("replan")
    produce(desk, d)
    step("step11")
    receive(desk, d)
    step("step12")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    options = parser.parse_args()
    shots = options.output / "screenshots"
    shots.mkdir(parents=True, exist_ok=True)
    replay.f005.base.OUTPUT = shots
    d = json.loads((replay.RUNTIME / "demo.json").read_text())
    log = {"result": "failed", "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "notes": [], "popups": [], "steps": []}
    with tempfile.TemporaryDirectory(prefix="f006-forms-", ignore_cleanup_errors=True) as profile:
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
                desk = Desk(browser, shots, log)
                try:
                    run(desk, d)
                    log["result"] = "passed"
                except Exception as error:
                    log["error"] = f"{type(error).__name__}: {error}"[:600]
                    with suppress(Exception):
                        log["messages"], log["route"] = desk.messages(), browser.evaluate("frappe.get_route()")
                        log["buttons"] = browser.evaluate("[...document.querySelectorAll('.page-container button, .modal.show button')].filter(x => x.getClientRects().length).map(x => x.innerText.trim()).filter(Boolean)")
                        browser.screenshot("failed.png")
        finally:
            if process.poll() is None:
                with suppress(ProcessLookupError):
                    os.killpg(process.pid, signal.SIGTERM)
                process.wait(timeout=8)
            (options.output / "forms-rehearsal.json").write_text(json.dumps(log, indent=2, ensure_ascii=False, default=str) + "\n")
    print(log["result"], log.get("error", ""), log.get("messages", ""), log.get("route", ""), log.get("buttons", ""))
    raise SystemExit(log["result"] != "passed")


if __name__ == "__main__":
    main()
