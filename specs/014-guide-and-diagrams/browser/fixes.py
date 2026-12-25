"""The four corrections of 2026-12-25 on the page and in ERPNext. It changes the demo: `scripts/demo_site.py restore demo` afterwards.

    python specs/014-guide-and-diagrams/browser/fixes.py OUTPUT_FOLDER
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "010-quarterly-production-planning/browser"))
from browser import Browser  # noqa: E402

RUNNING, NEXT, DRAFT = "LED-PLAN-2026-001", "LED-PLAN-2026-002", "LED-PLAN-2026-003"
TILE = "[...document.querySelectorAll('.led-tile')].find(t => t.innerText.includes('Đã đặt mua')).querySelector('.led-tile-value').innerText"
results = []


def check(what, good, seen=""):
    results.append(bool(good))
    print("ok  " if good else "FAIL", what, seen, flush=True)


def text(b):
    return b.js("document.querySelector('.led-planner').innerText")


def buttons(b):
    return b.js("[...document.querySelectorAll('.led-planner button')].filter(x => x.getClientRects().length).map(x => x.innerText.trim())")


def drafts(b, field):
    """A draft order of the plan, read by the page itself."""
    view = b.js(f"frappe.xcall('led_planning.api.view', {{name: '{NEXT}'}}, 'GET')")
    names = view["purchase_orders" if field == "purchase_order" else "work_orders"]
    return sorted(name for name, order in names.items() if order["docstatus"] == 0)


def recreate(b, step, title, doctype, field, button, note):
    b.go(f"app/led-planner/{NEXT}/{step}", title)
    before = b.js(TILE) if step == "purchasing" else None
    old = drafts(b, field)[0]
    b.js(f"frappe.xcall('frappe.desk.form.save.discard', {{doctype: '{doctype}', name: '{old}'}}).then(() => 1)")
    b.go(f"app/led-planner/{NEXT}/{step}", title)
    time.sleep(1)
    found = next((x for x in buttons(b) if x.startswith(button[0]) and x.endswith(button[1])), None)
    check(f"{doctype}: the page offers to create a discarded order again", found, found or "")
    check(f"{doctype}: the page does not say that every order exists", note not in text(b))
    if before:
        check("a discarded Purchase Order is not in Already ordered", b.js(TILE) == before, f"{before} -> {b.js(TILE)}")
    if found:
        b.click(found)
        b.until(f"document.querySelector('.led-planner').innerText.includes({json.dumps(note)})", "all orders exist", 30)
        check(f"{doctype}: created again", old not in drafts(b, field))


def main():
    with Browser(9360, sys.argv[1]) as b:
        b.login("muahang@led.example")
        recreate(b, "purchasing", "Các đợt giao", "Purchase Order", "purchase_order", ("Tạo Đơn mua hàng nháp", ""), "Mọi lần giao đã có Đơn mua hàng")
        b.login("kehoach@led.example")
        recreate(b, "production", "Lô sản xuất", "Work Order", "work_order", ("Tạo", "Lệnh sản xuất nháp"), "Mọi lô đã có Lệnh sản xuất")

        b.go(f"app/led-planner/{RUNNING}/cost", "Giá thành từng lô")
        while "Xem thêm" in buttons(b):
            b.click("Xem thêm")
        costs = b.js(f"frappe.xcall('led_planning.api.lot_costs', {{name: '{RUNNING}'}}, 'GET')")
        orders = b.js("frappe.db.get_list('Work Order', {filters: {status: 'In Process'}, limit: 0}).then(r => r.map(x => x.name))")
        rows = b.js("[...document.querySelectorAll('.led-planner tr')].filter(r => r.innerText.includes('Thực tế đến nay')).map(r => r.cells[0].innerText.trim())")
        running = [lot["lot"] for lot in costs if lot["work_order"] in orders and lot["recorded"]]
        check("only lots still running are shown as recorded so far", sorted(rows) == sorted(running), str(rows))

        b.go(f"app/led-plan/{DRAFT}")
        b.until("cur_frm && cur_frm.doc.name === '%s'" % DRAFT, "plan document")
        time.sleep(1)
        menu = b.js("[...document.querySelectorAll('.page-head .dropdown-menu li, .page-head .es-menu__item, .page-head .menu-item-label')].map(x => x.textContent.trim().replace(/\\s+/g, ' '))")
        words = b.js("[__('Delete'), __('Delete', null, 'Button in list view actions menu')]")
        check("Delete is Xóa", words == ["Xóa", "Xóa"], f"{words} {[m for m in menu if 'mặc định' in m or 'Xóa' in m]}")

        order = drafts(b, "work_order")[0]
        b.go(f"app/work-order/{order}")
        b.until(f"cur_frm && cur_frm.doc.name === '{order}'", "work order")
        time.sleep(1)
        b.click("Gửi", ".page-head")
        b.confirm()
        time.sleep(2)
        card = b.js(f"frappe.db.get_list('Job Card', {{filters: {{work_order: '{order}'}}, order_by: 'creation asc'}}).then(r => r[0].name)")
        b.go(f"app/job-card/{card}")
        b.until(f"cur_frm && cur_frm.doc.name === '{card}'", "job card")
        time.sleep(1)
        b.click("Bắt đầu công việc")
        b.until("Boolean(document.querySelector('.modal.show input'))", "employee question")
        time.sleep(.6)
        b.js("document.querySelector('.modal.show input').focus(); 1")
        time.sleep(1.5)
        names = b.js("[...document.querySelectorAll('.modal.show .awesomplete [role=option]')].map(x => x.innerText.trim().replace(/\\s+/g, ' '))")
        b.picture("employees", full=False)
        people = [n for n in names if "HR-EMP" in n]
        check("Start Job lists employees", people, str(names[:4]))
        if people:
            spot = b.js("(() => { const r = [...document.querySelectorAll('.modal.show .awesomplete [role=option]')].find(x => x.innerText.includes('HR-EMP')).getBoundingClientRect(); return {x: r.x + 30, y: r.y + r.height / 2}; })()")
            for kind in ("mouseMoved", "mousePressed", "mouseReleased"):
                b.send("Input.dispatchMouseEvent", type=kind, x=spot["x"], y=spot["y"], button="none" if kind == "mouseMoved" else "left", clickCount=int(kind != "mouseMoved"))
            time.sleep(1)
            b.js("document.querySelector('.modal.show .btn-modal-primary, .modal.show .btn-primary').click(); 1")
            time.sleep(3)
            state = b.js("({status: cur_frm.doc.status, people: cur_frm.doc.time_logs.map(t => t.employee)})")
            check("the job runs for the chosen employee", state["status"] == "Work In Progress" and state["people"][0], str(state))
            b.picture("running", full=False)
            b.click("Hoàn thành Công việc")
            b.until("Boolean(document.querySelector('.modal.show'))", "completion question")
            time.sleep(1)
            b.picture("complete", full=False)
            b.js("document.querySelector('.modal.show .btn-modal-primary, .modal.show .btn-primary').click(); 1")
            time.sleep(3)
            state = b.js("({done: cur_frm.doc.total_completed_qty, all: cur_frm.doc.for_quantity, end: cur_frm.doc.time_logs[0].to_time})")
            check("the job is completed with its quantity", state["done"] == state["all"] and state["end"], str(state))
            b.picture("completed", full=False)
        errors = [e for e in b.errors if "play()" not in e]
        check("no error of the page", not errors, str(errors[:3]))
    print(sum(results), "of", len(results))
    sys.exit(not all(results))


if __name__ == "__main__":
    main()
