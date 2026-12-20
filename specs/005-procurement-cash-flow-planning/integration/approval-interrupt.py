"""A manager reloads the page during a running approval, then approves again.

Start serve-isolated.py first. Usage: approval-interrupt.py --proposal LED-PP-... --output DIR
The proposal must be Pending Approval. Every state compared here is read from the visible page and from the server response.
"""
import argparse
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

_spec = importlib.util.spec_from_file_location("f005_browser", Path(__file__).with_name("browser-replay.py"))
replay = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(replay)
APPROVED = "Approved as a purchasing decision. Nothing has been ordered."


def run(browser, name, steps):
    def step(text, **facts):
        steps.append({"step": text, "at": time.strftime("%H:%M:%S", time.gmtime()), **facts})
        print(text, json.dumps(facts, ensure_ascii=False)[:400], flush=True)

    def view():
        browser.open("manager", name)
        call = browser.last("get_proposal")
        assert call and "error" not in call, call
        return call["result"], browser.text()

    data, text = view()
    assert data["state"] == "Pending Approval" and APPROVED not in text
    browser.field("Comment", "Agreed for this plan")
    started = time.time()
    browser.button("Approve")
    time.sleep(3)
    disabled = browser.evaluate("[...document.querySelectorAll('button')].filter(b => b.getClientRects().length && b.textContent.trim() === 'Approve').every(b => b.disabled)")
    sent = browser.evaluate("window.__calls.filter(c => c.method.endsWith('.decide')).length")
    browser.evaluate("[...document.querySelectorAll('button')].filter(b => b.getClientRects().length && b.textContent.trim() === 'Approve').forEach(b => b.click())")
    time.sleep(1)
    again = browser.evaluate("window.__calls.filter(c => c.method.endsWith('.decide')).length")
    assert disabled and sent == again == 1, (disabled, sent, again)
    assert "Current sources are being checked" in browser.evaluate("document.body.innerText"), "No message about the long check"
    browser.screenshot("09-approval-running.png")
    step("approval is running: button disabled, second click sends nothing, message shown", requests_sent=again)

    data, text = view()
    assert time.time() - started < 60 and data["state"] == "Pending Approval" and APPROVED not in text, data["state"]
    browser.screenshot("10-reloaded-during-approval.png")
    step("page reloaded during the approval: still shown as Pending Approval", seconds_after_click=round(time.time() - started, 1))

    browser.field("Comment", "Agreed for this plan")
    browser.button("Approve")
    browser.wait("window.__calls.some(c => c.method.endsWith('.decide') && 'ms' in c)", "Second approval answered")
    call = browser.last("decide")
    browser.wait("document.body.innerText.includes('Another user is deciding on this Item')", "Message shown", 10)  # The dialog fades in.
    time.sleep(.6)
    shown = browser.evaluate("document.body.innerText")
    assert "obligation is busy" not in shown, "An internal message is shown"
    browser.screenshot("11-second-approval-answer.png")
    assert "error" in call and "Another user is deciding on this Item" in shown, (call, shown[-600:])
    assert APPROVED not in browser.text()
    step("second approval is refused in plain words, nothing shown as approved", seconds=round(call["ms"] / 1000, 1), message="Another user is deciding on this Item. Try again in a moment.")

    while True:
        data, text = view()
        if data["state"] != "Pending Approval":
            break
        assert time.time() - started < 900, "The interrupted approval did not finish"
        time.sleep(8)
    assert data["state"] == "Approved" and APPROVED in text
    browser.screenshot("12-approved-after-interruption.png")
    step("the interrupted approval finished once and is shown after a reload", seconds_after_click=round(time.time() - started, 1), state=data["state"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--proposal", required=True)
    parser.add_argument("--output", type=Path, required=True)
    options = parser.parse_args()
    replay.base.OUTPUT = options.output / "screenshots"
    replay.base.OUTPUT.mkdir(parents=True, exist_ok=True)
    steps, outcome = [], {"proposal": options.proposal, "result": "failed"}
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
                browser = replay.Browser(socket)
                browser.call("Page.enable")
                try:
                    run(browser, options.proposal, steps)
                    outcome["result"] = "passed"
                except Exception as error:
                    outcome["error"] = f"{type(error).__name__}: {error}"[:900]
                    browser.screenshot("interrupt-failed.png")
        finally:
            if process.poll() is None:
                os.killpg(process.pid, signal.SIGTERM)
                process.wait(timeout=8)
            outcome["steps"] = steps
            (options.output / "approval-interrupt.json").write_text(json.dumps(outcome, indent=2, ensure_ascii=False) + "\n")
    print(outcome["result"], outcome.get("error", ""))
    raise SystemExit(outcome["result"] != "passed")


if __name__ == "__main__":
    main()
