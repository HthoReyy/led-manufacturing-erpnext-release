"""The whole flow with real mouse clicks, in Vietnamese, by three people. It changes data: restore the demo copy afterwards.

    python specs/010-quarterly-production-planning/browser/journey.py OUTPUT_FOLDER
"""
import sys
import time

from browser import Browser

PLANNER, MANAGER, BUYER = (f"{name}@led.example" for name in ("kehoach", "quanly", "muahang"))
TABS = {"overview": ("Tổng quan", "Các mốc thời gian"), "forecast": ("1. Dự báo bán", "Dự báo từng ngày"), "production": ("2. Sản lượng", "Lô sản xuất"),
        "purchasing": ("3. Vật tư và nhà cung cấp", "Tổng cho từng vật tư"), "control": ("4. Điều hành sản xuất", "Tải máy theo tuần"), "cost": ("5. Giá thành lô", "Giá thành từng lô")}


def step(name, started=None):
    print("OK", name, f"{time.time() - started:.1f} s" if started else "", flush=True)


with Browser(int(sys.argv[2]) if len(sys.argv) > 2 else 9310, sys.argv[1]) as b:
    b.login(PLANNER)
    b.go("app/led-planner", "Các mốc thời gian")
    step("opens the running quarter")
    b.go("app/led-planner/LED-PLAN-2026-003/overview", "Nháp", "Tính lại")
    assert not b.js("[...document.querySelectorAll('button')].some(x => x.getClientRects().length && x.innerText.trim() === 'Duyệt kế hoạch')"), "A planner must not see Approve"
    b.click("3. Vật tư và nhà cung cấp")
    b.says("Có thể tạo đơn sau khi duyệt")
    b.click("So sánh")
    b.says("Nhà cung cấp Aluminum Heat Sink", "Đánh giá")
    b.picture("10-suppliers", full=False)
    b.click("Chọn", ".modal.show")
    b.says("Người dùng chọn")
    step("planner compares and changes a supplier")
    b.js("(() => { document.querySelector('.menu-btn-group button')?.click(); })()")
    b.js("[...document.querySelectorAll('.menu-btn-group a')].find(x => x.innerText.includes('Kế hoạch mới')).click()")
    b.until("Boolean(window.cur_dialog && cur_dialog.fields_dict.plan_date)", "new plan dialog")
    time.sleep(.5)
    b.js("(() => { const d = cur_dialog; d.set_values({plan_name: 'Quý 3/2027', from_date: '2027-07-01', to_date: '2027-09-30'}); })()")
    time.sleep(.5)
    b.picture("11-new-plan", full=False)
    started = time.time()
    b.click("Tạo và tính", ".modal.show")
    b.until("frappe.get_route()[1] === 'LED-PLAN-2026-004'", "new plan", 20)
    b.says("Các mốc thời gian")
    step("planner makes a new plan", started)

    b.login(MANAGER)
    b.go("app/led-planner/LED-PLAN-2026-003/overview", "Duyệt kế hoạch", "Mọi vật tư")
    b.click("Duyệt kế hoạch", ".page-head")
    b.confirm()
    b.says("Đã duyệt")
    step("manager approves")
    b.click(TABS["production"][0])
    b.says("Lô sản xuất")
    b.click("Tạo 39 Lệnh sản xuất nháp")
    b.says("MFG-WO-", seconds=20)
    step("manager creates the Work Orders")

    b.login(BUYER)
    b.go("app/led-planner/LED-PLAN-2026-003/purchasing", "Tổng cho từng vật tư")
    b.click("Tạo Đơn mua hàng nháp")
    b.says("PUR-ORD-", seconds=20)
    b.picture("12-orders")
    step("buyer creates the Purchase Orders")

    b.login(MANAGER)
    b.go("app/led-planner/LED-PLAN-2026-002/control", "Tải máy theo tuần")
    started = time.time()
    b.click("So sánh phương án")
    b.says("Khuyên dùng")
    step("four responses to a breakdown of seven days", started)
    b.picture("13-responses")
    started = time.time()
    b.click("Tìm ngày bảo trì tốt nhất")
    b.says("Dùng ngày này", seconds=20)
    step("best maintenance dates", started)
    b.picture("14-maintenance", full=False)
    b.click("Dùng ngày này")
    b.click("So sánh phương án")
    b.says("Khuyên dùng")
    b.click("Áp dụng")
    b.confirm()
    b.says("Bảo trì", "Gỡ")
    b.picture("15-applied")
    step("manager applies a response")
    b.click("Gỡ")
    b.confirm()
    b.says("Chưa ghi sự cố nào")
    step("manager removes the event")
    b.go("app/led-planner/LED-PLAN-2026-001/cost", "Vì sao chi phí thực tế khác chuẩn")
    b.picture("16-cost")
    b.click("Chi tiết")
    b.says("Do lượng dùng")
    b.picture("17-cost-detail", full=False)
    step("cost of a lot")
    for number, (key, (tab, text)) in enumerate(TABS.items(), 1):
        b.go(f"app/led-planner/LED-PLAN-2026-002/{key}", text)
        b.picture(f"{number}-{key}")
    b.go("app/led-plan/LED-PLAN-2026-002", "Mở bảng kế hoạch")
    b.picture("21-document", full=False)
    b.go("app/led-planning", "Bảng kế hoạch")
    b.picture("18-workspace", full=False)
    b.size(390, 844, mobile=True)
    b.go("app/led-planner/LED-PLAN-2026-002/overview", "Các mốc thời gian")
    b.picture("19-phone", full=False)
    b.size()
    b.js("document.documentElement.setAttribute('data-theme', 'dark')")
    b.click(TABS["forecast"][0])
    b.says("Dự báo từng ngày")
    b.picture("20-dark")
    assert not b.errors, b.errors
    step("every step, workspace, phone and dark theme without a script error")
