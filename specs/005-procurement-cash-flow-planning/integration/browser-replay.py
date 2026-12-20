"""Browser demonstration on the isolated Feature 005 site.

Start serve-isolated.py first. Usage: browser-replay.py [--run LED-MRP-...]
Every value compared here is read from the visible page and from the response the page received.
"""
import argparse
from contextlib import suppress
import importlib.util
import json
import os
from pathlib import Path
import signal
import subprocess
import tempfile
import time

import requests
from websockets.sync.client import connect

HERE = Path(__file__).resolve().parent
RUNTIME = Path("/workspace/development/lmd-bench/verification/f005-runtime-20261219")
PAGE = "/app/procurement-payment-planning"
CHIP, SUPPLIER = "RM-LED-CHIP-3030", "Viet LED Components Co., Ltd."

# The browser driver of the accepted Feature 004 demonstration is reused unchanged.
_spec = importlib.util.spec_from_file_location("f004_browser", HERE.parents[1] / "004-intelligent-forecast-planning/integration/browser-replay.py")
base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(base)
base.BASE, base.OUTPUT = "http://127.0.0.1:18505", HERE / "screenshots"

RECORDER = """(() => {
    if (window.__calls) return true;
    window.__calls = []; window.__errors = [];
    window.addEventListener('error', e => window.__errors.push(e.message));
    const original = frappe.xcall;
    frappe.xcall = function (method, args, ...rest) {
        const entry = {method, args: args || {}, started: Date.now()};
        if (method.startsWith('led_planning.')) window.__calls.push(entry);
        return original.call(this, method, args, ...rest).then(
            value => { entry.ms = Date.now() - entry.started; entry.result = value; return value; },
            error => { entry.ms = Date.now() - entry.started; entry.error = String(error?.message || error); throw error; });
    };
    return true;
})()"""


class Browser(base.Browser):
    def wait(self, expression, stage, limit=900):  # An approval took up to 291 s on this site.
        return super().wait(expression, stage, limit)

    def sign_in(self, key):
        # Leave the page first: a late answer to its requests would set the previous session cookie again.
        self.call("Page.navigate", {"url": "about:blank"})
        self.wait("location.href === 'about:blank' && document.readyState === 'complete'", "Blank page")
        self.call("Network.clearBrowserCookies")
        self.navigate("/login")
        person = json.loads((RUNTIME / "users.json").read_text())[key]
        self.signed_in_user = person["email"]
        params = json.dumps({"usr": person["email"], "pwd": person["password"]})
        assert self.evaluate(f"fetch('/api/method/login', {{method:'POST', headers:{{'Content-Type':'application/json'}}, "
                             f"body:JSON.stringify({params})}}).then(r => r.ok)"), "Test login failed"

    def open_desk(self):
        self.call("Page.navigate", {"url": base.BASE + "/app"})
        user = json.dumps(self.signed_in_user)
        self.wait(f"Boolean(window.frappe?.boot) && frappe.session?.user === {user}", "Signed-in Desk")
        # Desk opens its own first screen. A page opened before that would be covered by it.
        self.wait("frappe.get_route_str !== undefined && Boolean([...document.querySelectorAll('.page-container')].find(x => x.getClientRects().length))", "First Desk screen")
        time.sleep(1)

    def open(self, key, argument=""):
        """Record the requests of the page from its first one: the recorder is set before the page route opens."""
        self.sign_in(key)
        self.open_desk()
        self.evaluate(RECORDER)
        self.evaluate(f"void frappe.set_route('procurement-payment-planning'{', ' + json.dumps(argument) if argument else ''}); true")
        self.wait("frappe.get_route()[0] === 'procurement-payment-planning' && Boolean(document.querySelector('.led-tabs button'))", "Page")
        self.wait("window.__calls.length > 0", "First request of the page")  # Otherwise "all answered" is true too early.
        self.idle()
        self.wait("Boolean([...document.querySelectorAll('#page-procurement-payment-planning')].find(x => x.getClientRects().length))", "Page visible")

    def idle(self, limit=900):
        self.wait("Array.isArray(window.__calls) && window.__calls.every(c => 'ms' in c) && !document.body.innerText.includes('Loading…') && !document.body.innerText.includes('Checking…')", "Requests answered", limit)
        time.sleep(.4)

    def last(self, method):
        return self.evaluate(f"window.__calls.filter(c => c.method.endsWith({json.dumps('.' + method)})).pop() || null")

    def text(self):
        return self.evaluate("[...document.querySelectorAll('#page-procurement-payment-planning')].find(x => x.getClientRects().length).innerText")

    def tabs(self):
        return self.evaluate("[...document.querySelectorAll('.led-tabs button')].map(b => b.textContent)")

    def field(self, label, value, index=0):
        self.evaluate(f"""(() => {{
            const el = [...document.querySelectorAll('[aria-label="' + {json.dumps(label)} + '"]')].filter(x => x.getClientRects().length)[{index}];
            el.focus(); el.value = {json.dumps(value)};
            el.dispatchEvent(new Event('input', {{bubbles: true}})); el.dispatchEvent(new Event('change', {{bubbles: true}}));
        }})()""")

    def show(self, heading):
        self.evaluate(f"""(() => {{ const el = [...document.querySelectorAll('h3')].find(h => h.getClientRects().length && h.textContent.includes({json.dumps(heading)}));
            if (el) window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 110); }})()""")
        time.sleep(.5)

    def size(self, width, height):
        self.call("Emulation.setDeviceMetricsOverride", {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": False})
        time.sleep(.5)


def grouped(value):
    """The page groups thousands and keeps decimals only where they exist."""
    whole, _, part = str(value).partition(".")
    part = part.rstrip("0")
    return f"{int(whole):,}" + (f".{part}" if part else "")


def run(browser, steps, plan, existing_proposal=None, *, payments_only=False, approved_proposal=None, approval_only=False, workspace_only=False, until_submitted=False):
    def step(name, **facts):
        facts["console_errors"] = browser.evaluate("window.__errors || []")
        steps.append({"step": name, **facts})
        print(name, json.dumps(facts, ensure_ascii=False)[:500], flush=True)

    def request(method):
        call = browser.last(method)
        assert call and "error" not in call, f"{method}: {call}"
        return {"method": call["method"], "arguments": call["args"], "seconds": round(call["ms"] / 1000, 2)}, call["result"]

    if workspace_only:
        browser.sign_in("planner")
        browser.navigate("/app/led-planning")
        browser.wait("Boolean(window.frappe?.boot)", "LED Planning Workspace")
        shortcut = "[...document.querySelectorAll('.widget-title')].find(el => el.textContent.trim() === 'Procurement & Payments')"
        browser.wait(f"Boolean({shortcut})", "Workspace procurement shortcut")
        browser.evaluate(f"({shortcut}).click(); true")
        browser.wait("frappe.get_route()[0] === 'procurement-payment-planning' && Boolean(document.querySelector('.led-tabs button'))",
                     "Procurement page after one Workspace click")
        step("Workspace opens Procurement & Payments in one click", tabs=browser.tabs())
        return None
    if payments_only:
        name = existing_proposal
    elif approved_proposal:
        name = approved_proposal
        browser.open("manager", name)
        called, result = request("get_proposal")
        assert result["state"] == "Approved"
        assert "Approved as a purchasing decision. Nothing has been ordered." in browser.text()
        browser.screenshot("04-approved-nothing-ordered.png")
        step("manager sees the committed approval", request=called, state=result["state"],
             displayed="Approved as a purchasing decision. Nothing has been ordered.")
        if approval_only:
            return name
    else:
        # 1. Planner: requirement and hand-over
        browser.open("planner", plan)
        called, result = request("get_requirements")
        chip = next(i for i in result["items"] if i["item"] == CHIP)
        assert result["run"] == plan and grouped(chip["required_qty"]) in browser.text(), "Requirement not displayed"
        browser.screenshot("01-purchase-requirements.png")
        step("planner sees requirements", tabs=browser.tabs(), request=called, displayed={"item": CHIP, "to_buy": chip["required_qty"]})
        if existing_proposal:
            browser.open("planner", existing_proposal)
            called, result = request("get_proposal")
            assert result["name"] == existing_proposal and result["state"] == "Draft"
            name = existing_proposal
        else:
            chosen = f"document.querySelector('input[type=checkbox][aria-label=\"Select {CHIP}\"]')"
            assert browser.evaluate(f"Boolean({chosen})")
            browser.evaluate(f"{chosen}.click()")
            if chip.get("other_forecasts"):  # The planner confirms the forecast; until then the button stays disabled.
                box = f"document.querySelector('input[type=checkbox][aria-label=\"Use {result['forecast_version']} for this purchase\"]')"
                waiting = "[...document.querySelectorAll('button')].find(b => b.getClientRects().length && b.textContent.trim() === 'Hand over to Purchasing').disabled"
                browser.wait(f"Boolean({box})", "Forecast choice")
                assert browser.evaluate(waiting), "Hand-over possible without a choice"
                browser.screenshot("01b-forecast-choice.png")
                browser.evaluate(f"{box}.click()")
                assert not browser.evaluate(waiting), "Hand-over still disabled after the choice"
                step("planner confirms the forecast", forecast=result["forecast_version"], other_approved=chip["other_forecasts"])
            browser.button("Hand over to Purchasing")
            browser.wait("window.__calls.some(c => c.method.endsWith('.get_proposal') && 'ms' in c)", "Proposal opened")
            browser.idle()
            called, result = request("hand_over")
            name = result[0]["name"]
        text = browser.text()
        assert name in text and "Nothing has been ordered" in text and "Goods cost" not in text, "Planner view"
        step("planner opens the committed hand-over" if existing_proposal else "planner hands over",
             request=called, proposal=name, prices_visible=False)

        # 2. Officer: comparison
        browser.open("officer", name)
        assert "Purchase Requirements" not in browser.tabs()
        native_run = browser.evaluate(f"fetch('/api/resource/LED%20MRP%20Run/' + encodeURIComponent({json.dumps(plan)})).then(r => r.status)")
        assert native_run in (403, 404), f"Native MRP access returned {native_run}"
        step("officer is refused access to the native MRP run", status=native_run)
        browser.wait("[...document.querySelectorAll('input[aria-label=Supplier]')].filter(x => x.getClientRects().length).length >= 2", "Suppliers loaded")
        browser.button("Compare")
        browser.wait("window.__calls.some(c => c.method.endsWith('.preview_alternatives') && 'ms' in c)", "Comparison")
        browser.idle()
        called, result = request("preview_alternatives")
        text, shown = browser.text(), {}
        for row in result["alternatives"]:
            money = result["pricing"][row["key"]]
            assert grouped(row["ordered_qty"]) in text and (not money["net_amount"] or grouped(money["net_amount"]) in text), row["supplier"]
            shown[row["supplier"]] = {"order": row["ordered_qty"], "excess": row["excess_qty"], "fit": row["delivery_fit"],
                                      "release": row["release_fit"], "goods_cost": money["net_amount"]}
        best = result["ranking"]["recommended"]
        if best:
            selected = next(row for row in result["alternatives"] if row["key"] == best)
            assert "Recommended" in text
            reason = "Lowest goods cost among the alternatives that arrive in time"
        else:
            assert "No supplier can be recommended" in text, "Missing shortage explanation"
            selected = next(row for row in result["alternatives"] if row["eligible"])
            reason = "Advisory decision only. Earlier shortages need separate review before any order."
        browser.show("Prepare alternatives")
        browser.screenshot("02-supplier-comparison.png")
        split = browser.evaluate("[...document.querySelectorAll('td.led-number')].filter(x => x.getClientRects().length && getComputedStyle(x).whiteSpace !== 'nowrap').length")
        assert split == 0, f"{split} numbers can break over two lines"
        step("officer compares suppliers", request=called, displayed=shown, recommended=selected["supplier"] if best else None,
             selected=selected["supplier"])
        browser.field("Selected supplier", selected["key"])
        browser.field("Reason", reason)
        browser.field("Planned advance %", "30")
        browser.field("Reason for the advance", "Supplier usually asks for a deposit")
        browser.button("Save comparison")
        browser.wait("window.__calls.some(c => c.method.endsWith('.save_alternatives') && 'ms' in c)", "Saved")
        browser.idle()
        browser.button("Submit for approval")
        browser.wait("window.__calls.some(c => c.method.endsWith('.submit_proposal') && 'ms' in c)", "Submitted")
        browser.idle()
        assert "Pending Approval" in browser.text()
        step("officer saves and submits", request=request("submit_proposal")[0], state="Pending Approval")

        if until_submitted:
            return name

        # 3. Manager: decision
        browser.open("manager", name)
        assert "Submitted" in browser.text() or "Pending Approval" in browser.text()
        browser.show("Supplier comparison")
        browser.screenshot("03-manager-decision.png")
        browser.field("Comment", "Agreed for this plan")
        browser.button("Approve")
        browser.wait("window.__calls.some(c => c.method.endsWith('.decide') && 'ms' in c)", "Decision")
        browser.idle()
        called, _ = request("decide")
        assert "Approved as a purchasing decision. Nothing has been ordered." in browser.text()
        browser.evaluate("window.scrollTo(0, 0)")
        time.sleep(.4)
        browser.screenshot("04-approved-nothing-ordered.png")
        step("manager approves", request=called, displayed="Approved as a purchasing decision. Nothing has been ordered.")

    # 4. Payments: the manager holds only the projected category. The accountant pair holds the native ones.
    for key, picture in (("combined_finance", "05-payment-projection.png"), ("accounts_manager", "06-payment-accounts-manager.png"), ("officer", "07-payment-officer.png")):
        browser.open(key)
        browser.button("Payment Projection")
        browser.wait("window.__calls.some(c => c.method.endsWith('.get_payment_projection') && 'ms' in c)", "Projection")
        browser.idle()
        called, result = request("get_payment_projection")
        text = browser.text()
        lines = {k: result["lines"][k] for k in ("projected_verified", "projected_pending", "projected_advisory", "committed", "payable")}
        for value in [v for v in lines.values() if v is not None] + [v for v in result["totals"].values() if v is not None]:
            assert grouped(value) in text, f"{key}: {value} not displayed"
        if not all(result["rights"][c] for c in ("projected", "committed", "payable")):
            assert "Not available to your role" in text and result["totals"]["everything"] is None
        browser.screenshot(picture)
        step(f"payment projection: {key}", tabs=browser.tabs(), request=called, rights=result["rights"], displayed=lines, paid=result["paid"],
             totals=result["totals"], weeks=len(result["weeks"]), entries=result["entry_count"])
        if key == "combined_finance":
            browser.show("By week")
            browser.screenshot("05b-payment-weeks.png")
            browser.size(420, 900)
            browser.evaluate("window.scrollTo(0, 0)")
            overflow = browser.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            browser.screenshot("08-narrow-width.png")
            step("narrow width 420 px", page_overflow_px=overflow)
            browser.size(1440, 1100)

    # 5. Keyboard only: a focused view button opens its view with Enter.
    browser.open("auditor")
    browser.evaluate("[...document.querySelectorAll('.led-tabs button')][1].focus()")
    for kind in ("rawKeyDown", "char", "keyUp"):
        browser.call("Input.dispatchKeyEvent", {"type": kind, "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13, "text": "\r" if kind == "char" else ""})
    browser.wait("[...document.querySelectorAll('.led-tabs button')][1].getAttribute('aria-selected') === 'true'", "Keyboard")
    browser.idle()
    text = browser.text()
    assert "Purchase proposals" in text and "Hand over" not in text
    unlabeled = browser.evaluate("[...document.querySelectorAll('#page-procurement-payment-planning input, #page-procurement-payment-planning select')]"
                                 ".filter(x => x.getClientRects().length && !x.getAttribute('aria-label') && !x.closest('label') && !x.closest('.frappe-control')).length")
    step("auditor opens a view by keyboard", unlabeled_inputs=unlabeled, tabs=browser.tabs())

    for role in ("restricted", "warehouse_limited"):
        browser.sign_in(role)
        browser.open_desk()
        method = "/api/method/led_planning.adapters.procurement_planning.get_proposal?proposal="
        status = browser.evaluate(f"fetch({json.dumps(method + name)}).then(r => r.status)")
        assert status in (403, 404), f"{role}: proposal access returned {status}"
        step(f"{role} is refused access to the proposal", status=status)
    return name


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", required=True, help="Material plan calculated today, printed by the suite phase 'demo'")
    parser.add_argument("--proposal", help="Resume an existing Draft after a committed hand-over")
    parser.add_argument("--payments-only", action="store_true", help="Verify payments and role access without a proposal mutation")
    parser.add_argument("--approved-proposal", help="Read a verified, already-approved proposal before testing payments")
    parser.add_argument("--workspace-only", action="store_true", help="Verify the one-click Workspace entry")
    parser.add_argument("--approval-only", action="store_true", help="Stop after reading the approved decision")
    parser.add_argument("--until-submitted", action="store_true", help="Stop after submission; approval-interrupt.py continues with this proposal")
    parser.add_argument("--output", type=Path, default=HERE, help="Directory for the browser report and screenshots")
    options = parser.parse_args()
    if options.payments_only and not options.proposal:
        parser.error("--payments-only requires --proposal to repeat the scoped read attempts")
    if options.approval_only and not options.approved_proposal:
        parser.error("--approval-only requires --approved-proposal")
    base.OUTPUT = options.output / "screenshots"
    base.OUTPUT.mkdir(parents=True, exist_ok=True)
    steps, outcome = [], {"site": "led-f005-test.localhost", "synthetic_data": True, "browser": "Chromium headless shell", "steps": []}
    with tempfile.TemporaryDirectory(prefix="f005-browser-", ignore_cleanup_errors=True) as profile:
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
                    outcome["proposal"] = run(browser, steps, options.run, options.proposal, payments_only=options.payments_only,
                                              approved_proposal=options.approved_proposal, approval_only=options.approval_only,
                                              workspace_only=options.workspace_only, until_submitted=options.until_submitted)
                    outcome["result"] = "passed"
                except Exception as error:
                    outcome.update({"result": "failed", "error": f"{type(error).__name__}: {error}"[:600]})
                    with suppress(Exception):
                        outcome.update({"page": browser.evaluate("(document.body.innerText || '').slice(0, 3000)"),
                                        "requests": browser.evaluate("(window.__calls || []).map(({method, ms, error}) => ({method, ms, error}))")})
                        browser.screenshot("failed.png")
        finally:
            if process.poll() is None:
                with suppress(ProcessLookupError):
                    os.killpg(process.pid, signal.SIGTERM)
                process.wait(timeout=8)
            outcome["steps"] = steps
            (options.output / "browser-journey.json").write_text(json.dumps(outcome, indent=2, ensure_ascii=False) + "\n")
    print(outcome["result"], outcome.get("error", ""))
    if outcome["result"] != "passed":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
