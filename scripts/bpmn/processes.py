"""The processes of the product, as the code runs them. build.py draws them.

Element: (id, kind, name, lane, column, row, options). Flow: (from, to, answer, route). Message: (from, to, name, shift in px).
Kinds: start, end, catch, boundary; xor, and; user, manual, service, rule, send, sub; store (data in ERPNext).
"""
VERSION = "1.0, ngày 24/12/2026"
PLANNER, MANAGER, BUYER, STORE, SHOP = "Nhân viên kế hoạch", "Quản lý sản xuất", "Nhân viên mua hàng", "Nhân viên kho", "Tổ sản xuất"
SYSTEM = "Hệ thống (LED Planning, ERPNext)"
SUPPLIER = "Nhà cung cấp"
POOL = "Nhà máy đèn LED"
OWNER = "Quản lý sản xuất (giả định của nhóm)"
DATE_NOTE = "Số liệu của tình huống lấy từ bản demo nạp ngày 24/12/2026. Nạp vào ngày khác thì số có thể khác."


def E(ident, kind, name, lane, col, row=0, **options):
    return ident, kind, name, lane, col, row, options


def B(ident, name, on, marker, side="bottom", **options):
    return {"id": ident, "kind": "boundary", "name": name, "on": on, "marker": marker, "side": side, **options}


def F(source, target, label="", route=None):
    return source, target, label, route


overview = {
    "id": "00", "code": "QT-00", "file": "QT-00_tong_quan", "title": "Tổng quan hoạch định sản xuất theo quý", "pool": POOL,
    "lanes": [PLANNER, MANAGER, BUYER, "Kho và tổ sản xuất"], "below": [SUPPLIER],
    "elements": [
        E("start", "start", "Đến kỳ lập kế hoạch quý", PLANNER, 0, marker="timer"),
        E("again", "xor", "", PLANNER, 1),
        E("forecast", "sub", "QT-01 Dự báo bán", PLANNER, 2, note="Bước 1 trên trang Bảng kế hoạch"),
        E("sales", "store", "Đơn bán hàng đã ghi trong ERPNext", PLANNER, 2, 1, task="forecast"),
        E("lots", "sub", "QT-02 Sản lượng và lô sản xuất", PLANNER, 3, note="Bước 2"),
        E("masters", "store", "Định mức, máy, lịch nhà máy", PLANNER, 3, 1, task="lots"),
        E("materials", "sub", "QT-03 Vật tư và nhà cung cấp", PLANNER, 4, note="Bước 3"),
        E("prices", "store", "Tồn kho, báo giá, nhà cung cấp", PLANNER, 4, 1, task="materials"),
        E("approve", "sub", "QT-04 Duyệt kế hoạch", MANAGER, 5, note="Số liệu được chốt sau khi duyệt"),
        E("ok", "xor", "Kế hoạch được duyệt?", MANAGER, 6),
        E("split", "and", "", MANAGER, 7),
        E("track", "sub", "QT-08 Theo dõi kỳ đang chạy", PLANNER, 8, note="Lặp lại trong kỳ bán"),
        E("buy", "sub", "QT-05 Mua vật tư", BUYER, 8, note="Mỗi nhà cung cấp và ngày đặt có một đơn"),
        E("make", "sub", "QT-06 Sản xuất các lô", "Kho và tổ sản xuất", 9, note="Các lô và các lần giao hàng chạy gối đầu"),
        B("trouble", "Sự cố hoặc bảo trì", "make", "conditional", "top"),
        E("control", "sub", "QT-07 Điều hành khi có sự cố", MANAGER, 10, 1, note="Bước 4"),
        E("adjusted", "end", "Lịch sản xuất đã điều chỉnh", MANAGER, 11, 1),
        E("join", "and", "", MANAGER, 12),
        E("cost", "sub", "QT-09 Giá thành lô, đóng kỳ", MANAGER, 13, note="Bước 5"),
        E("end", "end", "Kỳ đã đóng", MANAGER, 14),
    ],
    "flows": [F("start", "again"), F("again", "forecast"), F("forecast", "lots"), F("lots", "materials"), F("materials", "approve"), F("approve", "ok"), F("ok", "split", "Có"),
              F("ok", "again", "Không, điều chỉnh"), F("split", "track"), F("split", "buy"), F("buy", "make"), F("trouble", "control"), F("control", "adjusted"), F("track", "join"),
              F("make", "join"), F("join", "cost"), F("cost", "end")],
    "messages": [("buy", SUPPLIER, "Đơn mua hàng", -22), (SUPPLIER, "buy", "Vật tư", 22)],
    "purpose": "Trả lời năm câu hỏi cho một kỳ bán sắp tới: bán bao nhiêu, làm gì, mua gì của ai và khi nào, xử lý sự cố thế nào, một lô tốn bao nhiêu so với chuẩn",
    "customer": "Quản lý sản xuất và ban giám đốc nhà máy", "owner": OWNER,
    "inside": "Từ lịch sử bán đến khi đóng kỳ. Năm bước trên trang Bảng kế hoạch và các chứng từ ERPNext tạo từ kế hoạch",
    "outside": "Bán hàng, giao hàng, chăm sóc khách hàng, thanh toán và kế toán công nợ",
    "indicators": "WAPE 14 ngày, giờ máy thiếu, số lô trễ, số lô vượt giá chuẩn từ 5%", "screen": "Bảng kế hoạch, mục Tổng quan và năm bước",
    "code_path": "`custom_apps/led_planning/led_planning/api.py`",
    "cases": [
        "**Quý 4/2026, đường chính.** Lập ngày 01/07/2026: dự báo 2.772 đèn, sản xuất 2.787 đèn trong 41 lô, tiền mua 646.139.000 ₫. Quản lý duyệt, 18 đơn mua đã gửi, 39 lô xong và 2 lô đang làm. "
        "Kỳ kết thúc thì xem giá thành và bấm Đã đóng.",
        "**Quý 2/2027, chưa duyệt.** Kế hoạch còn nháp. Quản lý chưa đồng ý thì nhân viên kế hoạch đổi mức phục vụ hoặc nhà cung cấp, hệ thống tính lại rồi trình duyệt lần nữa.",
        "**Quý 1/2027, có sự cố.** Trong khi các lô đang chạy, Final Assembly Bench 1 hỏng 7 ngày. Quản lý vào QT-07 chọn phương án, việc sản xuất vẫn tiếp tục.", ],
    "remarks": ["Kế hoạch được lập trước kỳ bán một quý hoặc hơn, nên có đủ thời gian cho nhà cung cấp giao chậm nhất (35 ngày).",
                "Mua vật tư, sản xuất và theo dõi chạy cùng lúc trong kỳ. Hình vẽ một lượt cho dễ đọc; thực tế mỗi đơn mua và mỗi lô có lượt riêng."],
    "assumptions": ["Sales Order chỉ là dữ liệu lịch sử. Việc nhận đơn của khách nằm ngoài phạm vi nên không có pool khách hàng.",
                    "Vai trò kho và tổ sản xuất lấy theo chứng từ ERPNext (Purchase Receipt, Job Card, Stock Entry). Bản demo chỉ tạo sẵn ba tài khoản: kế hoạch, quản lý, mua hàng.", DATE_NOTE],
}

forecast = {
    "id": "01", "code": "QT-01", "file": "QT-01_du_bao_ban", "title": "Dự báo bán", "pool": POOL, "lanes": [PLANNER, SYSTEM],
    "elements": [
        E("start", "start", "Cần kế hoạch cho kỳ bán mới", PLANNER, 0),
        E("period", "user", "Chọn kỳ bán, kho và phương pháp dự báo", PLANNER, 1, note="Hệ thống điền sẵn quý kế tiếp chưa có kế hoạch. Mặc định PPC-WLS"),
        E("again", "xor", "", SYSTEM, 2),
        E("read", "service", "Đọc lịch sử bán và ngày lễ", SYSTEM, 3, note="Chỉ dùng đơn đã biết trước ngày lập kế hoạch"),
        E("orders", "store", "Sales Order, Holiday List", SYSTEM, 3, 1, task="read"),
        E("enough", "xor", "Đủ dữ liệu để dự báo?", SYSTEM, 4, note="Sản phẩm phải có đơn bán trong 365 ngày và BOM mặc định. PPC-WLS cần lịch sử đủ dài"),
        E("fix", "user", "Bổ sung đơn bán, BOM hoặc chọn Seasonal Naive", PLANNER, 4, note="Thông báo lỗi nêu tên sản phẩm thiếu"),
        E("train", "service", "Huấn luyện bốn mô hình LightGBM", SYSTEM, 5, note="Khối 1, 7, 14 và 28 ngày; lịch lễ Tết là biến đầu vào"),
        E("calibrate", "service", "Đo sai số 14 ngày tại 12 thời điểm gốc", SYSTEM, 6, note="Dùng cho trọng số WLS và tồn an toàn ở QT-02"),
        E("wape", "service", "Tính WAPE của hai phương pháp", SYSTEM, 7, note="84 ngày gần nhất: theo 14 ngày, theo ngày, theo tuần (BR-013)"),
        E("method", "xor", "Phương pháp đã chọn?", SYSTEM, 8),
        E("ppc", "service", "Dự báo PPC-WLS có đối chiếu nhất quán", SYSTEM, 9, note="35 nút dự báo mỗi 28 ngày, chiếu về một đường theo ngày"),
        E("naive", "service", "Lặp lại 7 ngày bán gần nhất", SYSTEM, 9, 1, note="Seasonal Naive"),
        E("merge", "xor", "", SYSTEM, 10),
        E("pattern", "rule", "Phân loại kiểu nhu cầu theo ADI và CV²", SYSTEM, 11, note="Ngưỡng 1,32 và 0,49; cần ít nhất 20 ngày có đơn (BR-013)"),
        E("view", "user", "Xem dự báo, sai số và cảnh báo", PLANNER, 12, note="Hàng gián đoạn hoặc thất thường: chỉ dùng tổng tuần và tổng kỳ"),
        E("end", "end", "Có dự báo theo ngày cho cả kỳ", PLANNER, 13),
    ],
    "flows": [F("start", "period"), F("period", "again"), F("again", "read"), F("read", "enough"), F("enough", "train", "Đủ"), F("enough", "fix", "Thiếu"), F("fix", "again", "", "over"),
              F("train", "calibrate"), F("calibrate", "wape"), F("wape", "method"), F("method", "ppc", "PPC-WLS"), F("method", "naive", "Seasonal Naive"), F("ppc", "merge"), F("naive", "merge"),
              F("merge", "pattern"), F("pattern", "view"), F("view", "end")],
    "purpose": "Cho biết mỗi ngày và cả kỳ sẽ bán khoảng bao nhiêu, dự báo sai cỡ nào", "customer": "Nhân viên kế hoạch (dùng cho QT-02)", "owner": OWNER,
    "inside": "Đọc lịch sử bán, dự báo, đo sai số, phân loại nhu cầu", "outside": "Ghi nhận đơn bán, dự báo theo từng khách hàng, dự báo giá",
    "indicators": "WAPE 14 ngày, theo ngày và theo tuần của PPC-WLS so với Seasonal Naive", "screen": "Bước 1. Dự báo bán",
    "code_path": "`engine/forecasting.py`, `engine/reconciliation.py`, `services/demand.py`",
    "cases": [
        "**LED Downlight 9W, Quý 2/2027.** Bán gần như mỗi ngày nên thuộc kiểu Đều. PPC-WLS có WAPE 14 ngày 15,8%, tốt hơn Seasonal Naive 21,9%. Dự báo cả kỳ 997 đèn.",
        "**LED Industrial Custom, Quý 2/2027.** Năm qua chỉ có đơn khoảng 54 ngày nên thuộc kiểu Thất thường. WAPE 14 ngày 135,0%, kém hơn Seasonal Naive 104,4%. Trang vẫn hiện cả hai số và khuyên lập kế hoạch theo tổng.",
        "**Sản phẩm chưa từng bán.** Hệ thống dừng ở câu hỏi “Đủ dữ liệu để dự báo?” và nêu tên sản phẩm. Người dùng bổ sung đơn bán hoặc bỏ sản phẩm rồi tính lại.", ],
    "remarks": ["Hệ thống luôn đo cả hai phương pháp và hiện cả khi PPC-WLS kém hơn. Người lập kế hoạch là người chọn.",
                "Dự báo là phần tính lâu nhất: 48,8 trong 49,5 giây khi thử với 200 sản phẩm."],
    "assumptions": ["Các mô hình được huấn luyện khi lịch sử đủ dài, dù phương pháp được chọn là gì, vì trang so sánh cả hai. Lịch sử ngắn mà chọn Seasonal Naive thì hai bước huấn luyện và đo tại 12 thời điểm được bỏ qua cho PPC-WLS.",
                    "Hình vẽ gộp ba lỗi dữ liệu (thiếu đơn bán, thiếu BOM, lịch sử ngắn) vào một câu hỏi.", DATE_NOTE],
}

lots = {
    "id": "02", "code": "QT-02", "file": "QT-02_san_luong_va_lo", "title": "Sản lượng, tồn an toàn và lô sản xuất", "pool": POOL, "lanes": [PLANNER, SYSTEM],
    "elements": [
        E("start", "start", "Đã có dự báo theo ngày", SYSTEM, 0),
        E("again", "xor", "", SYSTEM, 1),
        E("opening", "service", "Lấy tồn đầu kỳ", SYSTEM, 2, note="Số nhập tay, tồn cuối của kế hoạch đã duyệt liền trước, hoặc tồn kho (BR-005)"),
        E("stock", "store", "LED Plan trước, tồn kho", SYSTEM, 2, 1, task="opening"),
        E("method", "xor", "Tính tồn an toàn theo cách nào?", SYSTEM, 3, note="Chưa đo được sai số thì dùng số ngày bán và có cảnh báo"),
        E("service", "rule", "Tính theo mức phục vụ, công thức (5)", SYSTEM, 4, note="1/3 phân vị của sản phẩm + 2/3 phân vị của nhóm cùng kiểu nhu cầu (BR-008)"),
        E("days", "rule", "Tính theo số ngày bán", SYSTEM, 4, 1, note="Số bán trung bình × số ngày (BR-008)"),
        E("merge", "xor", "", SYSTEM, 5),
        E("weekly", "service", "Tính lô cho từng tuần bán", SYSTEM, 6, note="Cần làm = dự kiến bán + tồn an toàn − tồn đầu kỳ (BR-001, BR-002)"),
        E("level", "service", "San tải theo giờ máy, làm sớm khi đáng", SYSTEM, 7, note="Làm sớm khi giữ hàng rẻ hơn tăng ca (BR-009)"),
        E("bom", "store", "BOM, Workstation, kế hoạch đã duyệt khác", SYSTEM, 7, 1, task="level"),
        E("short", "xor", "Đủ giờ máy?", SYSTEM, 8),
        E("warn", "service", "Báo máy nào thiếu bao nhiêu giờ", SYSTEM, 9, 1, note="Mục Cần chú ý ở trang Tổng quan"),
        E("merge2", "xor", "", SYSTEM, 10),
        E("view", "user", "Xem lô, tồn cuối kỳ và cảnh báo", PLANNER, 11),
        E("change", "xor", "Cần điều chỉnh?", PLANNER, 12),
        E("end", "end", "Có lịch lô sản xuất", PLANNER, 13),
        E("edit", "user", "Sửa tồn đầu kỳ (có lý do) hoặc tồn an toàn", PLANNER, 12, 1, note="Lý do được ghi vào lịch sử của kế hoạch (FR-021)"),
    ],
    "flows": [F("start", "again"), F("again", "opening"), F("opening", "method"), F("method", "service", "Mức phục vụ"), F("method", "days", "Số ngày bán"), F("service", "merge"), F("days", "merge"),
              F("merge", "weekly"), F("weekly", "level"), F("level", "short"), F("short", "merge2", "Đủ"), F("short", "warn", "Thiếu"), F("warn", "merge2"), F("merge2", "view"), F("view", "change"),
              F("change", "end", "Không"), F("change", "edit", "Có"), F("edit", "again", "", "under")],
    "purpose": "Biết phải làm bao nhiêu, làm vào ngày nào, trên máy nào còn giờ", "customer": "Nhân viên kế hoạch, tổ sản xuất", "owner": OWNER,
    "inside": "Tồn đầu kỳ, tồn an toàn thành phẩm, lô theo tuần, san tải", "outside": "Xếp lịch theo phút trên từng máy, tối ưu thứ tự đổi mã hàng",
    "indicators": "Giờ máy thiếu, số đèn phải làm sớm, tồn cuối kỳ so với tồn an toàn", "screen": "Bước 2. Sản lượng", "code_path": "`engine/production.py`, `services/plan.py`",
    "cases": [
        "**LED Downlight 9W, Quý 2/2027.** Dự báo 996,8, tồn an toàn 33, tồn đầu kỳ 52,9. Cần làm 977 đèn, chia thành lô theo tuần. Không máy nào thiếu giờ.",
        "**Quý 1/2027, thiếu giờ.** Sau khi cho 323 đèn làm sớm, Final Assembly Bench 2 vẫn thiếu 37,7 giờ. Hệ thống không chặn mà báo ở mục Cần chú ý để người dùng tính tăng ca hoặc máy khác.",
        "**Có số kiểm kê.** Nhân viên kế hoạch sửa tồn đầu kỳ và ghi lý do. Hệ thống tính lại lô, vật tư và giá, và lưu lý do vào lịch sử.", ],
    "remarks": ["Vòng “Cần điều chỉnh?” là vòng cố ý: người dùng thử nhiều mức phục vụ trước khi trình duyệt.",
                "Thiếu giờ chỉ là cảnh báo, không chặn việc duyệt. Quản lý cần xem mục Cần chú ý ở QT-04."],
    "assumptions": ["Sau mỗi điều chỉnh, hệ thống tính lại cả dự báo, lô và vật tư. Hình chỉ vẽ phần thuộc quy trình này.", DATE_NOTE],
}

materials = {
    "id": "03", "code": "QT-03", "file": "QT-03_vat_tu_va_nha_cung_cap", "title": "Vật tư và chọn nhà cung cấp", "pool": POOL, "lanes": [PLANNER, SYSTEM],
    "elements": [
        E("start", "start", "Đã có lịch lô sản xuất", SYSTEM, 0),
        E("again", "xor", "", SYSTEM, 1),
        E("explode", "service", "Nổ định mức nhiều cấp ra vật tư", SYSTEM, 2, note="Cần có vật tư trước ngày bắt đầu lô, đã trừ ngày kiểm tra đầu vào (BR-003)"),
        E("bom", "store", "BOM, tồn kho, Item", SYSTEM, 2, 1, task="explode"),
        E("net", "service", "Trừ tồn dùng được, gộp nhu cầu theo tháng", SYSTEM, 3, note="Không dùng tồn an toàn; thiếu thì lần giao đầu mua bù (BR-011)"),
        E("ontime", "service", "Ước lượng tỷ lệ đúng hẹn của từng nơi", SYSTEM, 4, note="Số nhập tay tính như 10 lần giao, cộng các lần giao đo được trong 365 ngày (BR-012)"),
        E("receipts", "store", "Supplier, Purchase Receipt", SYSTEM, 4, 1, task="ontime"),
        E("offer", "service", "Tính lượng đặt, giá bậc và ngày đặt", SYSTEM, 5, note="Lượng tối thiểu, quy cách đóng gói; mua lên bậc khi vẫn rẻ hơn sau chi phí giữ hàng (BR-010)"),
        E("price", "store", "Item Price, Pricing Rule", SYSTEM, 5, 1, task="offer"),
        E("found", "xor", "Mọi vật tư có báo giá?", SYSTEM, 6),
        E("quote", "user", "Bổ sung báo giá trong ERPNext", PLANNER, 6, note="Item Price có ghi nhà cung cấp, còn hiệu lực ở ngày lập"),
        E("rank", "rule", "Xếp hạng nhà cung cấp", SYSTEM, 7, note="Kịp hạn, đủ tin cậy (từ 90%), rồi tổng tiền thấp nhất (BR-004)"),
        E("view", "user", "Xem đề xuất, so sánh mọi báo giá", PLANNER, 8),
        E("change", "xor", "Đổi nhà cung cấp?", PLANNER, 9),
        E("choose", "user", "Chọn nơi khác và ghi lý do", PLANNER, 10, 1),
        E("save", "service", "Tính lại dòng, lưu lựa chọn và lý do", SYSTEM, 11, note="Lựa chọn được giữ khi tính lại kế hoạch (FR-021)"),
        E("merge", "xor", "", PLANNER, 12),
        E("end", "end", "Có kế hoạch mua vật tư", PLANNER, 13),
    ],
    "flows": [F("start", "again"), F("again", "explode"), F("explode", "net"), F("net", "ontime"), F("ontime", "offer"), F("offer", "found"), F("found", "rank", "Có"), F("found", "quote", "Không"),
              F("quote", "again", "", "over"), F("rank", "view"), F("view", "change"), F("change", "merge", "Không"), F("change", "choose", "Có"), F("choose", "save"), F("save", "merge"), F("merge", "end")],
    "purpose": "Biết mua gì, bao nhiêu, của ai, đặt ngày nào để kịp từng lô", "customer": "Nhân viên mua hàng (dùng cho QT-05)", "owner": OWNER,
    "inside": "Nhu cầu vật tư, lượng đặt, so sánh và chọn nhà cung cấp", "outside": "Đàm phán giá, đánh giá năng lực nhà cung cấp, hợp đồng khung",
    "indicators": "Tổng tiền mua, số vật tư về trễ, tỷ lệ đúng hẹn", "screen": "Bước 3. Vật tư và nhà cung cấp", "code_path": "`engine/explosion.py`, `engine/purchasing.py`, `services/masters.py`",
    "cases": [
        "**Chip LED 3030, Quý 2/2027.** Pearl Opto rẻ nhất nhưng tỷ lệ đúng hẹn 80%. Viet LED rẻ thứ hai, đúng hẹn 21/24 lần, ước lượng 89,7%, vẫn dưới 90%. Hệ thống đề xuất Hanoi Electronic Parts.",
        "**Tản nhiệt nhôm, Quý 4/2026.** Cần 966 cái, theo quy cách là 980. Mua 1.000 cái để được giảm 5%: 35.387.500 ₫ thay vì 36.505.000 ₫, chi phí giữ 20 cái thêm là 13.573 ₫. Hệ thống ghi “mua lên bậc 1.000”.",
        "**Người dùng chọn khác.** Nhân viên kế hoạch chọn Viet LED và ghi lý do. Lựa chọn được giữ khi tính lại, lý do nằm trong phần Hoạt động của kế hoạch.", ],
    "remarks": ["So sánh báo giá, việc lặp lại nhiều nhất, do hệ thống làm. Người chỉ quyết định khi muốn chọn khác đề xuất.",
                "Vật tư chưa có báo giá không làm hỏng cả kế hoạch: dòng ghi “Không có nhà cung cấp” và việc duyệt ở QT-04 bị chặn cho đến khi bổ sung."],
    "assumptions": ["Người bổ sung báo giá được vẽ là nhân viên kế hoạch. Trong ERPNext, ai có quyền tạo Item Price đều làm được.", DATE_NOTE],
}

approve = {
    "id": "04", "code": "QT-04", "file": "QT-04_duyet_ke_hoach", "title": "Duyệt kế hoạch", "pool": POOL, "lanes": [PLANNER, MANAGER, SYSTEM],
    "elements": [
        E("start", "start", "Kế hoạch nháp đã tính xong", PLANNER, 0),
        E("again", "xor", "", PLANNER, 1),
        E("review", "user", "Rà soát mục Cần chú ý của kế hoạch", PLANNER, 2, note="Vật tư về trễ, máy thiếu giờ, sản phẩm khó dự báo"),
        E("consider", "user", "Xem sản lượng, tiền mua và cảnh báo", MANAGER, 3),
        E("agree", "xor", "Đồng ý duyệt?", MANAGER, 4),
        E("submit", "user", "Bấm Duyệt kế hoạch", MANAGER, 5, note="Cần quyền Submit của LED Plan; máy chủ kiểm tra quyền"),
        E("check", "rule", "Kiểm tra điều kiện duyệt", SYSTEM, 6, note="Đã tính, số liệu còn mới, không trùng ngày với kế hoạch đã duyệt khác, mọi vật tư cần mua có nhà cung cấp"),
        E("valid", "xor", "Đạt mọi điều kiện?", SYSTEM, 7),
        E("lock", "service", "Chốt số liệu và giá chuẩn", SYSTEM, 8, note="Kế hoạch đã duyệt không thay đổi. Muốn đổi thì theo QT-10"),
        E("end", "end", "Kế hoạch đã duyệt", SYSTEM, 9),
        E("back", "xor", "", PLANNER, 7),
        E("adjust", "user", "Điều chỉnh rồi tính lại kế hoạch", PLANNER, 8, note="Theo QT-02 và QT-03"),
    ],
    "flows": [F("start", "again"), F("again", "review"), F("review", "consider"), F("consider", "agree"), F("agree", "submit", "Có"), F("agree", "back", "Không", "row"), F("submit", "check"),
              F("check", "valid"), F("valid", "lock", "Đạt"), F("valid", "back", "Không đạt"), F("back", "adjust"), F("adjust", "again", "", "over"), F("lock", "end")],
    "purpose": "Chốt một bộ số liệu duy nhất cho mua hàng và sản xuất", "customer": "Nhân viên mua hàng, tổ sản xuất", "owner": OWNER,
    "inside": "Rà soát, quyết định, kiểm tra điều kiện, chốt số liệu", "outside": "Duyệt nhiều cấp, duyệt ngân sách", "indicators": "Số lần phải điều chỉnh trước khi duyệt",
    "screen": "Trang Tổng quan, nút Duyệt kế hoạch", "code_path": "`led_planning/doctype/led_plan/led_plan.py`, `api.py`",
    "cases": [
        "**Quý 2/2027.** Quản lý xem sản lượng 2.370 đèn và tiền mua 531.370.250 ₫, đồng ý, bấm duyệt. Hệ thống kiểm tra rồi chốt số liệu. Nút tạo đơn xuất hiện.",
        "**Trùng kỳ.** Có người lập kế hoạch thứ hai cho Quý 1/2027 và bấm duyệt. Hệ thống từ chối và nêu tên kế hoạch đã duyệt cho các ngày đó.",
        "**Số liệu đã cũ.** Kế hoạch kỳ trước bị đóng sau lần tính của bản nháp. Khi bấm duyệt, hệ thống tính thử lại, thấy lô và vật tư khác đi nên từ chối. Nhân viên kế hoạch bấm Tính lại, quản lý xem lại rồi duyệt.",
        "**Nhân viên kế hoạch tự duyệt.** Tài khoản `kehoach` không có quyền Submit nên không thấy nút, và máy chủ từ chối nếu gọi trực tiếp.", ],
    "remarks": ["Người lập và người duyệt là hai vai trò khác nhau. Đây là lần chuyển việc cần giữ.",
                "Hệ thống không gửi thông báo khi kế hoạch chờ duyệt hoặc đã duyệt. Hai bên báo nhau bằng kênh của nhà máy. Có thể thêm bằng Notification của ERPNext."],
    "assumptions": ["Việc nhân viên kế hoạch báo cho quản lý rằng kế hoạch đã sẵn sàng diễn ra ngoài hệ thống.", DATE_NOTE],
}

buy = {
    "id": "05", "code": "QT-05", "file": "QT-05_mua_vat_tu", "title": "Mua vật tư theo kế hoạch", "pool": POOL, "lanes": [BUYER, SYSTEM, STORE], "below": [SUPPLIER],
    "elements": [
        E("start", "start", "Kế hoạch đã duyệt", BUYER, 0),
        E("press", "user", "Bấm Tạo Đơn mua hàng nháp", BUYER, 1, note="Người mua hàng hoặc quản lý sản xuất"),
        E("create", "service", "Tạo đơn nháp theo nơi bán và ngày đặt", SYSTEM, 2, note="Bỏ qua dòng đã có đơn nên không tạo trùng. Giá và bậc giá lấy từ kế hoạch"),
        E("po", "store", "Purchase Order (nháp)", SYSTEM, 2, 1, task="create", write=True),
        E("wait", "catch", "Đến ngày đặt hàng", BUYER, 3, marker="timer", label="top", wait="ngày đặt = ngày cần − thời gian giao, hệ thống tính sẵn"),
        E("check", "user", "Kiểm tra đơn mua nháp", BUYER, 4),
        E("right", "xor", "Đơn còn đúng?", BUYER, 5),
        E("edit", "user", "Sửa đơn nháp", BUYER, 6, 1, note="Hoặc xóa đơn: kế hoạch cho tạo lại đơn khác"),
        E("merge", "xor", "", BUYER, 7),
        E("send", "send", "Gửi (Submit) đơn cho nhà cung cấp", BUYER, 8, note="Chứng từ Purchase Order"),
        E("arrive", "catch", "Hàng đến kho", STORE, 9, marker="message", wait="nhà cung cấp giao theo ngày hẹn trên đơn; hệ thống không nhắc khi quá hẹn"),
        E("receive", "user", "Kiểm tra và lập Phiếu nhập kho", STORE, 10, note="Purchase Receipt. Kế hoạch chừa 2 ngày kiểm tra đầu vào"),
        E("update", "service", "Tăng tồn kho, ghi ngày nhận thật", SYSTEM, 11, note="ERPNext ghi sổ kho. Ngày nhận dùng để đo tỷ lệ đúng hẹn ở kế hoạch sau (BR-012)"),
        E("ledger", "store", "Stock Ledger, Purchase Receipt", SYSTEM, 11, 1, task="update", write=True),
        E("end", "end", "Vật tư sẵn sàng cho lô", SYSTEM, 12),
    ],
    "flows": [F("start", "press"), F("press", "create"), F("create", "wait"), F("wait", "check"), F("check", "right"), F("right", "merge", "Đúng"), F("right", "edit", "Chưa đúng"), F("edit", "merge"),
              F("merge", "send"), F("send", "arrive"), F("arrive", "receive"), F("receive", "update"), F("update", "end")],
    "messages": [("send", SUPPLIER, "Đơn mua hàng", 0), (SUPPLIER, "arrive", "Vật tư giao", 0)],
    "purpose": "Biến kế hoạch mua thành đơn thật và có vật tư trước khi lô bắt đầu", "customer": "Tổ sản xuất", "owner": "Nhân viên mua hàng (giả định của nhóm)",
    "inside": "Tạo, kiểm tra, gửi đơn mua, nhận hàng", "outside": "Yêu cầu mua hàng (Material Request), hóa đơn, thanh toán, trả hàng",
    "indicators": "Tỷ lệ giao đúng hẹn, số đơn đặt trễ", "screen": "Bước 3, nút Tạo Đơn mua hàng nháp; sau đó là Purchase Order và Purchase Receipt của ERPNext",
    "code_path": "`services/orders.py`, `services/links.py`",
    "cases": [
        "**Quý 2/2027.** Sau khi duyệt, `muahang` bấm một lần và có 17 đơn nháp, tổng 531.370.250 ₫, đúng bằng tiền mua của kế hoạch.",
        "**Quý 1/2027.** Mọi lần giao đã có đơn (27 đơn: 14 đã gửi, 13 nháp chờ ngày đặt). Nút không còn, trang ghi “Mọi lần giao đã có Đơn mua hàng”.",
        "**Xóa nhầm đơn nháp.** Kế hoạch gỡ liên kết với đơn đã xóa. Bấm tạo lần nữa thì chỉ đơn bị thiếu được tạo lại.", ],
    "remarks": ["Không có bước Yêu cầu mua hàng: việc duyệt kế hoạch thay cho bước đó.",
                "“Hàng đến kho” là điểm chờ không có nhắc hạn. ERPNext có báo cáo đơn mua quá hẹn; hệ thống chưa tự cảnh báo lô nào bị ảnh hưởng."],
    "assumptions": ["Nhân viên kho lập Purchase Receipt. Bản demo tạo sẵn các phiếu này, không có tài khoản riêng cho kho.", DATE_NOTE],
}

make = {
    "id": "06", "code": "QT-06", "file": "QT-06_san_xuat_lo", "title": "Sản xuất một lô", "pool": POOL, "lanes": [PLANNER, SYSTEM, SHOP, STORE],
    "elements": [
        E("start", "start", "Kế hoạch đã duyệt", PLANNER, 0),
        E("press", "user", "Bấm Tạo Lệnh sản xuất nháp", PLANNER, 1, note="Nhân viên kế hoạch hoặc quản lý sản xuất"),
        E("create", "service", "Tạo một lệnh nháp cho mỗi lô", SYSTEM, 2, note="Số lượng, ngày và BOM theo kế hoạch; không tạo trùng"),
        E("wo", "store", "Work Order (nháp)", SYSTEM, 2, 1, task="create", write=True),
        E("wait", "catch", "Đến ngày bắt đầu lô", PLANNER, 3, marker="timer", label="top", wait="vật tư của lô đã về và kiểm tra xong theo QT-05"),
        E("submit", "user", "Kiểm tra và gửi Lệnh sản xuất", PLANNER, 4, note="Submit Work Order"),
        E("cards", "service", "Tạo Thẻ công việc cho từng công đoạn", SYSTEM, 5, note="ERPNext tạo Job Card"),
        E("split", "and", "", SHOP, 6),
        E("module", "manual", "Lắp module LED", SHOP, 7, note="LED Module Bench. Ghi giờ trên Job Card"),
        E("driver", "manual", "Lắp bộ nguồn", SHOP, 7, 1, note="Driver Assembly Bench. Ghi giờ trên Job Card"),
        E("join", "and", "", SHOP, 8),
        E("assembly", "manual", "Lắp ráp cuối", SHOP, 9, note="Final Assembly Bench. Chờ đủ module và bộ nguồn"),
        E("test", "manual", "Kiểm tra điện, ghi số hỏng", SHOP, 10, note="Electrical Test Bench. Số hỏng là Process Loss"),
        E("pack", "manual", "Đóng gói đèn đạt", SHOP, 11, note="Packaging Bench"),
        E("receipt", "user", "Lập phiếu hoàn thành, ghi chi phí thêm", STORE, 12, note="Stock Entry loại Manufacture; tăng ca ghi ở Additional Costs"),
        E("post", "service", "Trừ vật tư, nhập thành phẩm, tính giá trị lô", SYSTEM, 13, note="ERPNext ghi sổ kho. Số liệu dùng cho QT-09"),
        E("final", "manual", "Kiểm tra cuối trước tuần bán", STORE, 14, note="Kế hoạch chừa 2 ngày"),
        E("end", "end", "Lô sẵn sàng để bán", STORE, 15),
    ],
    "flows": [F("start", "press"), F("press", "create"), F("create", "wait"), F("wait", "submit"), F("submit", "cards"), F("cards", "split"), F("split", "module"), F("split", "driver"), F("module", "join"),
              F("driver", "join"), F("join", "assembly"), F("assembly", "test"), F("test", "pack"), F("pack", "receipt"), F("receipt", "post"), F("post", "final"), F("final", "end")],
    "purpose": "Làm xong từng lô trước tuần bán và ghi lại giờ công, vật tư, hao hụt thật", "customer": "Bộ phận bán hàng (ngoài phạm vi)", "owner": OWNER,
    "inside": "Lệnh sản xuất, thẻ công việc, phiếu hoàn thành, kiểm tra cuối", "outside": "Cấp phát vật tư theo từng công đoạn, truy xuất số sê-ri, giao hàng",
    "indicators": "Lô xong đúng ngày, tỷ lệ hỏng, giờ thật so với giờ chuẩn", "screen": "Bước 2, nút Tạo Lệnh sản xuất nháp; sau đó là Work Order, Job Card, Stock Entry của ERPNext",
    "code_path": "`services/orders.py`, phần còn lại là ERPNext",
    "cases": [
        "**Quý 4/2026.** 41 lô, 39 lô đã xong, 2 lô đang làm. Mỗi lô có Lệnh sản xuất, Thẻ công việc và phiếu hoàn thành riêng.",
        "**Lô có đèn hỏng.** Kiểm tra điện phát hiện một số đèn hỏng. Số này ghi vào Process Loss, thành phẩm nhập kho ít hơn, và QT-09 tính phần hao hụt vào giá thành của lô.",
        "**Module xong trước bộ nguồn.** Hai cụm làm song song trên hai loại máy. Lắp ráp cuối chỉ bắt đầu khi cả hai đã có.", ],
    "remarks": ["Hai cụm bán thành phẩm chạy song song giúp lô ngắn hơn so với làm lần lượt. Mô phỏng ở QT-07 cũng theo cấu trúc này.",
                "Phần từ Job Card trở đi là chức năng gốc của ERPNext. LED Planning chỉ tạo lệnh nháp và đọc kết quả."],
    "assumptions": ["Tổ sản xuất và nhân viên kho được vẽ theo chứng từ của ERPNext; bản demo tạo sẵn các chứng từ này.",
                    "Đèn hỏng ở kiểm tra điện được bỏ, không sửa lại. Quy trình sửa hàng hỏng nằm ngoài phạm vi.", DATE_NOTE],
}

control = {
    "id": "07", "code": "QT-07", "file": "QT-07_dieu_hanh_su_co", "title": "Điều hành khi có sự cố hoặc bảo trì", "pool": POOL, "lanes": [MANAGER, SYSTEM],
    "elements": [
        E("start", "start", "Máy hỏng, thiếu người hoặc cần bảo trì", MANAGER, 0, marker="conditional"),
        E("kind", "xor", "Cần tìm ngày bảo trì?", MANAGER, 1),
        E("machine", "user", "Chọn máy và số ngày dừng", MANAGER, 2, 1),
        E("try", "service", "Thử từng ngày bắt đầu trong 8 tuần tới", SYSTEM, 3),
        E("pick", "user", "Chọn một trong năm ngày ít ảnh hưởng nhất", MANAGER, 4, 1),
        E("merge", "xor", "", MANAGER, 5),
        E("enter", "user", "Nhập sự cố và giờ tăng ca tối đa", MANAGER, 6, note="Máy, ngày, số ngày. Tăng ca tối đa nửa ngày làm việc (BR-016)"),
        E("simulate", "service", "Mô phỏng bốn phương án cho mọi lô còn mở", SYSTEM, 7, note="Không làm gì, chuyển máy cùng loại, tăng ca, cả hai (BR-006)"),
        E("shop", "store", "Work Order, máy, lịch, kế hoạch đã duyệt", SYSTEM, 7, 1, task="simulate"),
        E("advise", "rule", "Đề xuất phương án", SYSTEM, 8, note="Ít lô lỡ tuần bán nhất, rồi ít ngày trễ nhất, rồi rẻ nhất"),
        E("compare", "user", "So sánh lô trễ, nguy cơ hết hàng, chi phí", MANAGER, 9),
        E("apply", "xor", "Áp dụng một phương án?", MANAGER, 10, note="Chỉ quản lý sản xuất có quyền áp dụng, chỉ với kế hoạch đã duyệt"),
        E("record", "service", "Ghi sự kiện, dời ngày xong dự kiến", SYSTEM, 11, note="LED Production Event. Ghi ngày xong và chi phí tăng ca vào Lệnh sản xuất còn nháp"),
        E("event", "store", "Work Order, LED Production Event", SYSTEM, 11, 1, task="record", write=True),
        E("done", "end", "Lịch sản xuất đã điều chỉnh", SYSTEM, 12),
        E("keep", "end", "Giữ lịch cũ", MANAGER, 11),
    ],
    "flows": [F("start", "kind"), F("kind", "merge", "Không"), F("kind", "machine", "Có"), F("machine", "try"), F("try", "pick"), F("pick", "merge"), F("merge", "enter"), F("enter", "simulate"),
              F("simulate", "advise"), F("advise", "compare"), F("compare", "apply"), F("apply", "record", "Có"), F("apply", "keep", "Không"), F("record", "done")],
    "purpose": "Chọn cách xử lý ít làm lỡ tuần bán nhất, với chi phí biết trước", "customer": "Tổ sản xuất, nhân viên kế hoạch", "owner": OWNER,
    "inside": "Máy hỏng, thiếu người, tăng ca, bảo trì có kế hoạch", "outside": "Sửa chữa máy, chấm công, tính lương tăng ca",
    "indicators": "Số lô lỡ tuần bán, tổng ngày trễ, chi phí tăng ca", "screen": "Bước 4. Điều hành sản xuất", "code_path": "`engine/capacity.py`, `services/control.py`",
    "cases": [
        "**Final Assembly Bench 1 hỏng 7 ngày, Quý 1/2027.** Không làm gì: 2 lô trễ, 1 lô lỡ tuần bán. Chỉ chuyển máy hoặc chỉ tăng ca 2 giờ mỗi ngày: còn 1 lô trễ 1 ngày. Làm cả hai: không lô nào trễ, thêm 10,8 giờ tăng ca và khoảng 324.500 ₫. Hệ thống đề xuất làm cả hai.",
        "**Bảo trì Final Assembly Bench 1 trong 3 ngày.** Hệ thống thử 8 tuần tới và đưa năm ngày bắt đầu, trong đó ba ngày không làm lô nào trễ. Quản lý chọn một ngày rồi áp dụng.",
        "**Nhân viên mua hàng thử kịch bản.** Tài khoản `muahang` xem được bốn phương án nhưng không áp dụng được. Lịch giữ nguyên.", ],
    "remarks": ["Gỡ sự kiện khi máy chạy lại sớm: ngày xong dự kiến được tính lại như trước. Sửa hoặc xóa chứng từ LED Production Event cũng vậy.",
                "Kế hoạch đã đóng chỉ xem được, nên không ghi và không gỡ sự cố.",
                "ERPNext không cho sửa chi phí tăng ca trên lệnh đã gửi. Khi đó tăng ca phải ghi vào phiếu hoàn thành ở QT-06; QT-09 nhắc nếu thiếu."],
    "assumptions": ["Người phát hiện sự cố báo cho quản lý bằng kênh của nhà máy.", "Mô phỏng coi mỗi máy có tổ vận hành riêng.", DATE_NOTE],
}

track = {
    "id": "08", "code": "QT-08", "file": "QT-08_theo_doi_ky", "title": "Theo dõi kỳ đang chạy", "pool": POOL, "lanes": [PLANNER, SYSTEM],
    "elements": [
        E("start", "start", "Hằng tuần trong kỳ bán", PLANNER, 0, marker="timer"),
        E("press", "user", "Bấm So với đơn đã nhận", PLANNER, 1),
        E("sum", "service", "Cộng số đã đặt, so với dự báo đến hôm qua", SYSTEM, 2, note="Đơn đã đặt được coi như đã bán (BR-015)"),
        E("orders", "store", "Sales Order, Work Order", SYSTEM, 2, 1, task="sum"),
        E("rest", "service", "Dự báo lại phần còn lại của kỳ", SYSTEM, 3, note="Cùng phương pháp với kế hoạch"),
        E("closing", "service", "Tính tồn cuối dự kiến và đề xuất", SYSTEM, 4, note="Tồn đầu + đã làm + còn làm − đã đặt − dự báo còn lại (BR-015)"),
        E("view", "user", "Xem chênh lệch và đề xuất", PLANNER, 5),
        E("need", "xor", "Cần đổi sản lượng?", PLANNER, 6),
        E("keep", "end", "Giữ kế hoạch", PLANNER, 7),
        E("open", "xor", "Còn lô chưa bắt đầu?", PLANNER, 7, 1),
        E("edit", "user", "Sửa số lượng trên Lệnh sản xuất nháp", PLANNER, 8, 1, note="Người dùng sửa trong ERPNext; kế hoạch đã duyệt không đổi. Lần so sau tính theo số lượng mới của lệnh"),
        E("done", "end", "Sản lượng kỳ này đã điều chỉnh", PLANNER, 9, 1),
        E("next", "user", "Nhập tồn cuối làm tồn đầu của kỳ sau", PLANNER, 8, 2, note="Ở kế hoạch nháp của kỳ sau, theo QT-02"),
        E("moved", "end", "Chênh lệch chuyển sang kỳ sau", PLANNER, 9, 2),
    ],
    "flows": [F("start", "press"), F("press", "sum"), F("sum", "rest"), F("rest", "closing"), F("closing", "view"), F("view", "need"), F("need", "keep", "Không"), F("need", "open", "Có"),
              F("open", "edit", "Có"), F("open", "next", "Không"), F("edit", "done"), F("next", "moved")],
    "purpose": "Biết sớm khi bán lệch dự báo để làm thêm hoặc làm bớt", "customer": "Quản lý sản xuất", "owner": "Nhân viên kế hoạch (giả định của nhóm)",
    "inside": "So sánh dự báo với đơn đã nhận, dự báo lại, đề xuất", "outside": "Theo dõi giao hàng và tồn thành phẩm thật", "indicators": "Chênh lệch %, tồn cuối dự kiến so với tồn an toàn",
    "screen": "Bước 1, nút So với đơn đã nhận", "code_path": "`services/tracking.py`",
    "cases": [
        "**LED Industrial Custom, Quý 4/2026.** Đến 24/12 dự báo 648 đèn nhưng mới đặt 151. Tồn cuối dự kiến 564 đèn, đề xuất làm bớt 524. Không còn lô nào chưa bắt đầu, nên số tồn được nhập làm tồn đầu của kỳ sau.",
        "**LED Downlight 12W, Quý 4/2026.** Đã đặt 1.101 so với dự báo 839, vượt 31,3%. Hệ thống đề xuất làm thêm 316 đèn. Không còn lô nào chưa bắt đầu, nên phần thiếu phải đưa vào kỳ sau.",
        "**Chênh lệch nhỏ.** Tồn cuối dự kiến gần bằng tồn an toàn. Nhân viên kế hoạch giữ kế hoạch và xem lại tuần sau.", ],
    "remarks": ["Hai tình huống trên cho thấy xem ở cuối kỳ là quá muộn: không còn lô để sửa. Nên xem hằng tuần từ đầu kỳ.",
                "Hệ thống đề xuất nhưng không tự sửa lệnh. Quyết định thuộc về nhân viên kế hoạch và quản lý."],
    "assumptions": ["Nhịp hằng tuần là đề xuất của nhóm, bằng khoảng cách 7 ngày giữa hai lần xem xét trong bài báo PPC-WLS. Hệ thống cho xem vào bất kỳ ngày nào.", DATE_NOTE],
}

cost = {
    "id": "09", "code": "QT-09", "file": "QT-09_gia_thanh_lo", "title": "Giá thành lô và đóng kỳ", "pool": POOL, "lanes": [MANAGER, SYSTEM],
    "elements": [
        E("start", "start", "Có lô vừa nhập kho", MANAGER, 0),
        E("open", "user", "Mở bước Giá thành lô", MANAGER, 1),
        E("read", "service", "Đọc giờ công, vật tư và chi phí thật", SYSTEM, 2, note="Work Order, Job Card, Stock Entry đã gửi"),
        E("records", "store", "Work Order, Job Card, Stock Entry", SYSTEM, 2, 1, task="read"),
        E("explain", "service", "Tách chênh lệch theo năm nguyên nhân", SYSTEM, 3, note="Giá vật tư, lượng vật tư, hao hụt, giờ công và giờ máy, tăng ca và chi phí thêm (BR-007, BR-014)"),
        E("standard", "store", "Giá chuẩn đã chốt ở LED Plan", SYSTEM, 3, 1, task="explain"),
        E("mark", "rule", "Đưa lô vượt chuẩn từ 5% lên đầu", SYSTEM, 4, note="Kèm nhãn nếu tăng ca đã áp dụng chưa được ghi"),
        E("over", "xor", "Có lô vượt chuẩn?", SYSTEM, 5),
        E("detail", "user", "Xem chi tiết vật tư và nguyên nhân chính", MANAGER, 6, 1),
        E("merge", "xor", "", MANAGER, 7),
        E("ended", "xor", "Kỳ đã kết thúc?", MANAGER, 8, note="Hết kỳ bán, mọi lô đã làm xong"),
        E("close", "user", "Đánh dấu Đã đóng trên kế hoạch", MANAGER, 9, note="Từ đây kế hoạch chỉ xem được. Bỏ dấu để mở lại"),
        E("free", "service", "Thôi giữ vật tư và giờ máy của kế hoạch", SYSTEM, 10, note="Kế hoạch đã đóng không còn tính vào QT-02, QT-03 và QT-07 của kỳ khác"),
        E("end", "end", "Kỳ đã đóng", SYSTEM, 11),
        E("later", "end", "Đã biết giá thành đến nay", MANAGER, 9, 1),
    ],
    "flows": [F("start", "open"), F("open", "read"), F("read", "explain"), F("explain", "mark"), F("mark", "over"), F("over", "merge", "Không"), F("over", "detail", "Có", "right"), F("detail", "merge"),
              F("merge", "ended"), F("ended", "close", "Rồi"), F("ended", "later", "Chưa"), F("close", "free"), F("free", "end")],
    "purpose": "Biết mỗi lô tốn bao nhiêu so với chuẩn và vì sao", "customer": "Quản lý sản xuất, kế toán giá thành", "owner": OWNER,
    "inside": "Giá thành trực tiếp của lô: vật tư, giờ công và giờ máy, tăng ca, hao hụt", "outside": "Phân bổ chi phí chung, giá bán, lợi nhuận, bút toán kế toán",
    "indicators": "Số lô vượt chuẩn từ 5%, tổng chênh lệch theo nguyên nhân", "screen": "Bước 5. Giá thành lô; chứng từ LED Plan, ô Đã đóng", "code_path": "`engine/costing.py`, `services/cost.py`",
    "cases": [
        "**Quý 4/2026.** 5 trong 41 lô vượt chuẩn từ 5%. Nguyên nhân chính: giá vật tư ở 3 lô, tăng ca ở 1 lô, giờ công và giờ máy ở 1 lô.",
        "**Lô W14-LED-DOWNLIGHT-9W.** Chuẩn 269.400 ₫, thực tế 292.496 ₫ một đèn, cao hơn 8,6%. Nguyên nhân lớn nhất là giờ công và giờ máy (35.520 ₫ cho cả lô), sau đó là giá vật tư (31.368 ₫).",
        "**Kỳ chưa hết.** Quản lý xem giá thành của các lô đã xong, lô chưa làm hiện chi phí dự kiến. Kế hoạch vẫn mở.", ],
    "remarks": ["Năm nguyên nhân cộng lại đúng bằng tổng chênh lệch, nên không có phần “không rõ”.",
                "Biện pháp sau khi biết nguyên nhân (đàm phán giá, sửa định mức) chưa có trong hệ thống; quản lý xử lý ngoài hệ thống."],
    "assumptions": ["Người xem giá thành và đóng kỳ là quản lý sản xuất.", DATE_NOTE],
}

amend = {
    "id": "10", "code": "QT-10", "file": "QT-10_sua_doi_ke_hoach", "title": "Sửa đổi kế hoạch đã duyệt", "pool": POOL, "lanes": [PLANNER, MANAGER, SYSTEM],
    "elements": [
        E("start", "start", "Cần đổi kế hoạch đã duyệt", MANAGER, 0),
        E("again", "xor", "", MANAGER, 1),
        E("cancel", "user", "Bấm Hủy trên chứng từ LED Plan", MANAGER, 2, note="Cần quyền Cancel"),
        E("check", "rule", "Kiểm tra đơn mua và lệnh đã gửi", SYSTEM, 3),
        E("live", "xor", "Còn chứng từ đã gửi?", SYSTEM, 4),
        E("possible", "xor", "Các chứng từ đó hủy được?", MANAGER, 4, note="Đã nhận hàng hoặc đã sản xuất thì không nên hủy"),
        E("undo", "user", "Hủy đơn mua, lệnh sản xuất đã gửi", MANAGER, 5, note="Trong ERPNext, bởi người có quyền trên từng chứng từ"),
        E("stay", "end", "Giữ kế hoạch, xử lý theo QT-07, QT-08", MANAGER, 3),
        E("void", "service", "Hủy kế hoạch, xóa các đơn còn nháp", SYSTEM, 6, note="Hỏi xác nhận trước, nêu số đơn nháp. Kế hoạch đã hủy được giữ làm lịch sử"),
        E("copy", "user", "Bấm Sửa đổi, đổi số liệu và tính lại", PLANNER, 7, note="Amend tạo bản mới có liên kết với bản cũ"),
        E("approve", "sub", "QT-04 Duyệt kế hoạch", MANAGER, 8),
        E("end", "end", "Bản sửa đổi đã duyệt", MANAGER, 9),
    ],
    "flows": [], "purpose": "Đổi kế hoạch đã duyệt mà vẫn giữ được bản cũ để đối chiếu", "customer": "Nhân viên mua hàng, tổ sản xuất", "owner": OWNER,
    "inside": "Hủy, sửa đổi và duyệt lại", "outside": "Thương lượng hủy đơn với nhà cung cấp", "indicators": "Số lần sửa đổi mỗi kỳ", "screen": "Chứng từ LED Plan của ERPNext (Cancel, Amend)",
    "code_path": "`led_planning/doctype/led_plan/led_plan.py`, `services/links.py`",
    "cases": [
        "**Quý 2/2027 vừa duyệt, đơn còn nháp.** Quản lý bấm Hủy, không có chứng từ nào đã gửi nên hủy được; 17 đơn mua và 39 lệnh sản xuất nháp bị xóa theo. Nhân viên kế hoạch bấm Sửa đổi, đổi mức phục vụ, tính lại, quản lý duyệt bản mới.",
        "**Quý 1/2027 đã gửi 14 đơn mua.** Hệ thống từ chối và nêu tên một số đơn đã gửi. Vì hàng đã về và 9 lô đã bắt đầu, quản lý giữ kế hoạch, dùng QT-07 và QT-08 để điều chỉnh.", ],
    "remarks": ["Kế hoạch đã duyệt không bao giờ bị sửa trực tiếp, nên số liệu trong báo cáo luôn truy được về một bản cụ thể.",
                "Đơn đã hủy của kế hoạch đã hủy không sửa đổi được nữa; đơn mới tạo từ bản sửa đổi. Nhờ vậy một nhu cầu không có hai đơn."],
    "assumptions": ["Câu hỏi “Các chứng từ đó hủy được?” do người quyết định; hệ thống chỉ chặn khi còn chứng từ đã gửi.", DATE_NOTE],
}
amend["flows"] = [F("start", "again"), F("again", "cancel"), F("cancel", "check"), F("check", "live"), F("live", "void", "Không"), F("live", "possible", "Có"), F("possible", "undo", "Có"),
                  F("possible", "stay", "Không", "west"), F("undo", "again", "", "over"), F("void", "copy"), F("copy", "approve"), F("approve", "end")]

PROCESSES = [overview, forecast, lots, materials, approve, buy, make, control, track, cost, amend]
