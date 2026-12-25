# Thiết kế hệ thống

Dành cho người viết chương thiết kế và hiện thực của báo cáo, và cho người đọc mã. Quy trình nghiệp vụ nằm ở [bpmn/](bpmn/README.md), nguồn của công thức ở
[CO_SO_LY_THUYET.md](CO_SO_LY_THUYET.md), cách dùng ở [HUONG_DAN_SU_DUNG.md](HUONG_DAN_SU_DUNG.md). Trang này có 5 sơ đồ chính;
31 sơ đồ chi tiết hơn (use case, DFD, hoạt động, trình tự, trạng thái, ERD) ở [SO_DO.md](SO_DO.md).

## 1. Nguyên tắc

1. **ERPNext giữ chứng từ.** App không sửa lõi Frappe hay ERPNext và không tự ghi sổ kho, sổ kế toán. App chỉ tạo Đơn mua hàng và Lệnh sản xuất ở dạng nháp, từ kế hoạch đã duyệt.
2. **Tách phần tính khỏi phần đọc ghi.** `engine/` tính thuần bằng Python, không biết ERPNext, nên kiểm thử được mà không cần cơ sở dữ liệu. `services/` đọc và ghi ERPNext.
3. **Kế hoạch đã duyệt không đổi.** Muốn sửa thì hủy và lập bản sửa đổi.
4. **Quyền được kiểm tra ở máy chủ**, không chỉ bằng cách ẩn nút.
5. **Mọi con số có lời giải thích trên trang**, và mọi giả định được ghi rõ.

## 2. Kiến trúc

<!-- so-do: TK-01_kien_truc -->
```mermaid
flowchart TB
  user["Trình duyệt<br/>Nhân viên kế hoạch · Quản lý sản xuất · Mua hàng"]
  subgraph app["App led_planning"]
    page["Trang Bảng kế hoạch<br/>page/led_planner (JavaScript)"]
    api["api.py<br/>kiểm tra quyền, nhận và trả dữ liệu"]
    services["services/<br/>đọc và ghi ERPNext"]
    engine["engine/<br/>dự báo · tồn an toàn · lô · san tải · mua hàng · mô phỏng · giá thành"]
    doctypes["DocType<br/>LED Plan và 4 bảng con · LED Production Event"]
  end
  subgraph erp["ERPNext v16 trên Frappe v16"]
    master["Danh mục<br/>Item · BOM · Workstation · Supplier · Item Price · Pricing Rule · Holiday List"]
    docs["Chứng từ<br/>Sales Order · Purchase Order · Purchase Receipt · Work Order · Stock Entry"]
  end
  db[("MariaDB")]
  user --> page --> api --> services
  services --> engine
  services --> doctypes
  services -->|đọc| master
  services -->|đọc; tạo bản nháp| docs
  doctypes --> db
  master --> db
  docs --> db
```

| Lớp | Tệp | Trách nhiệm |
|---|---|---|
| Giao diện | `led_planning/page/led_planner/` | Một trang, sáu thẻ: Tổng quan và năm bước. Chỉ hiển thị và gửi yêu cầu |
| API | `api.py` | 19 hàm cho trang. Mỗi hàm kiểm tra quyền trên kế hoạch trước khi đọc hoặc ghi |
| Dịch vụ | `services/demand.py`, `masters.py` | Đọc lịch sử nhu cầu, định mức, máy, lịch, báo giá, bậc giá, độ đúng hẹn |
| | `services/plan.py` | Tính một kế hoạch nháp, theo thứ tự ở mục 4 |
| | `services/orders.py`, `links.py` | Tạo đơn nháp; giữ liên kết đúng khi đơn bị xóa, hủy hoặc sửa đổi |
| | `services/control.py` | Tiến độ, sự cố, bốn phương án, ngày bảo trì |
| | `services/tracking.py`, `cost.py` | So kỳ đang chạy với đơn đã nhận; giá thành từng lô |
| Tính toán | `engine/forecasting.py`, `reconciliation.py` | PPC-WLS, Seasonal Naive, sai số, kiểu nhu cầu |
| | `engine/production.py` | Tồn an toàn, sản lượng, lô, san tải |
| | `engine/explosion.py`, `purchasing.py` | Bung định mức nhiều cấp, nhu cầu ròng, so sánh nhà cung cấp |
| | `engine/capacity.py`, `costing.py` | Mô phỏng từng ngày, đề xuất phương án, tách chênh lệch giá thành |

## 3. Mô hình dữ liệu

<!-- so-do: TK-02_erd_ke_hoach -->
```mermaid
erDiagram
  LED_PLAN ||--|{ LED_PLAN_ITEM : "sản phẩm"
  LED_PLAN ||--|{ LED_PLAN_DAY : "từng ngày"
  LED_PLAN ||--|{ LED_PLAN_LOT : "lô sản xuất"
  LED_PLAN ||--o{ LED_PLAN_MATERIAL : "lần giao vật tư"
  LED_PLAN ||--o{ LED_PRODUCTION_EVENT : "sự cố"
  LED_PLAN |o--o| LED_PLAN : "sửa đổi từ"
  LED_PLAN_ITEM }o--|| ITEM : "sản phẩm"
  LED_PLAN_ITEM }o--|| BOM : "định mức"
  LED_PLAN_LOT |o--o| WORK_ORDER : "mỗi lô một lệnh"
  LED_PLAN_MATERIAL }o--|| ITEM : "vật tư"
  LED_PLAN_MATERIAL }o--o| SUPPLIER : "nhà cung cấp"
  LED_PLAN_MATERIAL }o--o| PURCHASE_ORDER : "gom theo ngày đặt và nhà cung cấp"
  LED_PRODUCTION_EVENT }o--o| WORKSTATION : "máy"
  LED_PLAN {
    string plan_name
    date plan_date
    date from_date
    date to_date
    string forecast_method
    string safety_method
    percent service_level
    percent holding_rate
    percent min_on_time
    percent overtime_premium
    int docstatus "0 nháp, 1 duyệt, 2 hủy"
    check closed
  }
  LED_PLAN_ITEM {
    float forecast_qty
    float opening_stock
    float safety_stock
    float production_qty
    string demand_pattern
    percent wape_ppc_p "sai số 14 ngày"
    currency std_total "giá thành chuẩn"
  }
  LED_PLAN_DAY {
    date date
    float forecast_qty
    float production_qty
    float projected_stock
  }
  LED_PLAN_LOT {
    string lot
    float qty
    date sale_date
    date start_date
    date end_date
    date expected_finish
    json schedule "số lượng từng ngày"
    text replaced_orders "các lệnh đã hủy trước đó"
  }
  LED_PLAN_MATERIAL {
    date required_by
    float gross_qty
    float net_qty
    float order_qty
    currency rate
    date order_date
    date receipt_date
    percent on_time
    text replaced_orders "các đơn đã hủy trước đó"
  }
  LED_PRODUCTION_EVENT {
    string kind
    date from_date
    date to_date
    string response
    int late_lots
    currency extra_cost
  }
```

App thêm **một** trường vào DocType của ERPNext: `Supplier.on_time_rate`, tỷ lệ đúng hẹn nhập tay.

| DocType của ERPNext | App đọc để | App ghi |
|---|---|---|
| Sales Order | Lấy số lượng đặt theo ngày giao, làm lịch sử nhu cầu | Không |
| Item, BOM, Workstation, Holiday List | Định mức, công đoạn, giờ máy, đơn giá, lịch làm việc, tồn an toàn vật tư, lượng đặt tối thiểu | Không |
| Item Price, Pricing Rule, Supplier | Báo giá, thời gian giao, bậc giá, độ tin cậy | Không |
| Bin (tồn kho) | Tồn vật tư và thành phẩm | Không |
| Purchase Receipt | Đo tỷ lệ giao đúng hẹn trong 365 ngày | Không |
| Purchase Order | Biết đơn còn sống hay đã hủy, đã nhận bao nhiêu | Tạo bản nháp |
| Work Order | Tiến độ, hao hụt | Tạo bản nháp; đổi ngày xong và chi phí tăng ca của lệnh **còn nháp** |
| Stock Entry | Lượng và giá trị vật tư đã dùng, chi phí công đoạn, chi phí thêm | Không |

## 4. Tính một kế hoạch

<!-- so-do: TK-03_trinh_tu_tinh_ke_hoach -->
```mermaid
sequenceDiagram
  actor P as Nhân viên kế hoạch
  participant A as api.py
  participant S as services/plan.py
  participant E as engine/
  participant ERP as ERPNext
  P->>A: Tạo và tính
  A->>A: kiểm tra quyền ghi
  A->>S: calculate(plan)
  S->>ERP: Sales Order đến hôm trước ngày lập
  S->>E: forecasting.run
  E-->>S: dự báo từng ngày, sai số, kiểu nhu cầu
  S->>ERP: BOM, giờ máy, đơn giá
  S->>E: costing.standard
  E-->>S: giá thành chuẩn
  S->>E: safety_stock, plan_lots
  S->>S: cộng giờ máy của các kế hoạch đã duyệt khác
  S->>E: reach, level (san tải)
  E-->>S: lô, sản lượng từng ngày, giờ máy còn thiếu
  S->>ERP: tồn vật tư, báo giá, bậc giá, độ đúng hẹn
  S->>E: requirements, compare
  E-->>S: lượng mua, nhà cung cấp, ngày đặt
  S-->>A: kế hoạch nháp đã điền
  A->>ERP: lưu LED Plan
  A-->>P: trang Tổng quan
```

- Dự báo chỉ dùng dữ liệu **trước ngày lập**. Cần ít nhất 621 ngày lịch sử cho PPC-WLS; ít hơn thì dùng Seasonal Naive.
- Tính lại giữ nguyên lựa chọn của con người: tồn đầu kỳ nhập tay và nhà cung cấp chọn tay.
- Kết quả được lưu vào chứng từ. Mở trang chỉ đọc số đã lưu, không tính lại. Riêng bước 4, bước 5 và phần so với đơn đã nhận tính theo tiến độ lúc mở.

## 5. Vòng đời của kế hoạch

<!-- so-do: TK-04_trang_thai_ke_hoach -->
```mermaid
stateDiagram-v2
  [*] --> Nhap: Tạo và tính
  Nhap --> Nhap: Tính lại, sửa tồn đầu kỳ, đổi nhà cung cấp
  Nhap --> DaDuyet: Quản lý duyệt (Submit), khi số liệu còn mới
  DaDuyet --> DaDuyet: Tạo đơn nháp, ghi sự cố, theo dõi
  DaDuyet --> DaDong: Hết kỳ, từ đây chỉ xem
  DaDong --> DaDuyet: Mở lại, khi không trùng kỳ
  DaDuyet --> DaHuy: Hủy, khi không còn đơn đã gửi. Đơn nháp bị xóa theo
  DaHuy --> Nhap: Lập bản sửa đổi (Amend)
  DaDong --> [*]
  Nhap: Nháp
  DaDuyet: Đã duyệt
  DaDong: Đã đóng
  DaHuy: Đã hủy
```

Khi duyệt, hệ thống từ chối nếu kế hoạch chưa tính, có vật tư chưa có nhà cung cấp, trùng ngày với một kế hoạch đã duyệt còn mở, hoặc số liệu đã cũ.
Để biết số liệu còn mới hay không, `outdated()` tính thử lại trong bộ nhớ rồi so lô và dòng vật tư với bản đã lưu; khác thì phải bấm **Tính lại**.

Kế hoạch đã đóng chỉ xem được. Máy chủ kiểm tra điều này ở một chỗ, `check_running()` của `LED Plan`, cho việc tạo đơn và cho mọi thay đổi của Sự cố sản xuất, từ trang hay từ form.

**Tạo đơn không trùng.** Hàm tạo đơn đọc kế hoạch, các dòng con và trạng thái đơn bằng truy vấn có khóa (`SELECT … FOR UPDATE`), rồi chỉ tạo đơn cho lô hoặc lần giao
chưa có đơn còn sống. Đọc có khóa là cần thiết: một yêu cầu đọc thường chỉ thấy dữ liệu của lần đọc đầu tiên, nên có thể không thấy đơn mà người khác vừa tạo.
Bấm hai lần, hoặc hai người cùng bấm, vẫn ra đúng một đơn; người đến sau nhận 0 đơn. Đơn nháp bị xóa thì kế hoạch tạo lại được; đơn được sửa đổi (Amend) thì kế hoạch trỏ sang đơn mới.
Mỗi lô và mỗi lần giao nhớ các đơn đã hủy trước đó (`replaced_orders`), nên sửa đổi một đơn cũ bị từ chối khi đã có đơn khác còn sống cho cùng nhu cầu.

## 6. Mô phỏng sự cố

`engine/capacity.py` đi từng ngày, từ hôm nay đến khi mọi lô xong (tối đa 180 ngày sau hạn của lô cuối):

1. Tính giờ của từng máy trong ngày, trừ hỏng máy, bảo trì, thiếu người.
2. Xếp lô theo hạn sớm nhất. Mỗi công đoạn chỉ làm số lượng mà mọi công đoạn trước đã làm xong; module LED và bộ nguồn chạy song song.
3. Việc còn dư được chuyển sang máy cùng loại hoặc làm tăng ca, tùy phương án, trong giới hạn 4 giờ mỗi ngày và 40 giờ mỗi tháng trên mỗi máy.

Cùng một sự cố được mô phỏng bốn lần: không làm gì, máy cùng loại, tăng ca, cả hai. Phương án đề xuất có ít lô lỡ tuần bán nhất, rồi ít ngày trễ nhất, rồi ít tiền nhất.
Mọi kế hoạch đã duyệt còn mở dùng chung máy nên được mô phỏng cùng nhau.

## 7. Phân quyền

| Quyền | LED Production Planner | LED Production Manager | Purchase User / Purchase Manager | Manufacturing User / Manager |
|---|---|---|---|---|
| Xem LED Plan | Có | Có | Có | Có |
| Lập, sửa, tính, xóa bản nháp | Có | Có | | |
| Duyệt, hủy | | Có | | |
| Ghi và gỡ sự cố | | Có | | |
| Tạo Đơn mua hàng nháp | Theo quyền tạo Purchase Order của ERPNext | | | |
| Tạo Lệnh sản xuất nháp | Theo quyền tạo Work Order của ERPNext | | | |

Duyệt chính là quyền **Submit** của Frappe trên LED Plan. Trong bản demo: `kehoach` là người lập, `quanly` là quản lý, `muahang` là mua hàng; ai làm được việc gì xem ở
[HUONG_DAN_SU_DUNG.md](HUONG_DAN_SU_DUNG.md#2-ai-làm-gì).

## 8. Truy vết từ câu hỏi đến mã và kiểm thử

| Câu hỏi | Quy trình | Quy tắc | Mã | Kiểm thử tiêu biểu |
|---|---|---|---|---|
| 1. Bán bao nhiêu? | [QT-01](bpmn/QT-01_du_bao_ban.md) | BR-013 | `forecasting`, `reconciliation`, `services/demand` | Không bước nào thấy tương lai; tổng các mức khớp nhau |
| 2. Làm bao nhiêu? | [QT-02](bpmn/QT-02_san_luong_va_lo.md) | BR-001, 002, 005, 008, 009 | `production`, `services/plan` | Lô sau san tải vừa giờ máy hoặc báo giờ thiếu |
| 3. Mua gì, của ai? | [QT-03](bpmn/QT-03_vat_tu_va_nha_cung_cap.md), [QT-05](bpmn/QT-05_mua_vat_tu.md) | BR-003, 004, 010, 011, 012 | `explosion`, `purchasing`, `services/orders` | Tổng đơn nháp bằng tiền mua của kế hoạch |
| 4. Máy hỏng thì sao? | [QT-07](bpmn/QT-07_dieu_hanh_su_co.md) | BR-006, 016 | `capacity`, `services/control` | Áp dụng rồi gỡ thì ngày trở lại như trước |
| 5. Lô tốn bao nhiêu? | [QT-09](bpmn/QT-09_gia_thanh_lo.md) | BR-007, 014 | `costing`, `services/cost` | Năm nguyên nhân cộng lại bằng tổng chênh lệch |
| Kỳ đang chạy ra sao? | [QT-08](bpmn/QT-08_theo_doi_ky.md) | BR-015 | `services/tracking` | So sánh không làm đổi kế hoạch |

Nội dung từng quy tắc nằm trong các tệp `spec.md` của [010](../specs/010-quarterly-production-planning/spec.md), [011](../specs/011-planning-depth/spec.md)
và [012](../specs/012-theory-alignment/spec.md).

## 9. Yêu cầu phi chức năng

| Yêu cầu | Cách đạt | Kết quả đo |
|---|---|---|
| Quy mô | Phần tính thuần, gộp mọi sản phẩm vào bốn mô hình | 200 sản phẩm × 91 ngày: 49,5 giây (giới hạn 120). Chưa đo phần đọc, ghi ERPNext |
| Nâng cấp | Patch của Frappe | Dữ liệu Feature 011 lên 012: số đã lưu không đổi |
| Đồng thời | Đọc kế hoạch và đơn bằng khóa khi tạo đơn | Hai người cùng bấm qua HTTP, và một người đến sau với dữ liệu cũ: không trùng đơn |
| Truy vết | Lý do sửa tay nằm trong lịch sử chứng từ; lịch sử phiên bản của Frappe | Có kiểm thử |
| Minh bạch | Công thức, nguồn số liệu và sai số hiện trên trang | Có kiểm thử trình duyệt |
| Tái lập | Hạt giống cố định, LightGBM chạy tất định, phiên bản thư viện cố định | Lịch sử bán luôn giống nhau; kế hoạch phụ thuộc ngày nạp |

## 10. Triển khai bản demo

<!-- so-do: TK-05_trien_khai_docker -->
```mermaid
flowchart LR
  browser["Trình duyệt<br/>localhost:18511"] --> web
  subgraph compose["docker compose"]
    web["app<br/>frappe/erpnext:v16.54.0 + LightGBM, NumPy, SciPy"]
    maria[("db<br/>MariaDB 11.8")]
    redis["redis<br/>Redis 7"]
    web --> maria
    web --> redis
  end
  repo["Thư mục của repo<br/>(chỉ đọc)"] -.-> web
```

- Mã của app không nằm trong image mà được gắn từ thư mục của repo, nên `git pull` rồi khởi động lại là có mã mới.
- Lần chạy đầu, `scripts/demo_site.py serve` tạo site và nạp dữ liệu. Các lần sau mở ngay.
- Cổng chỉ mở cho chính máy đang chạy. Đây là bản demo, **không phải** cấu hình để vận hành thật: máy chủ web một tiến trình, tắt lịch chạy nền và email, không có HTTPS hay sao lưu.

| Thành phần | Bản Docker | Máy phát triển |
|---|---|---|
| Frappe / ERPNext | 16.55.2 / 16.54.0 | 16.56.0 / 16.54.0 |
| Python / MariaDB / Redis | 3.14.10 / 11.8 / 7 | 3.14.2 / 10.11.19 / 7 |
| LightGBM / NumPy / SciPy | 4.7.0 / 2.5.5 / 1.18.1 | 4.7.0 / 2.5.5 / 1.18.1 |

## 11. Quyết định thiết kế chính

| Quyết định | Lý do | Đánh đổi |
|---|---|---|
| Làm thành một app của ERPNext, không làm phần mềm riêng | Dùng ngay danh mục, chứng từ, phân quyền, kho và giá thành có sẵn | Phụ thuộc phiên bản v16 |
| Một chứng từ `LED Plan` cho cả năm bước | Duyệt một lần, truy vết ở một chỗ | Chứng từ có nhiều dòng con |
| Lô = tuần bán × sản phẩm = một Lệnh sản xuất với định mức nhiều cấp | Giá thành nằm trọn trên một chứng từ | Không gộp bán thành phẩm giữa các lô |
| Kết quả chốt trong chứng từ, không tính lại khi mở | Số đã duyệt không đổi khi dữ liệu gốc đổi | Muốn số mới phải bấm tính lại |
| San tải và chọn nhà cung cấp bằng quy tắc, không tối ưu | Giải thích được từng bước cho người dùng | Có thể không phải phương án rẻ nhất |
| Không dùng Material Request | Duyệt kế hoạch thay cho bước đó | Doanh nghiệp cần bước yêu cầu mua riêng phải bổ sung |
