"""Browser check of Feature 009 on its isolated site, with the Vietnamese labels that the council sees.

Restore the `demo` snapshot and start serve-isolated.py first. Usage: browser-replay.py --output DIRECTORY
Every click is a mouse click. Figures on the screen are compared with native documents read over REST by the same user.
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
RUNTIME = Path("/workspace/development/lmd-bench/verification/f009-runtime-20261220")
_spec = importlib.util.spec_from_file_location("f006_browser", HERE.parents[1] / "integration-006-008/browser/browser-replay.py")
f006 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(f006)
f006.RUNTIME = f006.f005.RUNTIME = RUNTIME
f006.f005.base.BASE = "http://127.0.0.1:18509"
API = "/api/method/led_planning.adapters.production_cost."


def shown(value):
    """A figure as the page writes it."""
    value = round(float(value), 2)
    return f"{value:,.2f}".rstrip("0").rstrip(".").replace("-", "−")


def run(browser, steps):
    d, number = json.loads((RUNTIME / "demo.json").read_text()), 0

    def step(name, picture=None, **facts):
        nonlocal number
        if picture:
            number += 1
            browser.evaluate("window.scrollTo(0, 0)")
            time.sleep(.4)
            facts["picture"] = f"{number:02d}-{picture}.png"
            browser.screenshot(facts["picture"])
        facts["console_errors"] = browser.evaluate("window.__errors || []")
        assert not facts["console_errors"], facts["console_errors"]
        steps.append({"step": name, **facts})
        print("OK", name, json.dumps(facts, ensure_ascii=False, default=str)[:220], flush=True)

    def says(*texts):
        for text in texts:
            browser.wait(f"[...document.querySelectorAll('.page-container')].some(x => x.getClientRects().length && x.innerText.includes({json.dumps(text)}))", f"Not displayed: {text}", 30)

    def tall(height):
        browser.size(1440, height)

    def entry_value(names):
        rows = [browser.native("Stock Entry", name) for name in names]
        return sum(line["amount"] for row in rows for line in row["items"] if line["is_finished_item"])

    tabs = {"Định mức": "standard", "Chênh lệch": "differences", "Nguồn số liệu": "sources"}

    def walk(label, height):
        for title, short in tabs.items():
            browser.press(title)
            says({"standard": "Một sản phẩm đáng ra tốn bao nhiêu", "differences": "Chưa giải thích được", "sources": "Cách tính các số"}[short])
            tall(height)
            step(f"{label}: {title}", f"{label.lower()}-{short}")
        browser.press("Đợt sản xuất")
        tall(1100)

    # Order B of the journey 001-008, opened the way a manager works
    browser.sign_in("manager")
    browser.go("production-control")
    browser.press(f"Materials of {d['B']}")
    says(f"Materials of {d['B']}")
    step("Production Control: materials of order B", "production-control-b")
    began = time.perf_counter()
    browser.press("Giá thành sản xuất")
    says("Đạt đã nhập / kế hoạch")
    opened = round(time.perf_counter() - began, 2)
    browser.idle()
    view, seconds = browser.done("get_cost")
    value = entry_value([r["name"] for r in view["documents"] if r["proves"] == "made"])
    assert abs(value - float(view["recorded"]["value"])) < .01
    says("Tạm tính", "Chưa kết luận", "Chưa thể kết luận đợt này rẻ hơn hay đắt hơn định mức", "chưa rõ lệnh làm ra", "đã xuất − đã dùng theo sổ kho", shown(view["process"]["ledger_value"]), "100 / 320 Nos", shown(view["recorded"]["unit"]), shown(value), "Work Order chưa hoàn tất: mới nhập 100 trên 320", "Chưa phân bổ cho thành phẩm nào",
         "Công đoạn – chi phí ước tính theo giờ thực", "Chưa đủ dữ liệu")
    tall(2650)
    step("Order B: batch", "b-batch", opened_seconds=opened, request_seconds=seconds, native_value=value)
    walk("B", 2650)

    # The same view from the native Work Order
    browser.form("Work Order", d["B"])
    item = f"[...document.querySelectorAll('.es-menu__item')].filter({f006.VISIBLE}).find(x => x.textContent.trim() === 'Giá thành sản xuất')"

    def menu():
        browser.click(f"[...document.querySelectorAll('.inner-group-button button, .custom-actions button')].filter({f006.VISIBLE}).find(b => /^(Xem|View)/.test(b.innerText.trim()))", "View menu")
        time.sleep(.4)

    menu()
    step("Work Order B: the View menu offers the cost", "work-order-b")
    if not browser.evaluate(f"Boolean({item})"):  # The picture scrolls the page, which closes the menu.
        menu()
    browser.click(item, "Production Cost")
    says("Đạt đã nhập / kế hoạch", d["B"])
    step("Work Order B opens its cost")

    # The finished batch D
    browser.go("production-cost", d["D"])
    says("Đã ghi nhận, còn thiếu dữ liệu", "50 / 50 Nos")
    browser.idle()
    view, seconds = browser.done("get_cost")
    value = entry_value(d["D_made"])
    assert abs(value - float(view["recorded"]["value"])) < .01 and view["order"]["name"] == d["D"]
    says(shown(view["recorded"]["unit"]), "Lệnh này không còn gì trong sản xuất.")
    tall(2000)
    step("Batch D: batch", "d-batch", request_seconds=seconds, native_value=value)
    walk("D", 2450)
    browser.press("Chênh lệch")
    says("giá trị đã ghi cao hơn định mức 176,200", "Work Order này đã ghi nhận gì", "10,706,000", "+168,200", "78,750", "+8,000", "Cùng tổng đó, nhìn qua mọi cấp", "10,837,000", "37,200", "+1,200")
    browser.press("Nguồn số liệu")
    browser.press(d["D_made"][0])
    browser.wait(f"window.cur_frm?.docname === {json.dumps(d['D_made'][0])}", "Stock Entry opens")
    time.sleep(1)
    step("A source opens the native Stock Entry", "d-native-entry")

    # Another baseline, with a division and an overhead rule that are assumptions
    browser.go("production-cost", d["D"])
    choose = f"""(el => {{ el.value = {json.dumps(d['baseline_9w_assumed'])}; el.dispatchEvent(new Event('change', {{bubbles: true}})); return true; }})([...document.querySelectorAll('select[data-fieldname=baseline]')].find({f006.VISIBLE}))"""
    browser.evaluate(choose)
    says("Tỷ lệ tách đơn giá giờ là giả định")
    browser.idle()
    browser.press("Chênh lệch")
    says("Nhân công trực tiếp", "Giờ máy và khấu hao phân bổ", "Giả định")
    assert shown(browser.done("get_cost")[0]["recorded"]["value"]) == shown(value)
    tall(1900)
    step("Batch D with an assumed division: the recorded value does not move", "d-assumed-split")
    browser.form("LED Standard Cost Baseline", d["baseline_9w"])
    says("Vật tư của BOM này")
    tall(1700)
    step("The approved baseline is read only", "baseline")
    assert browser.evaluate("cur_frm.fields.filter(f => f.df.fieldname && !['Section Break', 'Column Break', 'HTML'].includes(f.df.fieldtype)).every(f => f.disp_status !== 'Write')")
    assert not any(browser.has(label) for label in ("Duyệt", "Save", "Lưu"))

    # The sidebar
    assert browser.evaluate("['Giá thành sản xuất', 'Định mức giá thành'].every(x => document.body.innerText.includes(x))")

    # A product without an order: standard and list of batches
    tall(1100)
    browser.go("production-cost", d["D"])
    browser.evaluate("void frappe.set_route('production-cost'); true")
    clear = f"""(el => {{ el.value = ''; el.dispatchEvent(new Event('change', {{bubbles: true}})); return true; }})([...document.querySelectorAll('input[data-fieldname=work_order]')].find({f006.VISIBLE}))"""
    browser.evaluate(clear)
    says("Quy mô lô", "Một sản phẩm đáng ra tốn bao nhiêu")
    browser.press("Đợt sản xuất")
    says(d["D"], "Xem giá thành")
    step("Product 9W: its batches", "product-batches")

    browser.size(390, 844)
    browser.go("production-cost", d["D"])
    says("50 / 50 Nos")
    step("Phone width", "phone", page_wider_than_screen=browser.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1"))
    tall(1100)

    # Who may see it
    browser.sign_in("auditor")
    browser.go("production-cost", d["D"])
    says("50 / 50 Nos")
    step("The Auditor sees the cost", "auditor")
    for user in ("planner", "warehouse"):
        browser.evaluate("localStorage.clear()")  # Desk keeps the empty page of the user before in this browser.
        browser.sign_in(user)
        answer = browser.evaluate(f"fetch({json.dumps(API + 'get_cost?work_order=' + d['D'])}).then(async r => ({{status: r.status, body: await r.text()}}))")
        assert answer["status"] == 403 and "219219" not in answer["body"] and "10960950" not in answer["body"], answer
        other = browser.status(f"{API}get_standard?company=LED%20Manufacturing%20Demo&item=LED-DOWNLIGHT-9W")
        assert other == 403, other
        if user == "planner":
            browser.go("production-control")
            browser.press(f"Materials of {d['B']}")
            says(f"Materials of {d['B']}")
            assert not browser.has("Giá thành sản xuất")
        browser.evaluate("void frappe.set_route('production-cost'); true")
        browser.wait("!document.querySelector('#page-production-cost .led-kpi') && /permi|quyền|not found|không/i.test(document.body.innerText)", "Refused page", 20)
        step(f"The {user} is refused by the page and by the API", f"{user}-refused", status=answer["status"])
    return d


def walk(browser, steps):
    """The scenes of demo-script.md in their order, with the time that the system needs. A person did not rehearse this."""
    d, number, began = json.loads((RUNTIME / "demo.json").read_text()), 0, time.perf_counter()

    def scene(name, *texts):
        nonlocal number, began
        for text in texts:
            browser.wait(f"[...document.querySelectorAll('.page-container')].some(x => x.getClientRects().length && x.innerText.includes({json.dumps(text)}))", f"Not displayed: {text}", 30)
        number += 1
        spent = round(time.perf_counter() - began, 2)
        errors = browser.evaluate("window.__errors || []")
        assert not errors, errors
        browser.evaluate("window.scrollTo(0, 0)")
        time.sleep(.4)
        picture = f"demo-{number:02d}.png"
        browser.screenshot(picture)
        steps.append({"scene": name, "system_seconds": spent, "shown": texts, "picture": picture})
        print("OK", number, name, spent, flush=True)
        began = time.perf_counter()

    side = lambda label: f"[...document.querySelectorAll('.body-sidebar a, .standard-sidebar-item a')].filter({f006.VISIBLE}).find(a => a.innerText.trim() === {json.dumps(label)})"
    browser.size(1440, 1000)
    browser.sign_in("manager")
    began = time.perf_counter()
    browser.go("production-control")
    scene("Production Control", d["B"])
    browser.click(side("Giá thành sản xuất"), "Production Cost in the sidebar")
    browser.wait("document.body.innerText.includes('Chọn thành phẩm để xem định mức')", "Production Cost page")
    choose = lambda value: browser.evaluate(f"""(el => {{ el.focus(); el.value = {json.dumps(value)}; el.dispatchEvent(new Event('change', {{bubbles: true}})); el.blur(); return true; }})([...document.querySelectorAll('input[data-fieldname=work_order]')].find({f006.VISIBLE}))""")
    choose(d["D"])
    scene("Batch D: summary", "50 / 50 Nos", "215,695", "219,219", "+3,524")
    browser.press("Định mức")
    browser.size(1440, 1500)
    scene("Batch D: where the standard comes from", "Một sản phẩm đáng ra tốn bao nhiêu", "720")
    browser.press("Chênh lệch")
    browser.size(1440, 1700)
    scene("Batch D: the differences and the two views", "+84,200", "+84,000", "+168,200", "36,000", "37,200")
    browser.press("Nguồn số liệu")
    browser.size(1440, 1300)
    scene("Batch D: the documents", d["D_made"][1])
    browser.press(d["D_made"][1])
    browser.wait(f"window.cur_frm?.docname === {json.dumps(d['D_made'][1])}", "Stock Entry opens")
    time.sleep(1)
    row = browser.evaluate("(r => [r.item_code, r.qty, r.basic_rate])(cur_frm.doc.items.find(i => i.item_code === 'RM-ALUMINUM-HOUSING'))")
    assert row == ["RM-ALUMINUM-HOUSING", 22, 43500], row
    # ERPNext tells a Production Manager that Stock Settings are closed. The presenter closes that message.
    told = browser.evaluate("[...document.querySelectorAll('.modal.show')].map(x => x.innerText.trim()).join(' ')")
    if told:
        browser.click("document.querySelector('.modal.show .btn-modal-close, .modal.show [data-dismiss=modal]')", "Close the native message")
        browser.wait("!document.querySelector('.modal.show')", "Message closed")
    scene("Native Stock Entry: 22 housings for 20 lamps", "22")
    steps[-1]["native_message"] = told
    browser.go("production-control")
    browser.press(f"Materials of {d['B']}")
    browser.press("Giá thành sản xuất")
    browser.size(1440, 2650)
    scene("Order B: not conclusive", "100 / 320 Nos", "Chưa kết luận", "9,739,812.5", "13,380,000")
    return d


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--walk", action="store_true", help="follow demo-script.md instead of the full check")
    parser.add_argument("--output", type=Path, required=True)
    options = parser.parse_args()
    f006.f005.base.OUTPUT = options.output / "screenshots"
    f006.f005.base.OUTPUT.mkdir(parents=True, exist_ok=True)
    steps, outcome = [], {"site": "led-f009-demo.localhost", "synthetic_data": True, "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    with tempfile.TemporaryDirectory(prefix="f009-browser-", ignore_cleanup_errors=True) as profile:
        process = subprocess.Popen(["/usr/bin/chromium-headless-shell", "--no-sandbox", "--disable-dev-shm-usage", "--remote-debugging-port=0", f"--user-data-dir={profile}",
            "--disable-background-networking", "--no-first-run", "--window-size=1440,1100", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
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
                browser = f006.Browser(socket)
                browser.call("Page.enable")
                try:
                    outcome["identities"] = (walk if options.walk else run)(browser, steps)
                    outcome["result"] = "passed"
                except Exception as error:
                    outcome.update({"result": "failed", "error": f"{type(error).__name__}: {error}"[:900]})
                    with suppress(Exception):
                        outcome.update({"page": browser.evaluate("(document.body.innerText || '').slice(0, 3000)"), "console_errors": browser.evaluate("window.__errors || []")})
                        browser.screenshot("failed.png")
        finally:
            if process.poll() is None:
                with suppress(ProcessLookupError):
                    os.killpg(process.pid, signal.SIGTERM)
                process.wait(timeout=8)
            outcome["steps"] = steps
            (options.output / ("demo-walkthrough.json" if options.walk else "browser-journey.json")).write_text(json.dumps(outcome, indent=2, ensure_ascii=False, default=str) + "\n")
    print(outcome["result"], outcome.get("error", ""), json.dumps(outcome.get("console_errors", "")), outcome.get("page", "")[:1500])
    if outcome["result"] != "passed":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
