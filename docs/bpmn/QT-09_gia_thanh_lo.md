# QT-09. Giá thành lô và đóng kỳ

![Sơ đồ Giá thành lô và đóng kỳ](QT-09_gia_thanh_lo.svg)

Tệp BPMN 2.0 để mở và sửa: [QT-09_gia_thanh_lo.bpmn](QT-09_gia_thanh_lo.bpmn). Ảnh để chèn vào báo cáo: [QT-09_gia_thanh_lo.png](QT-09_gia_thanh_lo.png), [QT-09_gia_thanh_lo.svg](QT-09_gia_thanh_lo.svg).

## Phiếu quy trình

| Mục | Nội dung |
|---|---|
| Mục đích | Biết mỗi lô tốn bao nhiêu so với chuẩn và vì sao |
| Bắt đầu khi | Có lô vừa nhập kho |
| Kết thúc khi | Kỳ đã đóng; Đã biết giá thành đến nay |
| Người nhận kết quả | Quản lý sản xuất, kế toán giá thành |
| Người chịu trách nhiệm | Quản lý sản xuất (giả định của nhóm) |
| Vai trò tham gia | Quản lý sản xuất, Hệ thống (LED Planning, ERPNext) |
| Trong phạm vi | Giá thành trực tiếp của lô: vật tư, giờ công và giờ máy, tăng ca, hao hụt |
| Ngoài phạm vi | Phân bổ chi phí chung, giá bán, lợi nhuận, bút toán kế toán |
| Chỉ số theo dõi | Số lô vượt chuẩn từ 5%, tổng chênh lệch theo nguyên nhân |
| Màn hình | Bước 5. Giá thành lô; chứng từ LED Plan, ô Đã đóng |
| Mã nguồn | `engine/costing.py`, `services/cost.py` |
| Phiên bản | 1.0, ngày 24/12/2026 |

## Các bước

| # | Bước | Ai | Loại | Tiếp theo | Quy tắc, chứng từ |
|---|---|---|---|---|---|
| 1 | Có lô vừa nhập kho | Quản lý sản xuất | Bắt đầu | 2 |  |
| 2 | Mở bước Giá thành lô | Quản lý sản xuất | Người, trên hệ thống | 3 |  |
| 3 | Đọc giờ công, vật tư và chi phí thật | Hệ thống (LED Planning, ERPNext) | Hệ thống | 4 | Work Order, Job Card, Stock Entry đã gửi. Dữ liệu: đọc Work Order, Job Card, Stock Entry |
| 4 | Tách chênh lệch theo năm nguyên nhân | Hệ thống (LED Planning, ERPNext) | Hệ thống | 5 | Giá vật tư, lượng vật tư, hao hụt, giờ công và giờ máy, tăng ca và chi phí thêm (BR-007, BR-014). Dữ liệu: đọc Giá chuẩn đã chốt ở LED Plan |
| 5 | Đưa lô vượt chuẩn từ 5% lên đầu | Hệ thống (LED Planning, ERPNext) | Hệ thống, theo quy tắc | 6 | Kèm nhãn nếu tăng ca đã áp dụng chưa được ghi |
| 6 | Có lô vượt chuẩn? | Hệ thống (LED Planning, ERPNext) | Quyết định | Không: 8, Có: 7 |  |
| 7 | Xem chi tiết vật tư và nguyên nhân chính | Quản lý sản xuất | Người, trên hệ thống | 8 |  |
| 8 | Kỳ đã kết thúc? | Quản lý sản xuất | Quyết định | Rồi: 9, Chưa: 10 | Hết kỳ bán, mọi lô đã làm xong |
| 9 | Đánh dấu Đã đóng trên kế hoạch | Quản lý sản xuất | Người, trên hệ thống | 11 | Từ đây kế hoạch chỉ xem được. Bỏ dấu để mở lại |
| 10 | Đã biết giá thành đến nay | Quản lý sản xuất | Kết thúc | – |  |
| 11 | Thôi giữ vật tư và giờ máy của kế hoạch | Hệ thống (LED Planning, ERPNext) | Hệ thống | 12 | Kế hoạch đã đóng không còn tính vào QT-02, QT-03 và QT-07 của kỳ khác |
| 12 | Kỳ đã đóng | Hệ thống (LED Planning, ERPNext) | Kết thúc | – |  |

## Chạy thử với tình huống thật của bản demo

1. **Quý 4/2026.** 5 trong 41 lô vượt chuẩn từ 5%. Nguyên nhân chính: giá vật tư ở 3 lô, tăng ca ở 1 lô, giờ công và giờ máy ở 1 lô.
2. **Lô W14-LED-DOWNLIGHT-9W.** Chuẩn 269.400 ₫, thực tế 292.496 ₫ một đèn, cao hơn 8,6%. Nguyên nhân lớn nhất là giờ công và giờ máy (35.520 ₫ cho cả lô), sau đó là giá vật tư (31.368 ₫).
3. **Kỳ chưa hết.** Quản lý xem giá thành của các lô đã xong, lô chưa làm hiện chi phí dự kiến. Kế hoạch vẫn mở.

## Phân tích

| Chỉ số | Số lượng |
|---|---|
| Hoạt động | 7 |
| Do người làm | 3 |
| Do hệ thống làm | 4 |
| Gửi thông tin | 0 |
| Quy trình con | 0 |
| Điểm quyết định | 2 |
| Lần chuyển việc giữa các vai trò | 4 |
| Vòng làm lại | 0 |
| Điểm chờ | 0 |
| Trạng thái kết thúc | 2 |
| Số đường đi từ đầu đến cuối (không tính vòng lặp) | 4 |

**Chuyển việc giữa các vai trò**

- Quản lý sản xuất → Hệ thống (LED Planning, ERPNext) (từ “Mở bước Giá thành lô” đến “Đọc giờ công, vật tư và chi phí thật”)
- Hệ thống (LED Planning, ERPNext) → Quản lý sản xuất (từ “Đưa lô vượt chuẩn từ 5% lên đầu” đến “Đánh dấu Đã đóng trên kế hoạch”)
- Hệ thống (LED Planning, ERPNext) → Quản lý sản xuất (từ “Đưa lô vượt chuẩn từ 5% lên đầu” đến “Xem chi tiết vật tư và nguyên nhân chính”)
- Quản lý sản xuất → Hệ thống (LED Planning, ERPNext) (từ “Đánh dấu Đã đóng trên kế hoạch” đến “Thôi giữ vật tư và giờ máy của kế hoạch”)

**Vòng làm lại**

- Không có.

**Điểm chờ**

- Không có.

**Quyết định do người đưa ra**

- Kỳ đã kết thúc? (Quản lý sản xuất)

**Nhận xét**

- Năm nguyên nhân cộng lại đúng bằng tổng chênh lệch, nên không có phần “không rõ”.
- Biện pháp sau khi biết nguyên nhân (đàm phán giá, sửa định mức) chưa có trong hệ thống; quản lý xử lý ngoài hệ thống.

Thời gian mỗi bước chưa được đo ở doanh nghiệp thật nên tài liệu không đưa ra thời gian trung bình của quy trình.

## Giả định khi vẽ

- Người xem giá thành và đóng kỳ là quản lý sản xuất.
- Số liệu của tình huống lấy từ bản demo nạp ngày 24/12/2026. Nạp vào ngày khác thì số có thể khác.
