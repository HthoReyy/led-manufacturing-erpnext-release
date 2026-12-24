# Hoạch định sản xuất đèn LED trên ERPNext v16

Mã nguồn khóa luận tốt nghiệp. App `led_planning` giúp doanh nghiệp lập kế hoạch cho một kỳ bán sắp tới, ví dụ đầu tháng 1 lập kế hoạch
cho tháng 4 đến tháng 6, và trả lời năm câu hỏi:

| Bước | Câu hỏi |
|---|---|
| 1. Dự báo bán | Mỗi ngày bán bao nhiêu, cả kỳ bán bao nhiêu? |
| 2. Sản lượng | Cần sản xuất bao nhiêu, ngày nào làm bao nhiêu? |
| 3. Vật tư và nhà cung cấp | Mua gì, bao nhiêu, của ai, đặt ngày nào? |
| 4. Điều hành sản xuất | Máy hỏng, bảo trì hay thiếu người thì hàng có trễ không, nên đổi máy hay tăng ca? |
| 5. Giá thành lô | Lô này tốn bao nhiêu so với chuẩn, chênh lệch do đâu? |

![Trang Tổng quan](docs/images/1-overview.png)

Sales Order chỉ dùng làm lịch sử cho dự báo. App không xử lý bán hàng, giao hàng và chăm sóc khách hàng.

## Dự báo

- **PPC-WLS** là phương pháp chính, làm theo bài báo của nhóm: bốn mô hình LightGBM cho khối 1, 7, 14 và 28 ngày, sau đó điều hòa để
  các mức thời gian khớp nhau mà không lệch quá mức lượng nhu cầu trong thời gian bảo vệ.
- **Seasonal Naive** là phương pháp so sánh.

Mỗi kế hoạch cho thấy sai số của cả hai trên 84 ngày gần nhất đã biết, theo ngày, theo tuần và trên tổng 14 ngày như bài báo (P-WAPE),
kể cả khi PPC-WLS kém hơn.
Dự báo dùng lịch Tết và ngày lễ của nhà máy, và phân loại kiểu nhu cầu (đều, dao động, gián đoạn, thất thường).

## Nghiệp vụ sâu hơn (Feature 011)

- Tồn an toàn theo mức phục vụ, từ sai số dự báo đo được của 14 ngày.
- San tải lô theo giờ máy, cùng với việc của các kế hoạch đã duyệt khác; module và bộ nguồn làm song song theo định mức.
- Tồn an toàn của vật tư, lượng đặt tối thiểu, giá theo bậc (Pricing Rule), tỷ lệ đúng hẹn đo từ Phiếu nhập kho.
- So kỳ đang chạy với đơn đã nhận và dự báo lại phần còn lại, không đổi kế hoạch đã duyệt.
- Giá thành tách thêm hao hụt (Process Loss) và chi phí thêm ghi sau khi gửi Lệnh sản xuất.
- Mọi thay đổi bằng tay được ghi vào lịch sử kế hoạch kèm lý do.

## Cơ sở lý thuyết (Feature 012)

Mỗi quyết định và công thức được đối chiếu với bài báo PPC-WLS và các nghiên cứu đăng trên tạp chí Q1/Q2 hoặc hội nghị hạng A/B,
xem [CO_SO_LY_THUYET.md](docs/CO_SO_LY_THUYET.md). Những chỗ chưa khớp đã được sửa:

- Tồn an toàn theo công thức (5) của bài báo: phân vị của sai số đo trên tổng 14 ngày, gộp sản phẩm với nhóm cùng kiểu nhu cầu.
- San tải chỉ làm sớm khi chi phí giữ hàng còn rẻ hơn tăng ca; chi phí giữ hàng 20%/năm cũng được tính khi mua thêm để đạt bậc giá.
- Tỷ lệ đúng hẹn gộp số nhập tay với số đo được (ước lượng Beta), không còn ngưỡng 10 lần giao.
- Tăng ca tối đa 4 giờ mỗi ngày và 40 giờ mỗi tháng trên mỗi máy, theo Điều 107 Bộ luật Lao động 2019.
- Phân loại nhu cầu cần ít nhất 20 ngày có đơn, như bài báo.

## Chạy bản demo

Cần có Bench với Frappe v16, ERPNext v16, MariaDB, và các thư viện `lightgbm`, `numpy`, `scipy`.

```sh
PY=/workspace/development/lmd-bench/env/bin/python
$PY scripts/demo_site.py create      # lần đầu: tạo site riêng và nạp dữ liệu
$PY scripts/demo_site.py start       # mở http://localhost:18511
$PY scripts/demo_site.py save demo       # lưu dữ liệu demo
$PY scripts/demo_site.py restore demo    # trả dữ liệu demo về như lúc lưu
$PY scripts/demo_site.py stop
```

Nếu Bench chạy trong dev container của VS Code, phải chuyển cổng ra máy trước khi mở trình duyệt: tab **Ports** → **Forward a Port** → `18511`. VS Code không tự chuyển cổng này.

Dữ liệu demo tính theo ngày nạp. Nếu trình bày vào một ngày khác, nạp lại (dưới một phút):

```sh
$PY scripts/demo_site.py restore history && $PY scripts/demo_site.py seed && $PY scripts/demo_site.py save demo
```

Tài khoản: `kehoach@led.example` (lập kế hoạch), `quanly@led.example` (duyệt, điều hành), `muahang@led.example` (mua hàng).
Mật khẩu nằm trong tệp `users.json` của thư mục runtime, ngoài Git.

Cài vào một site khác: `bench --site TÊN_SITE install-app led_planning`. Site đang có dữ liệu của Feature 010 hoặc 011 nâng cấp bằng `migrate`;
kế hoạch cũ giữ nguyên số đã duyệt. Chưa thử nâng cấp từ các bản 001 đến 009.

## Kiểm thử

```sh
(cd custom_apps/led_planning && $PY -m unittest led_planning.tests.test_engine)   # thuật toán, không cần site
$PY scripts/demo_site.py test                                                     # trên site demo, tự hoàn tác
$PY specs/012-theory-alignment/checks/scale.py                                    # 200 sản phẩm, 91 ngày, dưới 120 giây
$PY specs/012-theory-alignment/checks/concurrency.py                              # hai người cùng tạo đơn; tự trả lại dữ liệu demo
$PY specs/012-theory-alignment/browser/journey.py /tmp/shots && $PY scripts/demo_site.py restore demo   # cả luồng trên trình duyệt
```

## Tài liệu

- [Hướng dẫn sử dụng](docs/HUONG_DAN_SU_DUNG.md) và [sơ đồ quy trình BPMN](docs/QUY_TRINH_KE_HOACH_QUY.bpmn)
- [Dữ liệu demo và các giả định](docs/DU_LIEU_DEMO.md)
- [Cơ sở lý thuyết](docs/CO_SO_LY_THUYET.md): nguồn của từng quyết định, công thức và ví dụ tính
- Feature 010: [đặc tả](specs/010-quarterly-production-planning/spec.md), [thiết kế](specs/010-quarterly-production-planning/plan.md) và [bằng chứng kiểm tra](specs/010-quarterly-production-planning/evidence.md)
- Feature 011: [đặc tả](specs/011-planning-depth/spec.md), [thiết kế](specs/011-planning-depth/plan.md) và [bằng chứng kiểm tra](specs/011-planning-depth/evidence.md)
- Feature 012: [đặc tả](specs/012-theory-alignment/spec.md), [thiết kế](specs/012-theory-alignment/plan.md) và [bằng chứng kiểm tra](specs/012-theory-alignment/evidence.md)
- [Lưu trữ](archive/README.md): sản phẩm và thí nghiệm cũ

Mọi giá, thời gian, nhà cung cấp và nhu cầu trong bản demo là số liệu tổng hợp, xem [DU_LIEU_DEMO.md](docs/DU_LIEU_DEMO.md).
