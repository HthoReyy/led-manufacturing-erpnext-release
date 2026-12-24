"""Chromium check of Forecast Version hand-off into MM and MTS on the disposable site.

Delays real Desk requests in the browser, then reads the Version from the actual
calculation request and from the screen. It creates no record and never saves a run.
"""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import signal
import socket as sockets
import subprocess
import tempfile
import time

import requests
from websockets.sync.client import connect

from led_planning.tests.feature004_site_suite import assert_isolation

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("browser_replay", HERE / "browser-replay.py")
replay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(replay)
APP = HERE.parents[2] / "custom_apps/led_planning/led_planning"
MM, MTS = "demand-forecast-explorer", "mts-inventory-planning"
# Same observation point as the server: frappe.call carries every page request.
INSTRUMENT = """(() => {
    window.__delay = %d; window.__calls = [];
    const original = frappe.call;
    frappe.call = function (...parts) {
        const opts = parts[0];
        const method = typeof opts === 'string' ? opts : opts?.method || '';
        const args = typeof opts === 'string' ? parts[1] : opts?.args;
        window.__calls.push({method, args: JSON.parse(JSON.stringify(args || {}))});
        const slow = method === 'frappe.client.get_list' && args?.doctype === 'Company';
        if (!slow || !window.__delay) return original.apply(this, parts);
        return new Promise(done => setTimeout(done, window.__delay)).then(() => original.apply(this, parts));
    };
    return true;
})()"""


def field(route, name):
    return (f"[...document.querySelectorAll('#page-{route} input[data-fieldname=\"{name}\"]')]"
            ".find(x => x.getClientRects().length)?.value || ''")


def body(route):
    return f"(document.querySelector('#page-{route}')?.innerText || '')"


def calculations(browser):
    calls = browser.evaluate("window.__calls.filter(c => /material_planning\\.preview$|mts\\.preview$/.test(c.method))")
    return [c["args"]["inputs"].get("forecast_version") or c["args"]["inputs"].get("mts", {}).get("forecast_version")
            for c in calls]


def open_version(browser, version, delay):
    browser.navigate("/app/led-forecast-version/" + version)
    browser.wait("typeof cur_frm !== 'undefined' && cur_frm?.doc?.status === 'Approved'", "Approved Version form")
    browser.evaluate(INSTRUMENT % delay)


def settled(browser, route, quiet=3.0, limit=120):
    """Wait until Desk has no request in flight and the fields stop changing."""
    state = (f"JSON.stringify([window.__calls?.length || 0, frappe.request.ajax_count || 0, {body(route)}.length, "
             f"{field(route, 'version')} + {field(route, 'forecast_version')}])")
    deadline, last, since = time.monotonic() + limit, None, time.monotonic()
    while time.monotonic() < deadline:
        value = browser.evaluate(state)
        if value != last or json.loads(value)[1]:
            last, since = value, time.monotonic()
        elif time.monotonic() - since > quiet:
            return
        time.sleep(.25)
    raise TimeoutError("Page did not settle: " + route)


def calculate(browser, route):
    before = len(calculations(browser))
    if route == MTS:
        browser.evaluate("""(() => { const s = [...document.querySelectorAll('#page-mts-inventory-planning select')]
            .find(x => [...x.options].some(o => o.value.startsWith('Reuse')));
            s.value = [...s.options].find(o => o.value.startsWith('Reuse')).value;
            s.dispatchEvent(new Event('change', {bubbles: true})); return true; })()""")
        time.sleep(.5)
    browser.button("Calculate Material Plan" if route == MM else "Calculate MTS")
    time.sleep(1)
    settled(browser, route)
    return calculations(browser)[before:]


def observe(browser, route):
    name = "version" if route == MM else "forecast_version"
    return {"shown_version": browser.evaluate(field(route, name)),
            "from_date": browser.evaluate(field(route, "from_date")) if route == MM else None,
            "to_date": browser.evaluate(field(route, "to_date")) if route == MM else None}


def through_button(browser, version, route, delay, shot=None):
    open_version(browser, version, delay)
    browser.button("Open in planning")
    browser.button("MM Planning" if route == MM else "MTS Planning")
    browser.ready(route)
    if delay:
        time.sleep(delay / 1000 + 2)
    settled(browser, route)
    result = {"opened_version": version, "delay_ms": delay, **observe(browser, route)}
    result["calculated_version"] = calculate(browser, route)
    result["result_rendered"] = browser.evaluate(
        f"{body(route)}.includes({json.dumps('Material plan preview' if route == MM else 'Inventory Decisions')})")
    if shot:
        browser.screenshot(shot)
    return result


def through_context(browser, base, name, route, company=replay.COMPANY):
    open_version(browser, base, 0)
    scope = {"company": company, "forecast_version": name, "items": [replay.ITEM], "mode": "material"}
    browser.evaluate(f"frappe.require('/assets/led_planning/js/led_planning_ui.js').then(() => "
                     f"window.ledPlanningUI.go({json.dumps(route)}, {json.dumps(scope)})).then(() => true)")
    browser.ready(route)
    time.sleep(1)
    settled(browser, route)
    browser.evaluate("(() => { document.querySelectorAll('.modal.show .btn-modal-close').forEach(b => b.click()); return true; })()")
    time.sleep(.6)
    text = browser.evaluate(body(route))
    result = {"linked_version": name, "company": company, **observe(browser, route),
              "message": next((line for line in text.splitlines() if "Forecast Version" in line and "Select" in line
                               or "unavailable" in line or "Could not read" in line), None)}
    result["calculated_version"] = calculate(browser, route)
    return result


def direct(browser, route):
    browser.navigate("/app/planning-dashboard")
    browser.wait("typeof frappe !== 'undefined' && Boolean(frappe.call)", "Desk")
    browser.evaluate(INSTRUMENT % 0)
    browser.evaluate(f"frappe.set_route({json.dumps(route)}).then(() => true)")
    browser.ready(route)
    time.sleep(1)
    settled(browser, route)
    return observe(browser, route)


def free_port():
    with sockets.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def loaded_source(browser, route):
    """Confirm Desk runs the page and helper now in this worktree, not a cached copy."""
    name = route.replace("-", "_")
    page = (APP / "led_planning/page" / name / f"{name}.js").read_text().strip()
    helper = (APP / "public/js/led_planning_ui.js").read_text()
    script = browser.evaluate(f"locals.Page[{json.dumps(route)}].script")
    served = browser.evaluate("fetch('/assets/led_planning/js/led_planning_ui.js').then(r => r.text())")
    assert page in script and served == helper, "Browser is running different source: " + route


def check(name, row, args):
    route = name.split("_")[0]
    if name.endswith("_without_version"):
        assert row["shown_version"] == (args.latest if route == "mm" else ""), (name, row)
    elif name.endswith(("_slow_page", "_normal_speed")):
        assert row["shown_version"] == args.version and row["calculated_version"] == [args.version] \
            and row["result_rendered"], (name, row)
    else:
        assert not row["shown_version"] and row["calculated_version"] == [] and row["message"], (name, row)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True, help="Approved Version that is not the latest one")
    parser.add_argument("--latest", required=True, help="Latest Approved Version, the page default")
    parser.add_argument("--draft", help="Draft Version used as a no-longer-eligible link")
    parser.add_argument("--inaccessible", default="LED-FC-00001", help="Version the planner cannot read")
    parser.add_argument("--reproduce", action="store_true", help="Record behaviour only, without assertions")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    assert_isolation()
    results = {"site": "led-f004-test.localhost", "browser": "Chromium headless shell",
               "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "scenarios": {}}
    shots = None if args.reproduce else {MM: "material-planning.png", MTS: "mts-planning.png"}
    with tempfile.TemporaryDirectory(prefix="f004-nav-") as profile:
        port = free_port()
        process = subprocess.Popen(["/usr/bin/chromium-headless-shell", "--no-sandbox", "--disable-dev-shm-usage",
            f"--remote-debugging-port={port}", f"--user-data-dir={profile}", "--no-first-run",
            "--disable-background-networking", "--window-size=1440,1100", "about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        try:
            target = None
            for _ in range(70):
                try:
                    target = next(t["webSocketDebuggerUrl"] for t in requests.get(
                        f"http://127.0.0.1:{port}/json/list", timeout=1).json() if t["type"] == "page")
                    break
                except (requests.RequestException, StopIteration):
                    time.sleep(.14)
            with connect(target, max_size=32 * 1024 * 1024, open_timeout=8) as socket:
                browser = replay.Browser(socket)
                browser.call("Page.enable")
                browser.sign_in("production")
                S = results["scenarios"]

                def step(name, fn, *a, **k):
                    S[name] = fn(browser, *a, **k)
                    print(name, json.dumps(S[name]), flush=True)
                    args.output.write_text(json.dumps(results, indent=2) + "\n")
                    if not args.reproduce:
                        loaded_source(browser, MM if name.startswith("mm_") else MTS)
                        check(name, S[name], args)
                for label, route in (("mm", MM), ("mts", MTS)):
                    step(label + "_slow_page", through_button, args.version, route, 20000,
                         shot=shots[route] if shots else None)
                    step(label + "_normal_speed", through_button, args.version, route, 0)
                    for kind, name in (("missing", "LED-FC-99999"), ("inaccessible", args.inaccessible),
                                       ("draft", args.draft)):
                        if name:
                            step(f"{label}_{kind}_version", through_context, args.version, name, route)
                    step(label + "_unavailable_company", through_context, args.version, args.version, route,
                         company="No Such Company")
                    step(label + "_without_version", direct, route)
        finally:
            # The launcher is a wrapper, so stop the whole browser group.
            os.killpg(process.pid, signal.SIGTERM)
            process.wait(timeout=8)
    if not args.reproduce:
        results["assertions"] = "passed"
        args.output.write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
