# QT-02. Sản lượng, tồn an toàn và lô sản xuất

![Sơ đồ Sản lượng, tồn an toàn và lô sản xuất](QT-02_san_luong_va_lo.svg)

Tệp BPMN 2.0 để mở và sửa: [QT-02_san_luong_va_lo.bpmn](QT-02_san_luong_va_lo.bpmn). Ảnh để chèn vào báo cáo: [QT-02_san_luong_va_lo.png](QT-02_san_luong_va_lo.png), [QT-02_san_luong_va_lo.svg](QT-02_san_luong_va_lo.svg).

## Phiếu quy trình

| Mục | Nội dung |
|---|---|
| Mục đích | Biết phải làm bao nhiêu, làm vào ngày nào, trên máy nào còn giờ |
| Bắt đầu khi | Đã có dự báo theo ngày |
| Kết thúc khi | Có lịch lô sản xuất |
| Người nhận kết quả | Nhân viên kế hoạch, tổ sản xuất |
| Người chịu trách nhiệm | Quản lý sản xuất (giả định của nhóm) |
| Vai trò tham gia | Nhân viên kế hoạch, Hệ thống (LED Planning, ERPNext) |
| Trong phạm vi | Tồn đầu kỳ, tồn an toàn thành phẩm, lô theo tuần, san tải |
| Ngoài phạm vi | Xếp lịch theo phút trên từng máy, tối ưu thứ tự đổi mã hàng |
| Chỉ số theo dõi | Giờ máy thiếu, số đèn phải làm sớm, tồn cuối kỳ so với tồn an toàn |
| Màn hình | Bước 2. Sản lượng |
| Mã nguồn | `engine/production.py`, `services/plan.py` |
| Phiên bản | 1.0, ngày 24/12/2026 |

## Các bước

| # | Bước | Ai | Loại | Tiếp theo | Quy tắc, chứng từ |
|---|---|---|---|---|---|
| 1 | Đã có dự báo theo ngày | Hệ thống (LED Planning, ERPNext) | Bắt đầu | 2 |  |
| 2 | Lấy tồn đầu kỳ | Hệ thống (LED Planning, ERPNext) | Hệ thống | 3 | Số nhập tay, tồn cuối của kế hoạch đã duyệt liền trước, hoặc tồn kho (BR-005). Dữ liệu: đọc LED Plan trước, tồn kho |
| 3 | Tính tồn an toàn theo cách nào? | Hệ thống (LED Planning, ERPNext) | Quyết định | Mức phục vụ: 4, Số ngày bán: 5 | Chưa đo được sai số thì dùng số ngày bán và có cảnh báo |
| 4 | Tính theo mức phục vụ, công thức (5) | Hệ thống (LED Planning, ERPNext) | Hệ thống, theo quy tắc | 6 | 1/3 phân vị của sản phẩm + 2/3 phân vị của nhóm cùng kiểu nhu cầu (BR-008) |
| 5 | Tính theo số ngày bán | Hệ thống (LED Planning, ERPNext) | Hệ thống, theo quy tắc | 6 | Số bán trung bình × số ngày (BR-008) |
| 6 | Tính lô cho từng tuần bán | Hệ thống (LED Planning, ERPNext) | Hệ thống | 7 | Cần làm = dự kiến bán + tồn an toàn − tồn đầu kỳ (BR-001, BR-002) |
| 7 | San tải theo giờ máy, làm sớm khi đáng | Hệ thống (LED Planning, ERPNext) | Hệ thống | 8 | Làm sớm khi giữ hàng rẻ hơn tăng ca (BR-009). Dữ liệu: đọc BOM, Workstation, kế hoạch đã duyệt khác |
| 8 | Đủ giờ máy? | Hệ thống (LED Planning, ERPNext) | Quyết định | Đủ: 10, Thiếu: 9 |  |
| 9 | Báo máy nào thiếu bao nhiêu giờ | Hệ thống (LED Planning, ERPNext) | Hệ thống | 10 | Mục Cần chú ý ở trang Tổng quan |
| 10 | Xem lô, tồn cuối kỳ và cảnh báo | Nhân viên kế hoạch | Người, trên hệ thống | 11 |  |
| 11 | Cần điều chỉnh? | Nhân viên kế hoạch | Quyết định | Không: 13, Có: 12 |  |
| 12 | Sửa tồn đầu kỳ (có lý do) hoặc tồn an toàn | Nhân viên kế hoạch | Người, trên hệ thống | 2 | Lý do được ghi vào lịch sử của kế hoạch (FR-021) |
| 13 | Có lịch lô sản xuất | Nhân viên kế hoạch | Kết thúc | – |  |

## Chạy thử với tình huống thật của bản demo

1. **LED Downlight 9W, Quý 2/2027.** Dự báo 996,8, tồn an toàn 33, tồn đầu kỳ 52,9. Cần làm 977 đèn, chia thành lô theo tuần. Không máy nào thiếu giờ.
2. **Quý 1/2027, thiếu giờ.** Sau khi cho 323 đèn làm sớm, Final Assembly Bench 2 vẫn thiếu 37,7 giờ. Hệ thống không chặn mà báo ở mục Cần chú ý để người dùng tính tăng ca hoặc máy khác.
3. **Có số kiểm kê.** Nhân viên kế hoạch sửa tồn đầu kỳ và ghi lý do. Hệ thống tính lại lô, vật tư và giá, và lưu lý do vào lịch sử.

## Phân tích

| Chỉ số | Số lượng |
|---|---|
| Hoạt động | 8 |
| Do người làm | 2 |
| Do hệ thống làm | 6 |
| Gửi thông tin | 0 |
| Quy trình con | 0 |
| Điểm quyết định | 3 |
| Lần chuyển việc giữa các vai trò | 3 |
| Vòng làm lại | 1 |
| Điểm chờ | 0 |
| Trạng thái kết thúc | 1 |
| Số đường đi từ đầu đến cuối (không tính vòng lặp) | 4 |

**Chuyển việc giữa các vai trò**

- Hệ thống (LED Planning, ERPNext) → Nhân viên kế hoạch (từ “San tải theo giờ máy, làm sớm khi đáng” đến “Xem lô, tồn cuối kỳ và cảnh báo”)
- Hệ thống (LED Planning, ERPNext) → Nhân viên kế hoạch (từ “Báo máy nào thiếu bao nhiêu giờ” đến “Xem lô, tồn cuối kỳ và cảnh báo”)
- Nhân viên kế hoạch → Hệ thống (LED Planning, ERPNext) (từ “Sửa tồn đầu kỳ (có lý do) hoặc tồn an toàn” đến “Lấy tồn đầu kỳ”)

**Vòng làm lại**

- “Sửa tồn đầu kỳ (có lý do) hoặc tồn an toàn” quay lại “Lấy tồn đầu kỳ”

**Điểm chờ**

- Không có.

**Quyết định do người đưa ra**

- Cần điều chỉnh? (Nhân viên kế hoạch)

**Nhận xét**

- Vòng “Cần điều chỉnh?” là vòng cố ý: người dùng thử nhiều mức phục vụ trước khi trình duyệt.
- Thiếu giờ chỉ là cảnh báo, không chặn việc duyệt. Quản lý cần xem mục Cần chú ý ở QT-04.

Thời gian mỗi bước chưa được đo ở doanh nghiệp thật nên tài liệu không đưa ra thời gian trung bình của quy trình.

## Giả định khi vẽ

- Sau mỗi điều chỉnh, hệ thống tính lại cả dự báo, lô và vật tư. Hình chỉ vẽ phần thuộc quy trình này.
- Số liệu của tình huống lấy từ bản demo nạp ngày 24/12/2026. Nạp vào ngày khác thì số có thể khác.
