"""Numbered pictures of the guide (docs/HUONG_DAN_SU_DUNG.md). A number in a picture is a number in the table below it.

    python pictures.py OUTPUT_FOLDER [plan draft new run buy make]

The groups can run at the same time. Only `make` changes the demo: it finishes one draft Work Order. Run it last, then
`scripts/demo_site.py restore demo`.
"""
import base64
import io
import json
import sys
import time
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "010-quarterly-production-planning/browser"))
from browser import BASE, Browser  # noqa: E402

RUNNING, NEXT, DRAFT = "LED-PLAN-2026-001", "LED-PLAN-2026-002", "LED-PLAN-2026-003"
LOT, LOT_ORDER = "W10-LED-DOWNLIGHT-9W", "MFG-WO-2026-00032"
SCALE = 1.5

HELPERS = r"""
document.getElementById('guide-style')?.remove();
document.head.insertAdjacentHTML('beforeend', `<style id="guide-style">
    .guide-room .led-table th, .guide-room .led-formula > div { padding-top: 32px !important; }
    .guide-alone .body-sidebar-container, .guide-alone .layout-side-section, .guide-alone .form-footer { display: none !important; }
    .guide-alone .led-planner { padding: 0 24px 24px 30px; }
</style>`);
window.guide = {
    seen: x => x.getClientRects().length > 0,
    root: () => [...document.querySelectorAll('.modal.show')].pop() || document.body,
    // "Text": the smallest visible element with this text. "Text#2": the second one. "Text*": starts with it. "~Text": contains it. "css:...": a selector. "in:...": the words inside a selector.
    find(what) {
        const css = what.match(/^(css|in):(.*)$/s);
        if (css) return [...document.querySelectorAll(css[2])].find(this.seen);
        const [, some, text, start, , nth] = what.match(/^(~)?(.*?)(\*)?(#(\d+))?$/s);
        const same = x => { const t = (x.innerText || '').trim().replace(/\s+/g, ' '); return some ? t.includes(text) : start ? t.startsWith(text) : t === text; };
        const hits = [...this.root().querySelectorAll('*')].filter(x => this.seen(x) && same(x) && ![...x.children].some(same));
        return hits[(nth || 1) - 1];
    },
    section(title) { return [...document.querySelectorAll('.led-section')].find(x => this.seen(x) && x.querySelector('h4')?.innerText.trim() === title); },
    box(what) {
        const node = this.find(what);
        if (!node || what.startsWith('css:')) return node?.getBoundingClientRect();
        const words = document.createRange();
        words.selectNodeContents(node);
        return words.getBoundingClientRect();
    },
    marks(list) {
        document.querySelectorAll('.guide-mark').forEach(x => x.remove());
        const room = list.some(([, , side]) => side === 'top');
        document.body.classList.toggle('guide-room', room);
        return list.filter(([number, what, side]) => {
            const r = this.box(what);
            if (!r) return true;
            const size = 22, middle = r.y + r.height / 2 - size / 2, words = side === 'top' ? this.box(what.replace('css:', 'in:')) : r;
            const [x, y] = {left: [r.x - size - 6, middle], right: [r.right + 6, middle], top: [(words.width ? words.x + words.width / 2 : r.x + r.width / 2) - size / 2, r.y + 5], corner: [r.x - 11, r.y - 11], end: [r.right - 11, r.y - 11]}[side || 'corner'];
            const dot = document.createElement('div');
            dot.className = 'guide-mark';
            dot.textContent = number;
            dot.style.cssText = `position:absolute;z-index:99999;left:${Math.max(2, x) + scrollX}px;top:${Math.max(2, y) + scrollY}px;width:${size}px;height:${size}px;border-radius:50%;background:#c92a2a;color:#fff;` +
                `font:700 12px/${size}px Inter,sans-serif;text-align:center;box-shadow:0 0 0 2px #fff;pointer-events:none`;
            document.body.append(dot);
            return false;
        }).map(([number, what]) => `${number} ${what}`);
    },
    area(list, space) {
        const boxes = list.map(what => { const node = what.startsWith('section:') ? this.section(what.slice(8)) : this.find(what); if (!node) throw new Error('No area: ' + what); return node.getBoundingClientRect(); });
        const x = Math.min(...boxes.map(b => b.x)) - space, y = Math.min(...boxes.map(b => b.y)) - space;
        return {x: Math.max(0, x + scrollX), y: Math.max(0, y + scrollY), width: Math.max(...boxes.map(b => b.right)) + space - Math.max(0, x), height: Math.max(...boxes.map(b => b.bottom)) + space - Math.max(0, y)};
    },
};
"""


# The colours of the marks ✓ ! ✕, also half mixed with the grey behind them. Without them the reduced palette shows ! in red.
SIGNS = [colour for sign in ((0, 108, 16), (168, 107, 0), (220, 60, 61)) for colour in (sign, tuple((c + 243) // 2 for c in sign))]


def small(image):
    """The picture with 256 colours: about a third of the size."""
    count = 256 - len(SIGNS)
    colours = image.quantize(count, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).getpalette()[:3 * count]
    palette = Image.new("P", (1, 1))
    palette.putpalette(colours + [0] * (3 * count - len(colours)) + [c for sign in SIGNS for c in sign])
    return image.quantize(palette=palette, dither=Image.Dither.NONE)


class Guide(Browser):
    missing = []

    def wide(self, height=1000, width=1280):
        self.send("Emulation.setDeviceMetricsOverride", width=width, height=height, deviceScaleFactor=SCALE, mobile=False)
        time.sleep(.4)

    def open(self, path, *texts, height=1000):
        self.wide(height)
        self.go(path, *texts)
        time.sleep(1)
        self.js(HELPERS + "; 1")

    def step(self, plan, step, *texts, height=3000, alone=True):
        """A step of the plan. alone: without the menu at the left, so that the words are larger in the picture."""
        self.open(f"app/led-planner/{plan}/{step}", *texts, height=height)
        if alone:
            self.js("document.body.classList.add('guide-alone')")
            self.wide(height, 1080)
            self.click({"overview": "Tổng quan", "forecast": "1. Dự báo bán", "production": "2. Sản lượng", "purchasing": "3. Vật tư và nhà cung cấp", "control": "4. Điều hành sản xuất", "cost": "5. Giá thành lô"}[step])
            self.js("frappe.pages['led-planner'].page && 1")
            time.sleep(.5)

    def take(self, name, area, marks=(), space=14, most=None):
        """One numbered picture. area: elements that must be inside; most: the greatest height."""
        self.js(HELPERS + "; 1")
        lost = self.js(f"guide.marks({json.dumps([list(m) for m in marks])})")
        if lost:
            self.missing.append(f"{name}: {lost}")
        clip = self.js(f"guide.area({json.dumps(area)}, {space})")
        if most:
            clip["height"] = min(clip["height"], most)
        data = self.send("Page.captureScreenshot", format="png", clip={**clip, "scale": 1}, captureBeyondViewport=False)["data"]
        self.js("guide.marks([]); 1")
        image = Image.open(io.BytesIO(base64.b64decode(data))).convert("RGB")
        small(image).save(self.output / f"{name}.png", optimize=True)
        print(name, image.size, (self.output / f"{name}.png").stat().st_size // 1024, "KB", flush=True)

    def hover(self, chart, share):
        spot = self.js(f"(() => {{ const r = guide.section({json.dumps(chart)}).querySelector('.led-chart svg').getBoundingClientRect(); return {{x: r.x + r.width * {share}, y: r.y + r.height / 2}}; }})()")
        self.send("Input.dispatchMouseEvent", type="mouseMoved", x=spot["x"], y=spot["y"])
        time.sleep(.3)

    def form(self, path, *texts, height=1600, width=1080):
        """An ERPNext document without its side menus."""
        self.open(path, *texts, height=height)
        self.js("document.body.classList.add('guide-alone')")
        self.wide(height, width)
        time.sleep(.6)

    def tab(self, name):
        self.js(f"[...document.querySelectorAll('[role=tab], .nav-link')].find(x => x.innerText.trim() === {json.dumps(name)} && x.getClientRects().length).click()")
        time.sleep(.8)

    def product(self, name):
        self.click(name)
        time.sleep(.6)

    def shut(self):
        self.js("cur_dialog && cur_dialog.hide()")
        time.sleep(.6)


def plan(b):
    """The first three steps, seen by the production manager."""
    b.login("quanly@led.example")
    b.step(NEXT, "overview", "Các sản phẩm", "Cần chú ý", height=1000, alone=False)
    b.until("!document.body.innerText.includes('Đang kiểm tra giờ máy')", "attention list", 30)
    b.take("01-man-hinh-chung", ["css:body"], [(1, "Bảng kế hoạch", "right"), (2, "Chứng từ ERPNext", "right"), (3, "Đã duyệt", "right"), (4, "css:.page-form .frappe-control", "end"),
            (5, "5. Giá thành lô", "right"), (6, "css:.page-head button[aria-label=Menu], .page-head .menu-btn-group, .page-head .standard-actions button", "left"), (7, "css:.led-tile", "end"), (8, "Các mốc thời gian", "right"), (9, "Cần chú ý", "right"),
            (10, "Các sản phẩm", "right")], space=0, most=880)
    b.step(NEXT, "overview", "Các sản phẩm", height=1100)
    b.until("!document.body.innerText.includes('Đang kiểm tra giờ máy')", "attention list", 30)
    b.take("03-tong-quan-the", ["css:.led-tiles", "section:Các mốc thời gian"], [(n + 1, f"css:.led-tile:nth-child({n + 1})") for n in range(4)] + [(n + 5, f"in:.led-timeline li:nth-child({n + 1}) b", "right") for n in range(5)])
    b.take("04-tong-quan-chu-y", ["section:Cần chú ý"], [(1, "css:.led-section:nth-of-type(2) .led-badge", "left"), (2, "Xem", "right"), (3, "~Driver Assembly Bench 1 thiếu", "left"), (4, "~đơn vị được làm sớm", "left")], space=30)
    b.take("05-tong-quan-san-pham", ["section:Các sản phẩm"], [(n + 1, f"css:.led-section:last-child th:nth-child({n + 1})", "top") for n in range(8)])

    b.step(NEXT, "forecast", "Số bán từng ngày")
    b.product("LED Downlight 9W")
    b.take("06-du-bao-the", ["css:.led-choices", "css:.led-tiles", "section:Kiểu nhu cầu: Đều"], [(1, "css:.led-choices button[aria-pressed=true]", "end"), *[(n + 2, f"css:.led-tile:nth-child({n + 1})", "end") for n in range(4)],
            (6, "Kiểu nhu cầu: Đều", "right"), (7, "Số ngày trung bình giữa hai đơn*", "left")], space=28)
    b.hover("Số bán từng ngày", .72)
    b.take("07-du-bao-bieu-do", ["section:Số bán từng ngày"], [(1, "css:.led-legend span:nth-child(1)", "left"), (2, "css:.led-legend span:nth-child(2)", "right"), (3, "css:.led-chart svg text", "left"), (4, "css:.led-tip", "end"),
            (5, "Biểu đồ bỏ qua các ngày*", "right"), (6, "~Trong 84 ngày", "right")], space=28)
    b.take("08-du-bao-bang", ["section:Dự báo từng tuần"], [(1, "Tuần", "right"), (2, "css:.led-section:nth-of-type(3) th:nth-child(2)", "end")], most=300)
    b.product("LED Industrial Custom Luminaire")
    b.take("09-du-bao-that-thuong", ["section:Kiểu nhu cầu: Thất thường", "section:Số bán từng ngày"], [(1, "Kiểu nhu cầu: Thất thường", "right"), (2, "~Không thể dự báo từng ngày", "right"), (3, "css:.led-legend span:nth-child(1)", "left"), (4, "~Trong 84 ngày", "left")], space=28)

    b.step(NEXT, "production", "Lô sản xuất")
    b.product("LED Downlight 9W")
    b.take("11-san-luong-cong-thuc", ["css:.led-choices", "section:Cần sản xuất bao nhiêu"], [*[(n + 1, f"css:.led-formula > div:nth-of-type({n + 1})", "top") for n in range(4)], (5, "Tồn an toàn cho mức phục vụ*", "left"), (6, "Tồn an toàn = max*", "left")], space=28)
    b.hover("Sản xuất mỗi ngày", .4)
    b.take("14-san-luong-moi-ngay", ["section:Sản xuất mỗi ngày"], [(1, "css:.led-chart svg text", "left"), (2, "css:.led-tip", "end")], space=28)
    b.hover("Tồn kho dự kiến", .5)
    b.take("15-ton-kho-du-kien", ["section:Tồn kho dự kiến"], [(1, "css:.led-legend span:nth-child(1)", "left"), (2, "css:.led-legend span:nth-child(2)", "right"), (3, "css:.led-section:nth-of-type(3) .led-tip", "end")], space=28)
    b.take("16-lo-san-xuat", ["section:Lô sản xuất"], [(1, "css:.led-section:last-child .led-section-head + .led-badge", "left"), (2, "Mọi lô đã có Lệnh sản xuất.", "left"), *[(n + 3, f"css:.led-section:last-child th:nth-child({n + 1})", "top") for n in range(6)]], most=470, space=28)

    b.step(NEXT, "purchasing", "Các đợt giao")
    b.take("17-vat-tu-the", ["css:.led-tiles", "section:Nhà cung cấp"], [*[(n + 1, f"css:.led-tile:nth-child({n + 1})", "end") for n in range(3)], (4, "Mọi lần giao đã có Đơn mua hàng.", "left"), *[(n + 5, f"css:.led-section:first-of-type th:nth-child({n + 1})", "top") for n in range(4)]])
    b.take("18-tong-vat-tu", ["section:Tổng cho từng vật tư"], [(n + 1, f"css:.led-section:nth-of-type(2) th:nth-child({n + 1})", "top") for n in range(6)], most=400)
    b.wide(3000, 1420)
    b.take("19-cac-dot-giao", ["section:Các đợt giao"], [(n + 1, f"css:.led-section:last-child th:nth-child({n + 1})", "top") for n in range(11)], most=560)


def draft(b):
    """What can be changed before the approval, and the approval itself."""
    b.login("quanly@led.example")
    b.step(DRAFT, "production", "Lô sản xuất")
    b.click("Sửa tồn đầu kỳ")
    time.sleep(1)
    b.take("12-sua-ton-dau-ky", ["css:.modal.show .modal-content"], [(1, "Tồn đầu kỳ", "right"), (2, "Lý do", "right"), (3, "css:.modal.show .btn-modal-primary, .modal.show .btn-primary", "left")], space=8)
    b.shut()
    b.click("Đổi cách tính tồn an toàn")
    time.sleep(1)
    b.take("13-doi-ton-an-toan", ["css:.modal.show .modal-content"], [(1, "Cách tính tồn an toàn", "right"), (2, "Mức phục vụ", "right"), (3, "css:.modal.show .btn-modal-primary, .modal.show .btn-primary", "left")], space=8)
    b.shut()
    b.step(DRAFT, "purchasing", "Các đợt giao")
    b.wide(1100, 1280)
    b.click("So sánh")
    time.sleep(1.5)
    b.take("20-so-sanh-nha-cung-cap", ["css:.modal.show .modal-content"], [(1, "Cần*", "right"), *[(n + 1, f"css:.modal.show th:nth-child({n})", "top") for n in range(1, 9)], (10, "css:.modal.show td button", "end")], space=8)
    b.shut()
    b.step(DRAFT, "overview", "Các sản phẩm", height=700)
    b.take("21-nut-duyet", ["css:.page-head", "css:.led-steps"], [(1, "Nháp", "right"), (2, "css:.page-head .secondary-action", "end"), (3, "css:.page-head .primary-action", "end")], space=4)
    b.form(f"app/led-plan/{DRAFT}", "Kế hoạch", height=1000)
    b.take("39-chung-tu-ke-hoach", ["css:.page-head", "css:.form-layout"], [(1, "Mở bảng kế hoạch", "end"), (2, "Thiết lập", "right"), (3, "Chi tiết", "right"), (4, "Đã đóng", "right"), (5, "Dự kiến bán", "right")], space=4, most=760)
    b.tab("Thiết lập")
    b.take("40-thiet-lap", ["css:.form-tabs-list, .form-tabs", "Cách tính tồn an toàn", "Tỷ lệ đúng hẹn tối thiểu", "Chi phí lưu kho mỗi năm", "css:[data-fieldname=fg_warehouse]", "css:[data-fieldname=material_warehouse]"], [], space=14)


def new(b):
    """The dialog of a new plan, seen by the planner."""
    b.login("kehoach@led.example")
    b.step(DRAFT, "overview", "Các sản phẩm", height=900)
    b.js("document.querySelector('.page-head .menu-more-button').click()")
    time.sleep(.8)
    b.js("[...document.querySelectorAll('.es-menu__item, .dropdown-item')].find(x => x.innerText.trim() === 'Kế hoạch mới').click()")
    time.sleep(2)
    b.js("document.querySelectorAll('.es-menu').forEach(x => x.remove()); document.querySelector('.modal.show .section-head.collapsed')?.click()")
    time.sleep(.6)
    names = ["plan_name", "company", "forecast_method", "plan_date", "from_date", "to_date", "material_warehouse", "wip_warehouse", "fg_warehouse"]
    b.take("02-ke-hoach-moi", ["css:.modal.show .modal-content"], [*[(n + 1, f"in:.modal.show [data-fieldname={name}] .control-label", "right") for n, name in enumerate(names)], (10, "css:.modal.show .btn-modal-primary, .modal.show .btn-primary", "left")], space=8)


def run(b):
    """A running plan: demand so far, production control and the cost of the lots."""
    b.login("quanly@led.example")
    b.step(RUNNING, "forecast", "Kỳ này đến nay")
    b.click("So với đơn đã nhận")
    b.until("document.body.innerText.includes('Phần còn lại')", "tracking", 60)
    b.wide(3400, 1280)
    b.take("10-ky-nay-den-nay", ["section:Kỳ này đến nay"], [(1, "So với đơn đã nhận", "left"), (2, "~Tồn cuối = tồn đầu", "left"), *[(n + 3, f"css:.led-section:last-child th:nth-child({n + 1})", "top") for n in range(8)]], space=30)

    b.step(NEXT, "control", "Tải máy theo tuần")
    b.take("30-dieu-hanh-the", ["css:.led-tiles"], [(n + 1, f"css:.led-tile:nth-child({n + 1})", "end") for n in range(4)])
    b.click("So sánh phương án")
    b.until("document.body.innerText.includes('Khuyên dùng theo thứ tự')", "responses", 60)
    b.take("31-bieu-mau-su-co", ["Nếu máy dừng thì sao?", "css:.led-form", "css:.led-actions"], [*[(n + 1, f"in:.led-form > div:nth-child({k}) .control-label", "right") for n, k in enumerate((1, 2, 3, 4, 7))], (6, "css:.led-actions button:nth-child(1)", "end"), (7, "css:.led-actions button:nth-child(2)", "end")], space=14)
    b.take("32-bon-phuong-an", ["css:.led-options", "Khuyên dùng theo thứ tự*", "Nếu không xử lý*"], [*[(n + 1, f"css:.led-option:nth-child({n + 1})", "corner") for n in range(4)], (5, "Khuyên dùng theo thứ tự*", "left")], space=30)
    b.click("Tìm ngày bảo trì tốt nhất")
    b.until("document.body.innerText.includes('Các ngày nên bắt đầu dừng')", "maintenance dates", 60)
    b.take("33-ngay-bao-tri", ["css:.led-actions + div"], [*[(n + 1, f"css:.led-actions + div th:nth-child({n + 1})", "top") for n in range(5)], (6, "Dùng ngày này", "left")])
    b.take("34-tai-may", ["section:Tải máy theo tuần"], [(1, "css:.led-section:nth-of-type(3) th:nth-child(1)", "top"), (2, "css:.led-section:nth-of-type(3) th:nth-child(2)", "top")])
    b.take("35-cac-lo", ["section:Các lô"], [(n + 1, f"css:.led-section:last-child th:nth-child({n + 1})", "top") for n in range(6)], most=420)

    b.step(RUNNING, "cost", "Giá thành từng lô")
    b.take("36-gia-thanh-the", ["css:.led-tiles", "section:Vì sao chi phí thực tế khác chuẩn"], [*[(n + 1, f"css:.led-tile:nth-child({n + 1})", "end") for n in range(4)], (5, "Vì sao chi phí thực tế khác chuẩn", "right")])
    b.take("37-gia-thanh-lo", ["section:Giá thành từng lô"], [(n + 1, f"css:.led-section:last-child th:nth-child({n + 1})", "top") for n in range(8)], most=520)
    b.wide(1500, 1280)
    b.js(f"[...document.querySelectorAll('.led-table tr')].find(x => x.innerText.includes({json.dumps(LOT)})).querySelector('button').click()")
    time.sleep(1.2)
    b.take("38-gia-thanh-chi-tiet", ["css:.modal.show .modal-content"], [(1, "css:.modal.show .led-tile:nth-child(1)", "end"), (2, "css:.modal.show .led-tile:nth-child(2)", "end"), (3, "css:.modal.show .led-tile:nth-child(3)", "end"), (4, "Nguyên nhân", "right"),
            *[(n + 5, f"css:.modal.show .led-scroll:nth-of-type(3) th:nth-child({n + 1})", "top") for n in range(7)], (12, "~đơn vị bị hao hụt", "left"), (13, "~Mở Lệnh sản xuất", "right")], space=8)


def buy(b):
    """The documents of purchasing, seen by the buyer. The new receipt is not saved."""
    b.login("muahang@led.example")
    b.form("app/purchase-order/PUR-ORD-2026-00033", "Nhà cung cấp")
    b.take("22-don-mua-nhap", ["css:.page-head", "css:.form-tabs-list, .form-tabs", "css:[data-fieldname=items]"], [(1, "Nháp", "right"), (2, "css:.page-head .primary-action", "end"), (3, "Nhà cung cấp", "right"), (4, "in:[data-fieldname=transaction_date] .control-label", "right"),
            (5, "in:[data-fieldname=schedule_date] .control-label", "right"), (6, "in:[data-fieldname=set_warehouse] .control-label", "right"), (7, "in:[data-fieldname=items] .control-label, [data-fieldname=items] .grid-heading-row", "left"), (8, "Kết nối", "right")], space=6)
    b.form("app/purchase-order/PUR-ORD-2026-00032", "Nhà cung cấp", height=700)
    b.click("Tạo", ".page-head")
    time.sleep(.8)
    b.take("23-tao-bien-nhan", ["css:.page-head", "css:.form-tabs-list, .form-tabs"], [(1, "Nhận và thanh toán", "right"), (2, "css:.es-menu__item", "left")], space=6, most=150)
    spot = b.js("(() => { const r = [...document.querySelectorAll('.es-menu__item')].find(x => x.innerText.trim() === 'Biên nhận mua hàng').getBoundingClientRect(); return {x: r.x + r.width / 2, y: r.y + r.height / 2}; })()")
    for kind in ("mouseMoved", "mousePressed", "mouseReleased"):
        b.send("Input.dispatchMouseEvent", type=kind, x=spot["x"], y=spot["y"], button="none" if kind == "mouseMoved" else "left", clickCount=int(kind != "mouseMoved"))
    b.until("cur_frm && cur_frm.doctype === 'Purchase Receipt'", "new receipt", 20)
    time.sleep(2)
    b.wide(1600, 1080)
    b.take("24-bien-nhan", ["css:.page-head", "css:.form-tabs-list, .form-tabs", "css:[data-fieldname=items]"], [(1, "css:.page-head .primary-action", "end"), (2, "in:[data-fieldname=posting_date] .control-label", "right"), (3, "in:[data-fieldname=set_warehouse] .control-label", "right"),
            (4, "css:[data-fieldname=items] .grid-heading-row [data-fieldname=qty]", "end"), (5, "css:[data-fieldname=items] .grid-heading-row [data-fieldname=rejected_qty]", "end")], space=6)


def make(b):
    """The documents of production, seen by the planner. This group submits one draft Work Order and finishes it: restore the demo afterwards."""
    b.login("kehoach@led.example")
    order = "MFG-WO-2026-00051"
    b.form(f"app/work-order/{order}", "Mặt hàng cần Sản xuất")
    b.take("25-lenh-nhap", ["css:.page-head", "css:.form-tabs-list, .form-tabs", "css:[data-fieldname=qty]", "css:[data-fieldname=fg_warehouse]"], [(1, "Nháp", "right"), (2, "css:.page-head .primary-action", "end"), (3, "in:[data-fieldname=production_item] .control-label", "right"),
            (4, "in:[data-fieldname=bom_no] .control-label", "right"), (5, "in:[data-fieldname=qty] .control-label", "right"), (6, "Các yêu cầu vật tư", "right"), (7, "in:[data-fieldname=skip_transfer] .label-area", "right")], space=10)
    b.click("Gửi", ".page-head")
    b.confirm()
    time.sleep(3)
    cards = b.js(f"frappe.db.get_list('Job Card', {{filters: {{work_order: '{order}'}}, fields: ['name', 'operation'], order_by: 'creation asc', limit: 0}})")
    for number, card in enumerate(cards):
        b.form(f"app/job-card/{card['name']}", card["operation"], height=1300)
        if not number:
            b.take("26-the-cong-viec", ["css:.page-head", "css:.form-tabs-list, .form-tabs", "css:[data-fieldname=job_card_dashboard]", "css:[data-fieldname=operation]", "css:[data-fieldname=workstation]"],
                   [(1, "Mở", "right"), (2, "~1. Bắt đầu công việc", "right"), (3, "css:[data-fieldname=job_card_dashboard] .btn-primary, [data-fieldname=job_card_dashboard] button", "end"), (4, "in:[data-fieldname=work_order] .control-label", "right"),
                    (5, "in:[data-fieldname=operation] .control-label", "right"), (6, "in:[data-fieldname=for_quantity] .control-label", "right"), (7, "in:[data-fieldname=workstation] .control-label", "right"), (8, "Nhật ký thời gian", "right")], space=8)
        b.js(f"cur_frm.add_child('time_logs', {{from_time: '2026-12-25 {7 + 2 * number:02d}:00:00', to_time: '2026-12-25 {8 + 2 * number:02d}:30:00', completed_qty: cur_frm.doc.for_quantity}}); cur_frm.save().then(() => 1)")
        time.sleep(1.5)
        if not number:
            b.tab("Nhật ký thời gian")
            b.take("27-nhat-ky-thoi-gian", ["css:.page-head", "css:.form-tabs-list, .form-tabs", "css:[data-fieldname=time_logs]"], [(1, "Nhật ký thời gian", "right"), (2, "css:[data-fieldname=time_logs] .grid-heading-row [data-fieldname=from_time]", "end"),
                    (3, "css:[data-fieldname=time_logs] .grid-heading-row [data-fieldname=completed_qty]", "end"), (4, "css:[data-fieldname=time_logs] .grid-add-row", "end"), (5, "css:.page-head .primary-action", "end")], space=8)
        b.click("Gửi", ".page-head")
        b.confirm()
        time.sleep(1)
    b.form(f"app/work-order/{order}", "Mặt hàng cần Sản xuất", height=900)
    b.take("28-lenh-dang-lam", ["css:.page-head", "css:.form-tabs-list, .form-tabs"], [(1, "Đang xử lý", "right"), (2, "css:.page-head .primary-action, .page-head .btn-primary", "end"), (3, "Các thẻ công việc", "right")], space=4)
    b.click("Hoàn thành", ".page-head")
    time.sleep(1.2)
    b.click("Tạo", ".modal.show")
    b.until("cur_frm && cur_frm.doctype === 'Stock Entry'", "stock entry", 20)
    time.sleep(2)
    b.js("document.querySelector('.modal.show .btn-modal-close, .modal.show .close')?.click(); cur_frm.save().then(() => 1)")
    time.sleep(2)
    b.wide(1700, 1080)
    b.take("29-but-toan", ["css:.page-head", "css:.form-tabs-list, .form-tabs", "css:[data-fieldname=items]"], [(1, "css:.page-head .primary-action", "end"), (2, "in:[data-fieldname=stock_entry_type] .control-label", "right"), (3, "in:[data-fieldname=work_order] .control-label", "right"),
            (4, "css:[data-fieldname=items] .grid-heading-row [data-fieldname=s_warehouse]", "end"), (5, "css:[data-fieldname=items] .grid-heading-row [data-fieldname=t_warehouse]", "end"), (6, "css:[data-fieldname=items] .grid-heading-row [data-fieldname=qty]", "end"), (7, "Xử lý Lỗ", "right"), (8, "Chi phí bổ sung", "right")], space=8)


GROUPS = {"plan": plan, "draft": draft, "new": new, "run": run, "buy": buy, "make": make}

if __name__ == "__main__":
    output, chosen = sys.argv[1], sys.argv[2:] or list(GROUPS)
    for name in chosen:
        with Guide(9350 + list(GROUPS).index(name), output) as browser:
            GROUPS[name](browser)
            errors = [e for e in browser.errors if "play()" not in e]  # The browser refuses the sound of ERPNext.
            if browser.missing or errors:
                print("NOT FOUND", *browser.missing, *errors, sep="\n  ")
