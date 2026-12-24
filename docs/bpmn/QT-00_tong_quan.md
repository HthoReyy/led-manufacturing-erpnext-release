# QT-00. Tổng quan hoạch định sản xuất theo quý

![Sơ đồ Tổng quan hoạch định sản xuất theo quý](QT-00_tong_quan.svg)

Tệp BPMN 2.0 để mở và sửa: [QT-00_tong_quan.bpmn](QT-00_tong_quan.bpmn). Ảnh để chèn vào báo cáo: [QT-00_tong_quan.png](QT-00_tong_quan.png), [QT-00_tong_quan.svg](QT-00_tong_quan.svg).

## Phiếu quy trình

| Mục | Nội dung |
|---|---|
| Mục đích | Trả lời năm câu hỏi cho một kỳ bán sắp tới: bán bao nhiêu, làm gì, mua gì của ai và khi nào, xử lý sự cố thế nào, một lô tốn bao nhiêu so với chuẩn |
| Bắt đầu khi | Đến kỳ lập kế hoạch quý |
| Kết thúc khi | Lịch sản xuất đã điều chỉnh; Kỳ đã đóng |
| Người nhận kết quả | Quản lý sản xuất và ban giám đốc nhà máy |
| Người chịu trách nhiệm | Quản lý sản xuất (giả định của nhóm) |
| Vai trò tham gia | Nhân viên kế hoạch, Quản lý sản xuất, Nhân viên mua hàng, Kho và tổ sản xuất, Nhà cung cấp |
| Trong phạm vi | Từ lịch sử bán đến khi đóng kỳ. Năm bước trên trang Bảng kế hoạch và các chứng từ ERPNext tạo từ kế hoạch |
| Ngoài phạm vi | Bán hàng, giao hàng, chăm sóc khách hàng, thanh toán và kế toán công nợ |
| Chỉ số theo dõi | WAPE 14 ngày, giờ máy thiếu, số lô trễ, số lô vượt giá chuẩn từ 5% |
| Màn hình | Bảng kế hoạch, mục Tổng quan và năm bước |
| Mã nguồn | `custom_apps/led_planning/led_planning/api.py` |
| Phiên bản | 1.0, ngày 24/12/2026 |

## Các bước

| # | Bước | Ai | Loại | Tiếp theo | Quy tắc, chứng từ |
|---|---|---|---|---|---|
| 1 | Đến kỳ lập kế hoạch quý | Nhân viên kế hoạch | Bắt đầu | 2 |  |
| 2 | QT-01 Dự báo bán | Nhân viên kế hoạch | Quy trình con | 3 | Bước 1 trên trang Bảng kế hoạch. Dữ liệu: đọc Đơn bán hàng đã ghi trong ERPNext |
| 3 | QT-02 Sản lượng và lô sản xuất | Nhân viên kế hoạch | Quy trình con | 4 | Bước 2. Dữ liệu: đọc Định mức, máy, lịch nhà máy |
| 4 | QT-03 Vật tư và nhà cung cấp | Nhân viên kế hoạch | Quy trình con | 5 | Bước 3. Dữ liệu: đọc Tồn kho, báo giá, nhà cung cấp |
| 5 | QT-04 Duyệt kế hoạch | Quản lý sản xuất | Quy trình con | 6 | Số liệu được chốt sau khi duyệt |
| 6 | Kế hoạch được duyệt? | Quản lý sản xuất | Quyết định | Có: 7, Không, điều chỉnh: 2 |  |
| 7 | Tách nhánh | Quản lý sản xuất | Tách nhánh song song | 8, 9 |  |
| 8 | QT-08 Theo dõi kỳ đang chạy | Nhân viên kế hoạch | Quy trình con | 14 | Lặp lại trong kỳ bán |
| 9 | QT-05 Mua vật tư | Nhân viên mua hàng | Quy trình con | 10 | Mỗi nhà cung cấp và ngày đặt có một đơn |
| 10 | QT-06 Sản xuất các lô | Kho và tổ sản xuất | Quy trình con | 14 | Các lô và các lần giao hàng chạy gối đầu |
| 11 | Sự cố hoặc bảo trì | Kho và tổ sản xuất | Sự kiện xen ngang | 12 |  |
| 12 | QT-07 Điều hành khi có sự cố | Quản lý sản xuất | Quy trình con | 13 | Bước 4 |
| 13 | Lịch sản xuất đã điều chỉnh | Quản lý sản xuất | Kết thúc | – |  |
| 14 | QT-09 Giá thành lô, đóng kỳ | Quản lý sản xuất | Quy trình con | 15 | Bước 5 |
| 15 | Kỳ đã đóng | Quản lý sản xuất | Kết thúc | – |  |

## Chạy thử với tình huống thật của bản demo

1. **Quý 4/2026, đường chính.** Lập ngày 01/07/2026: dự báo 2.772 đèn, sản xuất 2.787 đèn trong 41 lô, tiền mua 646.139.000 ₫. Quản lý duyệt, 18 đơn mua đã gửi, 39 lô xong và 2 lô đang làm. Kỳ kết thúc thì xem giá thành và bấm Đã đóng.
2. **Quý 2/2027, chưa duyệt.** Kế hoạch còn nháp. Quản lý chưa đồng ý thì nhân viên kế hoạch đổi mức phục vụ hoặc nhà cung cấp, hệ thống tính lại rồi trình duyệt lần nữa.
3. **Quý 1/2027, có sự cố.** Trong khi các lô đang chạy, Final Assembly Bench 1 hỏng 7 ngày. Quản lý vào QT-07 chọn phương án, việc sản xuất vẫn tiếp tục.

## Phân tích

| Chỉ số | Số lượng |
|---|---|
| Hoạt động | 9 |
| Do người làm | 0 |
| Do hệ thống làm | 0 |
| Gửi thông tin | 0 |
| Quy trình con | 9 |
| Điểm quyết định | 1 |
| Lần chuyển việc giữa các vai trò | 8 |
| Vòng làm lại | 1 |
| Điểm chờ | 0 |
| Trạng thái kết thúc | 2 |
| Số đường đi từ đầu đến cuối (không tính vòng lặp) | 2 |

**Chuyển việc giữa các vai trò**

- Nhân viên kế hoạch → Quản lý sản xuất (từ “QT-03 Vật tư và nhà cung cấp” đến “QT-04 Duyệt kế hoạch”)
- Quản lý sản xuất → Nhân viên kế hoạch (từ “QT-04 Duyệt kế hoạch” đến “QT-08 Theo dõi kỳ đang chạy”)
- Quản lý sản xuất → Nhân viên mua hàng (từ “QT-04 Duyệt kế hoạch” đến “QT-05 Mua vật tư”)
- Quản lý sản xuất → Nhân viên kế hoạch (từ “QT-04 Duyệt kế hoạch” đến “QT-01 Dự báo bán”)
- Nhân viên kế hoạch → Quản lý sản xuất (từ “QT-08 Theo dõi kỳ đang chạy” đến “QT-09 Giá thành lô, đóng kỳ”)
- Nhân viên mua hàng → Kho và tổ sản xuất (từ “QT-05 Mua vật tư” đến “QT-06 Sản xuất các lô”)
- Kho và tổ sản xuất → Quản lý sản xuất (từ “QT-06 Sản xuất các lô” đến “QT-09 Giá thành lô, đóng kỳ”)
- Kho và tổ sản xuất → Quản lý sản xuất (từ “Sự cố hoặc bảo trì” đến “QT-07 Điều hành khi có sự cố”)

**Vòng làm lại**

- “Kế hoạch được duyệt?” quay lại “QT-01 Dự báo bán”

**Điểm chờ**

- Không có.

**Quyết định do người đưa ra**

- Kế hoạch được duyệt? (Quản lý sản xuất)

**Nhận xét**

- Kế hoạch được lập trước kỳ bán một quý hoặc hơn, nên có đủ thời gian cho nhà cung cấp giao chậm nhất (35 ngày).
- Mua vật tư, sản xuất và theo dõi chạy cùng lúc trong kỳ. Hình vẽ một lượt cho dễ đọc; thực tế mỗi đơn mua và mỗi lô có lượt riêng.

Thời gian mỗi bước chưa được đo ở doanh nghiệp thật nên tài liệu không đưa ra thời gian trung bình của quy trình.

## Giả định khi vẽ

- Sales Order chỉ là dữ liệu lịch sử. Việc nhận đơn của khách nằm ngoài phạm vi nên không có pool khách hàng.
- Vai trò kho và tổ sản xuất lấy theo chứng từ ERPNext (Purchase Receipt, Job Card, Stock Entry). Bản demo chỉ tạo sẵn ba tài khoản: kế hoạch, quản lý, mua hàng.
- Số liệu của tình huống lấy từ bản demo nạp ngày 24/12/2026. Nạp vào ngày khác thì số có thể khác.
