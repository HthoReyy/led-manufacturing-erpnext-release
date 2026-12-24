"""The whole flow with the rules of Feature 012, with real mouse clicks, in Vietnamese, by three people. It changes data: restore the demo
copy afterwards.

    python specs/012-theory-alignment/browser/journey.py OUTPUT_FOLDER
    python scripts/demo_site.py restore demo

The browser helper is the one of Feature 010. Pictures named like those of the user guide replace them when copied to docs/images.
Compared with Feature 011 it also reads the 14-day error, the safety stock by equation (5), the holding cost of levelling and the
on-time rate that joins the entered rate with the deliveries.
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "010-quarterly-production-planning/browser"))

from browser import Browser  # noqa: E402

PLANNER, MANAGER, BUYER = (f"{name}@led.example" for name in ("kehoach", "quanly", "muahang"))
RUNNING, APPROVED, DRAFT = "LED-PLAN-2026-001", "LED-PLAN-2026-002", "LED-PLAN-2026-003"
TABS = {"overview": ("Tổng quan", "Các mốc thời gian"), "forecast": ("1. Dự báo bán", "Dự báo từng tuần"), "production": ("2. Sản lượng", "Lô sản xuất"),
        "purchasing": ("3. Vật tư và nhà cung cấp", "Tổng cho từng vật tư"), "control": ("4. Điều hành sản xuất", "Tải máy theo tuần"), "cost": ("5. Giá thành lô", "Giá thành từng lô")}


def step(name, started=None):
    print("OK", name, f"{time.time() - started:.1f} s" if started else "", flush=True)


def answer(b, values, button):
    """Fills the open dialog of the page and presses its button."""
    b.until("Boolean(window.cur_dialog && cur_dialog.display)", "dialog")
    time.sleep(.4)
    b.js(f"cur_dialog.set_values({json.dumps(values)})")
    time.sleep(.3)
    b.click(button, ".modal.show")


with Browser(int(sys.argv[2]) if len(sys.argv) > 2 else 9311, sys.argv[1]) as b:
    b.login(PLANNER)
    b.go("app/led-planner", "Các mốc thời gian")
    step("opens the running quarter")

    # Forecast: the 14-day error of the paper, by day and week, demand pattern and the warning for irregular demand
    b.go(f"app/led-planner/{DRAFT}/forecast", "Dự báo từng tuần", "Kiểu nhu cầu", "nhu cầu 14 ngày; theo ngày")
    b.picture("2-forecast")
    b.click("LED Industrial Custom Luminaire")
    b.says("Kiểu nhu cầu: Thất thường")
    b.picture("22-lumpy")
    step("forecast by week and the irregular product")

    # Production: safety stock by equation (5), levelling limited by holding cost, and the rule of the plan
    b.go(f"app/led-planner/{DRAFT}/production", "Lô sản xuất", "Đổi cách tính tồn an toàn", "theo công thức (5) của bài báo PPC-WLS",
         "chi phí giữ hàng (20%/năm)")
    b.picture("3-production")
    b.click("Đổi cách tính tồn an toàn")
    b.says("Tồn an toàn của mọi sản phẩm")
    b.picture("23-safety-rule", full=False)
    answer(b, {"method": "Service level", "service_level": 98}, "Tính")
    b.says("Tồn an toàn cho mức phục vụ 98%", "Phân vị 98%")
    step("planner raises the service level to 98%")
    b.click("Sửa tồn đầu kỳ")
    answer(b, {"quantity": 40, "reason": "Kiểm kê kho ngày 23/12"}, "Lưu")
    b.says("Người dùng nhập")
    step("planner enters a counted opening stock with its reason")

    # Purchasing: safety stock of materials, price breaks, measured on-time rate, reason of a choice (US7)
    b.click(TABS["purchasing"][0])
    b.says("Có thể tạo đơn sau khi duyệt", "Tồn an toàn")
    b.click("So sánh")
    b.says("Đánh giá", "tính như 10 lần giao hàng", "chi phí giữ phần mua thêm")
    b.picture("10-suppliers", full=False)
    b.click("Chọn", ".modal.show")
    answer(b, {"reason": "Giao nhanh hơn trước Tết"}, "Chọn")
    b.says("Người dùng chọn")
    step("planner compares and changes a supplier with a reason")
    b.go(f"app/led-plan/{DRAFT}", "Giao nhanh hơn trước Tết", "Kiểm kê kho ngày 23/12")
    b.js("[...document.querySelectorAll('.timeline-item')].find(x => x.innerText.includes('Kiểm kê kho ngày 23/12'))?.scrollIntoView({block: 'center'})")
    b.picture("24-timeline", full=False)
    step("both reasons are in the timeline of the plan")

    b.login(MANAGER)
    b.go(f"app/led-planner/{DRAFT}/overview", "Duyệt kế hoạch", "Các sản phẩm")
    b.click("Duyệt kế hoạch", ".page-head")
    b.confirm()
    b.says("Đã duyệt")
    step("manager approves")

    b.login(BUYER)
    b.go(f"app/led-planner/{DRAFT}/production", "Lô sản xuất")
    b.says("Chỉ người lập kế hoạch và quản lý tạo được Lệnh sản xuất.")
    step("buyer sees why there is no button for Work Orders")
    b.go(f"app/led-planner/{DRAFT}/purchasing", "Tổng cho từng vật tư")
    b.click("Tạo Đơn mua hàng nháp")
    b.says("PUR-ORD-", seconds=20)
    b.says("Mọi lần giao đã có Đơn mua hàng.")
    b.picture("12-orders")
    step("buyer creates the Purchase Orders; then every delivery has one")

    # In-period tracking of the running quarter (US11)
    b.go(f"app/led-planner/{RUNNING}/forecast", "So với đơn đã nhận")
    started = time.time()
    b.click("So với đơn đã nhận")
    b.says("Tồn cuối kỳ: theo kế hoạch / dự kiến lúc này", seconds=60)
    b.picture("25-tracking")
    step("buyer compares the running quarter with the orders received", started)

    b.login(MANAGER)
    b.go(f"app/led-planner/{DRAFT}/production", "Lô sản xuất")
    create = b.js("[...document.querySelectorAll('button')].map(x => x.innerText.trim()).find(t => /^Tạo \\d+ Lệnh sản xuất nháp$/.test(t))")
    b.click(create)
    b.says("MFG-WO-", seconds=20)
    b.says("Mọi lô đã có Lệnh sản xuất.")
    step(f"manager: {create}; then every lot has one")
    b.go(f"app/led-planner/{APPROVED}/control", "Tải máy theo tuần")
    started = time.time()
    b.click("So sánh phương án")
    b.says("Khuyên dùng")
    step("four responses to a breakdown of seven days", started)
    b.picture("13-responses")
    b.click("Áp dụng")
    b.confirm()
    b.says("Gỡ")
    step("manager applies a response")
    b.click("Gỡ")
    b.confirm()
    b.says("Chưa ghi sự cố nào")
    step("manager removes the event")

    # Cost with lost units and added costs (US10)
    b.go(f"app/led-planner/{RUNNING}/cost", "Vì sao chi phí thực tế khác chuẩn", "Hao hụt")
    b.picture("16-cost")
    b.click("Chi tiết")
    b.says("Do lượng dùng")
    b.picture("17-cost-detail", full=False)
    step("cost of a lot")
    for number, (key, (tab, text)) in enumerate(TABS.items(), 1):
        b.go(f"app/led-planner/{APPROVED}/{key}", text)
        if key in ("overview",):
            b.picture(f"{number}-{key}")
    b.size(390, 844, mobile=True)
    b.go(f"app/led-planner/{APPROVED}/overview", "Các mốc thời gian")
    b.picture("19-phone", full=False)
    b.size()
    b.js("document.documentElement.setAttribute('data-theme', 'dark')")
    b.click(TABS["forecast"][0])
    b.says("Dự báo từng tuần")
    b.picture("20-dark")
    assert not b.errors, b.errors
    step("every step, phone and dark theme without a script error")
