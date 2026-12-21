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

Mỗi kế hoạch cho thấy sai số của cả hai trên 84 ngày gần nhất đã biết, kể cả khi PPC-WLS kém hơn.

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

Cài vào một site khác: `bench --site TÊN_SITE install-app led_planning`. Bản này thay toàn bộ DocType cũ, chưa thử nâng cấp trên site đang có dữ liệu của bản cũ.

## Kiểm thử

```sh
(cd custom_apps/led_planning && $PY -m unittest led_planning.tests.test_engine)   # thuật toán, không cần site
$PY scripts/demo_site.py test                                                     # trên site demo, tự hoàn tác
```

## Tài liệu

- [Hướng dẫn sử dụng](docs/HUONG_DAN_SU_DUNG.md) và [sơ đồ quy trình BPMN](docs/QUY_TRINH_KE_HOACH_QUY.bpmn)
- [Đặc tả](specs/010-quarterly-production-planning/spec.md), [thiết kế](specs/010-quarterly-production-planning/plan.md) và [bằng chứng kiểm tra](specs/010-quarterly-production-planning/evidence.md)
- [Lưu trữ](archive/README.md): sản phẩm và thí nghiệm cũ

Mọi giá, thời gian, nhà cung cấp và nhu cầu trong bản demo là số liệu tổng hợp.
