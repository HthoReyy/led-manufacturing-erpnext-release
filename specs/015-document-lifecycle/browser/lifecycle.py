"""Approval, cancellation, closing and events on the page and on the forms. It changes the demo: `scripts/demo_site.py restore demo` afterwards.

    python specs/015-document-lifecycle/browser/lifecycle.py OUTPUT_FOLDER
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "010-quarterly-production-planning/browser"))
from browser import Browser  # noqa: E402

NEXT, DRAFT = "LED-PLAN-2026-002", "LED-PLAN-2026-003"
results = []


def check(what, good, seen=""):
    results.append(bool(good))
    print("ok  " if good else "FAIL", what, seen, flush=True)


def silent(b):
    """A refusal of the server also reaches the console as a rejected call; only what follows is an error of the page."""
    b.errors.clear()


def call(b, method, **values):
    """The answer of the server, or its message when it refuses."""
    return b.js(f"""frappe.xcall('{method}', {json.dumps(values)}).then(r => r ?? 1).catch(async () => {{
        await new Promise(done => setTimeout(done, 800));
        const text = [...document.querySelectorAll('.modal.show .modal-body')].map(x => x.innerText.trim()).join(' ');
        frappe.hide_msgprint(true); return 'REFUSED ' + text; }})""")


def form(b, path, name):
    b.go(f"app/{path}/{name}")
    b.until(f"window.cur_frm && cur_frm.doc.name === '{name}' && !cur_frm.is_new()", name)
    time.sleep(1)


def drafts(b, doctype):
    return b.js(f"frappe.db.count('{doctype}', {{filters: {{docstatus: 0}}}})")


def modal(b):
    return b.js("[...document.querySelectorAll('.modal.show')].map(x => x.innerText).join(' ')")


def main():
    with Browser(9361, sys.argv[1]) as b:
        b.login("quanly@led.example")

        # Closed: only a view, and open again
        form(b, "led-plan", NEXT)
        b.js("cur_frm.set_value('closed', 1).then(() => cur_frm.save('Update')).then(() => 1)")
        for step, title in (("purchasing", "Các đợt giao"), ("control", "Sự cố đã ghi"), ("cost", "Giá thành từng lô")):
            b.go(f"app/led-planner/{NEXT}/{step}", title)
        check("a closed plan still shows its steps", True)
        check("a closed plan creates no order", "đã đóng" in str(call(b, "led_planning.api.create_work_orders", name=NEXT)))
        form(b, "led-plan", NEXT)
        b.js("cur_frm.set_value('closed', 0).then(() => cur_frm.save('Update')).then(() => 1)")
        check("it can be opened again", b.js(f"frappe.db.get_value('LED Plan', '{NEXT}', 'closed').then(r => r.message.closed)") == 0)

        # An outdated draft
        before = [drafts(b, "Purchase Order"), drafts(b, "Work Order")]
        order = b.js(f"frappe.xcall('led_planning.api.view', {{name: '{NEXT}'}}, 'GET').then(v => Object.values(v.purchase_orders).find(o => o.docstatus === 0).name)")
        form(b, "purchase-order", order)
        b.js("frappe.model.set_value(cur_frm.doc.items[0].doctype, cur_frm.doc.items[0].name, 'qty', cur_frm.doc.items[0].qty + 3000).then(() => cur_frm.save()).then(() => 1)")
        b.go(f"app/led-planner/{DRAFT}/overview", "Cần chú ý")
        b.click("Duyệt kế hoạch", ".page-head")
        time.sleep(.6)
        b.click("Có")
        b.until("[...document.querySelectorAll('.modal.show')].some(x => x.innerText.includes('Hãy bấm Tính lại'))", "refusal of the outdated draft", 40)
        b.picture("outdated", full=False)
        check("an outdated draft is refused with the reason", "dòng vật tư nay khác" in modal(b), modal(b).replace("\n", " ")[:170])
        silent(b)
        call(b, "led_planning.api.calculate", name=DRAFT)
        call(b, "led_planning.api.approve", name=DRAFT)
        check("after a new calculation it is approved", b.js(f"frappe.db.get_value('LED Plan', '{DRAFT}', 'docstatus').then(r => r.message.docstatus)") == 1)

        # Cancel with drafts
        made = [len(call(b, f"led_planning.api.create_{kind}_orders", name=DRAFT)) for kind in ("purchase", "work")]
        check("drafts were created", drafts(b, "Purchase Order") == before[0] + made[0] and drafts(b, "Work Order") == before[1] + made[1], str(made))
        for answer in ("Không", "Có"):
            form(b, "led-plan", DRAFT)
            b.js("cur_frm.savecancel(); 1")
            b.until("[...document.querySelectorAll('.modal.show')].length > 0", "first question")
            time.sleep(.8)
            b.click("Có")
            b.until("[...document.querySelectorAll('.modal.show')].some(x => x.innerText.includes('sẽ bị xóa'))", "question about the drafts")
            time.sleep(.8)
            if answer == "Không":
                b.picture("cancel", full=False)
                check("the question names the number of drafts", f"{made[0]} Đơn mua hàng nháp và {made[1]} Lệnh sản xuất nháp" in modal(b), modal(b).replace("\n", " ")[:150])
            b.click(answer)
            time.sleep(1)
            if answer == "Không":
                check("No changes nothing", drafts(b, "Work Order") == before[1] + made[1] and b.js("cur_frm.doc.docstatus") == 1)
        b.until("cur_frm.doc.docstatus === 2", "cancelled plan", 60)
        check("the drafts went with the plan", [drafts(b, "Purchase Order"), drafts(b, "Work Order")] == before)

        # Amend button, saved and calculated
        b.js("cur_frm.amend_doc(); 1")
        b.until("cur_frm.is_new() && cur_frm.doc.amended_from", "amended plan")
        b.js("cur_frm.save().then(() => 1)")
        b.until("!cur_frm.is_new()", "saved amended plan", 40)
        name = b.js("cur_frm.doc.name")
        call(b, "led_planning.api.calculate", name=name)
        call(b, "led_planning.api.approve", name=name)
        check("the amended plan creates its own orders", len(call(b, "led_planning.api.create_purchase_orders", name=name)) == made[0], name)

        # Cancel an order, create it again, then amend the old one
        form(b, "purchase-order", order)
        b.js("cur_frm.save('Submit').then(() => 1)")
        b.until("cur_frm.doc.docstatus === 1", "submitted order", 30)
        call(b, "frappe.desk.form.save.cancel", doctype="Purchase Order", name=order)
        again = call(b, "led_planning.api.create_purchase_orders", name=NEXT)
        form(b, "purchase-order", order)
        b.js("cur_frm.amend_doc(); 1")
        b.until("cur_frm.is_new() && cur_frm.doc.amended_from", "amended order")
        time.sleep(1)
        b.js("cur_frm.save().catch(() => 1); 1")
        b.until("[...document.querySelectorAll('.modal.show')].some(x => x.innerText.includes('thay cho'))", "refused amendment", 30)
        b.picture("amend", full=False)
        check("a second order for the same need is refused", again[0] in modal(b), modal(b).replace("\n", " ")[:170])
        b.js("frappe.hide_msgprint(true); 1")
        check("no error before the refused amendment", all(e in ("Object", "error") or "play()" in e for e in b.errors) and len([e for e in b.errors if "play()" not in e]) <= 1, str(b.errors[:3]))
        silent(b)

        # An event on its form
        day = b.js("frappe.datetime.add_days(frappe.datetime.get_today(), 1)")
        event = call(b, "led_planning.api.apply_response", name=NEXT, response="none",
                     event={"kind": "Breakdown", "workstation": "Final Assembly Bench 2", "from_date": day, "to_date": b.js(f"frappe.datetime.add_days('{day}', 13)")})
        finish = lambda: b.js(f"frappe.db.get_doc('LED Plan', '{NEXT}').then(d => d.lots.map(l => l.expected_finish).join())")
        disturbed = finish()
        form(b, "led-production-event", event)
        b.js("cur_frm.set_value('status', 'Cancelled').then(() => cur_frm.save()).then(() => 1)")
        time.sleep(1)
        check("an event cancelled on its form moves the lots back", finish() != disturbed)
        errors = [e for e in b.errors if "play()" not in e]
        check("no error of the page", not errors, str(errors[:3]))
    print(sum(results), "of", len(results))
    sys.exit(not all(results))


if __name__ == "__main__":
    main()
