"""Browser exercise for the authorized Feature 004 disposable site."""
import argparse
import base64
import json
import os
import signal
import subprocess
import tempfile
import time
from datetime import date, timedelta
from pathlib import Path

import requests
from websockets.sync.client import connect

BASE = "http://127.0.0.1:18404"
RUNTIME = Path("/workspace/development/lmd-bench/verification/f004-runtime-20261218")
OUTPUT = Path(__file__).resolve().parent
PORT = 19404
COMPANY = "LED Manufacturing Demo"
ITEM = "LED-DOWNLIGHT-12W"
JOURNEY = []


class Browser:
    def __init__(self, websocket):
        self.socket = websocket
        self.sequence = 0

    def call(self, method, params=None):
        self.sequence += 1
        self.socket.send(json.dumps({"id": self.sequence, "method": method, "params": params or {}}))
        while True:
            message = json.loads(self.socket.recv(timeout=45))
            if message.get("id") == self.sequence:
                if "error" in message:
                    raise RuntimeError(f"{method}: {message['error']}")
                return message["result"]

    def evaluate(self, expression):
        result = self.call("Runtime.evaluate", {"expression": expression, "returnByValue": True, "awaitPromise": True})
        if "exceptionDetails" in result:
            raise RuntimeError(result["exceptionDetails"].get("exception", {}).get("description", "JavaScript failed"))
        return result["result"].get("value")

    def wait(self, expression, stage, limit=95):
        deadline = time.monotonic() + limit
        while time.monotonic() < deadline:
            try:
                value = self.evaluate(expression)
                if value:
                    return value
            except RuntimeError as exc:
                if "Cannot find context" not in str(exc):
                    raise
            time.sleep(0.16)
        raise TimeoutError(stage)

    def navigate(self, pathname):
        self.call("Page.navigate", {"url": BASE + pathname})
        expected = json.dumps(pathname)
        suffix = json.dumps(pathname.split("/")[-1])
        self.wait(f"document.readyState === 'complete' && (location.pathname === {expected} || "
                  f"(location.pathname.startsWith('/desk/') && location.pathname.endsWith('/' + {suffix})))", pathname)

    def button(self, label):
        target = json.dumps(label)
        select = f"""[...document.querySelectorAll("button, .dropdown-item, [role=button]")].find(el => el.getClientRects().length &&
            el.textContent.trim() === {target} && !el.disabled)"""
        self.wait(f"Boolean({select})", label)
        box = self.evaluate(f"""(el => {{
            el.scrollIntoView({{block:'center'}});
            el.focus();
            const r=el.getBoundingClientRect();
            return {{x:r.x+r.width/2,y:r.y+r.height/2}};
        }})({select})""")
        for event in ("mousePressed", "mouseReleased"):
            self.call("Input.dispatchMouseEvent", {**box, "type": event, "button": "left", "clickCount": 1})

    def screenshot(self, name):
        result = self.call("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": False})
        (OUTPUT / name).write_bytes(base64.b64decode(result["data"]))

    def sign_in(self, persona):
        self.call("Network.clearBrowserCookies")
        self.navigate("/login")
        private = json.loads((RUNTIME / "personas.json").read_text())[persona]
        params = json.dumps({"usr": private["email"], "pwd": private["password"]})
        logged_in = self.evaluate(f"""fetch('/api/method/login', {{
            method:'POST', headers:{{'Content-Type':'application/json'}}, body:JSON.stringify({params})
        }}).then(r => r.ok)""")
        if not logged_in:
            raise RuntimeError("Disposable persona login failed")

    def ready(self, route):
        self.wait(f"typeof frappe !== 'undefined' && frappe.get_route?.()[0] === {json.dumps(route)} && Boolean(window.ledPlanningUI)", route)

    def app_get(self, method, args):
        method = json.dumps(method)
        args = json.dumps(args)
        return self.evaluate(f"frappe.xcall({method}, {args}, 'GET').catch(() => null)")


def run(browser, screenshots_only):
    browser.sign_in("demand")
    browser.navigate("/app/forecast-evaluation")
    browser.ready("forecast-evaluation")
    demand = browser.app_get("led_planning.adapters.forecast_generation.history_summary", {"company": COMPANY, "items": [ITEM]})
    assert demand and demand["coverage_end"] and demand["business_date"], "Missing certified history availability"
    origin = date.fromisoformat(demand["coverage_end"])
    business = date.fromisoformat(demand["business_date"])
    requested_from = max(origin, business) + timedelta(days=1)
    # Forty consecutive requested days cross a month boundary and differ from the month presets.
    requested_to = requested_from + timedelta(days=39)
    scope = {"company": COMPANY, "items": [ITEM], "mode": "profile",
             "forecast_from": requested_from.isoformat(), "forecast_to": requested_to.isoformat(),
             "planning_date": origin.isoformat(), "date_from": "2026-06-15", "date_to": "2026-10-12"}
    browser.evaluate(f"window.ledPlanningUI.go('generate-forecast', {{company:{json.dumps(COMPANY)},items:[{json.dumps(ITEM)}]}}).then(() => true)")
    browser.ready("generate-forecast")
    browser.evaluate(f"window.ledPlanningUI.go('forecast-evaluation', {json.dumps(scope)}).then(() => true)")
    browser.ready("forecast-evaluation")
    browser.wait("document.querySelector('input[data-fieldname=target_days]')?.value === '40'", "Exact profile prefilled")
    browser.button("Run Evaluation")
    browser.wait("document.body.innerText.includes('Recommended model:')", "Evaluation recommendation")
    winner = browser.evaluate("Array.from(document.querySelectorAll('strong')).find(el => el.textContent.includes('Recommended model:'))?.textContent.trim()")
    browser.evaluate("Array.from(document.querySelectorAll('h3')).find(el => el.textContent === 'Historical comparison')?.scrollIntoView({block:'start'})")
    browser.wait("document.body.innerText.includes('Best among evaluated eligible models') && "
                 "(document.body.innerText.includes('Next eligible model:') || "
                 "document.body.innerText.includes('A ranking tie does not establish greater forecast accuracy.'))",
                 "Eligible-model score margin or ranking tie")
    browser.wait("[...document.styleSheets].some(s => s.href?.includes('led_planning.bundle.FEATURE02.css'))",
                 "LED Planning stylesheet")
    time.sleep(0.8)
    browser.screenshot("forecast-evaluation.png")
    JOURNEY.append({"step": "evaluate exact lead profile", "recommendation": winner, "target_days": 40, "gap_days": (requested_from-origin).days-1})
    browser.button("Review recommended model")
    browser.ready("generate-forecast")
    browser.wait("document.body.innerText.includes('Historical advice only') && document.body.innerText.includes('Requested period: 40 days')", "Recommendation handoff")
    browser.button("Generate Forecast")
    browser.wait("document.body.innerText.includes('Manual selection:') && document.body.innerText.includes('Compatible evaluation')", "Compatibility preview")
    browser.button("Use recommended model")
    browser.wait("document.body.innerText.includes('Recommended model selected:') && document.body.innerText.includes('Save Draft')", "Recommended preview")
    browser.evaluate("Array.from(document.querySelectorAll('h3')).find(el => el.textContent.includes(' to Jan'))?.scrollIntoView({block:'center'})")
    time.sleep(0.8)
    browser.screenshot("generate-forecast.png")
    coverage = (requested_to-origin).days
    assert browser.evaluate(f"document.body.innerText.includes('Full coverage: {coverage} days')")
    JOURNEY.append({"step": "explicit recommendation and preview", "from": str(requested_from), "to": str(requested_to),
                    "requested_days": 40, "coverage_days": coverage, "forecast_origin": str(origin)})
    if screenshots_only:
        return
    browser.button("Save Draft")
    version = browser.wait("frappe.get_route?.()[1] === 'LED Forecast Version' && cur_frm?.doc?.status === 'Draft' && cur_frm.doc.name", "Saved draft")
    version_path = browser.evaluate("location.pathname")
    JOURNEY.append({"step": "save draft", "version": version, "status": "Draft"})
    print("Saved Draft", version, flush=True)
    browser.sign_in("manager")
    browser.navigate(version_path)
    browser.wait("typeof cur_frm !== 'undefined' && cur_frm?.doc?.status === 'Draft'", "Manager reads draft")
    browser.button("Approve")
    browser.button("Yes")
    browser.wait("cur_frm?.doc?.status === 'Approved'", "Manager approval")
    browser.screenshot("forecast-version-approved.png")
    JOURNEY.append({"step": "manager approval", "version": version, "status": "Approved"})
    open_material_plan(browser, version)


def open_material_plan(browser, version):
    browser.sign_in("production")
    browser.navigate("/app/led-forecast-version/" + version)
    browser.wait("typeof cur_frm !== 'undefined' && cur_frm?.doc?.status === 'Approved'",
                 "Production planner reads approved version")
    browser.button("Open in planning")
    browser.button("MM Planning")
    browser.ready("demand-forecast-explorer")
    JOURNEY.append({"step": "production planner opens material planning", "version": version,
                    "route": "demand-forecast-explorer"})
    # Permission checks on copied historical candidates may show a dialog.
    # The replay uses only the explicitly approved new disposable Version.
    scope_ready = """['company','version','from_date','to_date','purchase_warehouse'].every(name =>
        [...document.querySelectorAll('input[data-fieldname="' + name + '"]')]
            .some(field => field.getClientRects().length && field.value))"""
    browser.wait(f"({scope_ready}) || Boolean(document.querySelector('.modal.show'))", "Material Planning scope")
    dismissed = browser.evaluate("""(() => {
        const modal = document.querySelector('.modal.show');
        if (!modal || !modal.innerText.includes('permission denied')) return false;
        const close = modal.querySelector('[data-dismiss=modal], [data-bs-dismiss=modal], .btn-modal-close');
        close?.click();
        return Boolean(close);
    })()""")
    if dismissed:
        browser.wait("!document.querySelector('.modal.show')", "Permission dialog dismissed")
    browser.wait(f"({scope_ready})", "Approved Material Planning scope")
    # Read the Version from the page. The name passed in does not prove what was calculated.
    shown = ("[...document.querySelectorAll('#page-demand-forecast-explorer input[data-fieldname=version]')]"
             ".find(x => x.getClientRects().length)?.value")
    browser.wait(f"{shown} === {json.dumps(version)}", "Linked Version shown in Material Planning")
    browser.button("Calculate Material Plan")
    browser.wait("document.body.innerText.includes('Material plan preview')", "Material Planning calculation")
    observed = browser.evaluate(shown)
    assert observed == version, f"Calculated {observed}, expected {version}"
    time.sleep(0.8)
    browser.screenshot("material-planning.png")
    JOURNEY.append({"step": "production planner calculates material planning", "version": observed,
                    "route": "demand-forecast-explorer", "native_transactions_created": False,
                    "dismissed_legacy_picker_message": dismissed})


def keyboard_date_check(browser):
    browser.sign_in("demand")
    browser.navigate("/app/forecast-evaluation")
    browser.ready("forecast-evaluation")
    summary = browser.app_get("led_planning.adapters.forecast_generation.history_summary",
                              {"company": COMPANY, "items": [ITEM]})
    assert summary and summary["business_date"], "Missing business date"
    browser.evaluate(f"window.ledPlanningUI.go('generate-forecast', "
                     f"{{company:{json.dumps(COMPANY)},items:[{json.dumps(ITEM)}]}}).then(() => true)")
    browser.ready("generate-forecast")
    field = "[...document.querySelectorAll('input[data-fieldname=from_date]')].find(x=>x.getClientRects().length)"
    browser.wait(f"Boolean({field}?.value)", "Default From Date")
    browser.button("Generate Forecast")
    browser.wait("document.body.innerText.includes('Save Draft')", "Valid preview held before edit")
    browser.evaluate(f"{field}.focus()")
    key = {"key": "a", "code": "KeyA", "windowsVirtualKeyCode": 65, "modifiers": 2}
    browser.call("Input.dispatchKeyEvent", {**key, "type": "rawKeyDown"})
    browser.call("Input.dispatchKeyEvent", {**key, "type": "keyUp"})
    browser.wait("document.activeElement.selectionStart === 0 && "
                 "document.activeElement.selectionEnd === document.activeElement.value.length", "Ctrl+A selected the date")
    display = browser.evaluate(f"frappe.datetime.str_to_user({json.dumps(summary['business_date'])})")
    browser.call("Input.insertText", {"text": display})
    tab = {"key": "Tab", "code": "Tab", "windowsVirtualKeyCode": 9}
    browser.call("Input.dispatchKeyEvent", {**tab, "type": "rawKeyDown"})
    browser.call("Input.dispatchKeyEvent", {**tab, "type": "keyUp"})
    browser.wait("!document.body.innerText.includes('Save Draft')", "Keyboard edit cleared stale Save")
    browser.button("Generate Forecast")
    browser.wait("document.body.innerText.includes('From Date must be after the business date')",
                 "Invalid keyboard-entered historical date")
    JOURNEY.append({"step": "keyboard date edit", "invalid_from": summary["business_date"],
                    "stale_save_cleared": True, "historical_range_rejected": True})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--screenshots-only", action="store_true")
    modes.add_argument("--approved-version", help="Replay Material Planning for an already-approved disposable Version")
    modes.add_argument("--keyboard-date", action="store_true")
    args = parser.parse_args()
    port = 19407 if args.approved_version else 19408 if args.keyboard_date else PORT
    if args.approved_version and not args.approved_version.replace("-", "").isalnum():
        parser.error("Invalid Forecast Version name")
    attestation = json.loads((RUNTIME / "attestation.json").read_text())
    if (attestation.get("site") != "led-f004-test.localhost"
            or attestation.get("database") != "led_f004_test_20261217"
            or attestation.get("owner_reference") != "829babbf-91c6-4270-8643-9aa4aaffa8db"
            or not attestation.get("backup_checksum_verified")):
        raise RuntimeError("Disposable runtime attestation does not match the owner authorization")
    OUTPUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="f004-browser-") as profile:
        process = subprocess.Popen(["/usr/bin/chromium-headless-shell", "--no-sandbox", "--disable-dev-shm-usage",
                                    f"--remote-debugging-port={port}", f"--user-data-dir={profile}",
                                    "--disable-background-networking", "--no-first-run", "--window-size=1440,1100",
                                    "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        try:
            target = None
            for _ in range(70):
                try:
                    targets = requests.get(f"http://127.0.0.1:{port}/json/list", timeout=1).json()
                    target = next(t["webSocketDebuggerUrl"] for t in targets if t["type"] == "page")
                    break
                except (requests.RequestException, StopIteration):
                    time.sleep(.14)
            if not target:
                raise RuntimeError("Browser CDP unavailable")
            with connect(target, max_size=16*1024*1024, open_timeout=8) as socket:
                browser = Browser(socket)
                browser.call("Page.enable")
                try:
                    if args.approved_version:
                        open_material_plan(browser, args.approved_version)
                    elif args.keyboard_date:
                        keyboard_date_check(browser)
                    else:
                        run(browser, args.screenshots_only)
                except Exception:
                    # Local scratch only. Failed render artifacts are not acceptance evidence.
                    Path("/tmp/f004_browser_debug.txt").write_text(str(browser.evaluate(
                        "(document.body.innerText || '').slice(0, 6500)")))
                    raise
        finally:
            os.killpg(process.pid, signal.SIGTERM)  # The launcher is only a wrapper.
            process.wait(timeout=8)
            output_name = ("browser-screenshots.json" if args.screenshots_only else
                                                      "browser-material-planning.json" if args.approved_version else
                           "browser-keyboard.json" if args.keyboard_date else "browser-journey.json")
            (OUTPUT / output_name).write_text(json.dumps({"site": "led-f004-test.localhost",
                "browser": "Chromium headless shell", "journey": JOURNEY}, indent=2) + "\n")
    print(json.dumps(JOURNEY))


if __name__ == "__main__":
    main()
