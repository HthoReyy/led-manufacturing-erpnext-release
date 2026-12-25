# QT-04. Duyệt kế hoạch

![Sơ đồ Duyệt kế hoạch](QT-04_duyet_ke_hoach.svg)

Tệp BPMN 2.0 để mở và sửa: [QT-04_duyet_ke_hoach.bpmn](QT-04_duyet_ke_hoach.bpmn). Ảnh để chèn vào báo cáo: [QT-04_duyet_ke_hoach.png](QT-04_duyet_ke_hoach.png), [QT-04_duyet_ke_hoach.svg](QT-04_duyet_ke_hoach.svg).

## Phiếu quy trình

| Mục | Nội dung |
|---|---|
| Mục đích | Chốt một bộ số liệu duy nhất cho mua hàng và sản xuất |
| Bắt đầu khi | Kế hoạch nháp đã tính xong |
| Kết thúc khi | Kế hoạch đã duyệt |
| Người nhận kết quả | Nhân viên mua hàng, tổ sản xuất |
| Người chịu trách nhiệm | Quản lý sản xuất (giả định của nhóm) |
| Vai trò tham gia | Nhân viên kế hoạch, Quản lý sản xuất, Hệ thống (LED Planning, ERPNext) |
| Trong phạm vi | Rà soát, quyết định, kiểm tra điều kiện, chốt số liệu |
| Ngoài phạm vi | Duyệt nhiều cấp, duyệt ngân sách |
| Chỉ số theo dõi | Số lần phải điều chỉnh trước khi duyệt |
| Màn hình | Trang Tổng quan, nút Duyệt kế hoạch |
| Mã nguồn | `led_planning/doctype/led_plan/led_plan.py`, `api.py` |
| Phiên bản | 1.0, ngày 24/12/2026 |

## Các bước

| # | Bước | Ai | Loại | Tiếp theo | Quy tắc, chứng từ |
|---|---|---|---|---|---|
| 1 | Kế hoạch nháp đã tính xong | Nhân viên kế hoạch | Bắt đầu | 2 |  |
| 2 | Rà soát mục Cần chú ý của kế hoạch | Nhân viên kế hoạch | Người, trên hệ thống | 3 | Vật tư về trễ, máy thiếu giờ, sản phẩm khó dự báo |
| 3 | Xem sản lượng, tiền mua và cảnh báo | Quản lý sản xuất | Người, trên hệ thống | 4 |  |
| 4 | Đồng ý duyệt? | Quản lý sản xuất | Quyết định | Có: 5, Không: 8 |  |
| 5 | Bấm Duyệt kế hoạch | Quản lý sản xuất | Người, trên hệ thống | 6 | Cần quyền Submit của LED Plan; máy chủ kiểm tra quyền |
| 6 | Kiểm tra điều kiện duyệt | Hệ thống (LED Planning, ERPNext) | Hệ thống, theo quy tắc | 7 | Đã tính, số liệu còn mới, không trùng ngày với kế hoạch đã duyệt khác, mọi vật tư cần mua có nhà cung cấp |
| 7 | Đạt mọi điều kiện? | Hệ thống (LED Planning, ERPNext) | Quyết định | Đạt: 9, Không đạt: 8 |  |
| 8 | Điều chỉnh rồi tính lại kế hoạch | Nhân viên kế hoạch | Người, trên hệ thống | 2 | Theo QT-02 và QT-03 |
| 9 | Chốt số liệu và giá chuẩn | Hệ thống (LED Planning, ERPNext) | Hệ thống | 10 | Kế hoạch đã duyệt không thay đổi. Muốn đổi thì theo QT-10 |
| 10 | Kế hoạch đã duyệt | Hệ thống (LED Planning, ERPNext) | Kết thúc | – |  |

## Chạy thử với tình huống thật của bản demo

1. **Quý 2/2027.** Quản lý xem sản lượng 2.370 đèn và tiền mua 531.370.250 ₫, đồng ý, bấm duyệt. Hệ thống kiểm tra rồi chốt số liệu. Nút tạo đơn xuất hiện.
2. **Trùng kỳ.** Có người lập kế hoạch thứ hai cho Quý 1/2027 và bấm duyệt. Hệ thống từ chối và nêu tên kế hoạch đã duyệt cho các ngày đó.
3. **Số liệu đã cũ.** Kế hoạch kỳ trước bị đóng sau lần tính của bản nháp. Khi bấm duyệt, hệ thống tính thử lại, thấy lô và vật tư khác đi nên từ chối. Nhân viên kế hoạch bấm Tính lại, quản lý xem lại rồi duyệt.
4. **Nhân viên kế hoạch tự duyệt.** Tài khoản `kehoach` không có quyền Submit nên không thấy nút, và máy chủ từ chối nếu gọi trực tiếp.

## Phân tích

| Chỉ số | Số lượng |
|---|---|
| Hoạt động | 6 |
| Do người làm | 4 |
| Do hệ thống làm | 2 |
| Gửi thông tin | 0 |
| Quy trình con | 0 |
| Điểm quyết định | 2 |
| Lần chuyển việc giữa các vai trò | 4 |
| Vòng làm lại | 1 |
| Điểm chờ | 0 |
| Trạng thái kết thúc | 1 |
| Số đường đi từ đầu đến cuối (không tính vòng lặp) | 1 |

**Chuyển việc giữa các vai trò**

- Nhân viên kế hoạch → Quản lý sản xuất (từ “Rà soát mục Cần chú ý của kế hoạch” đến “Xem sản lượng, tiền mua và cảnh báo”)
- Quản lý sản xuất → Nhân viên kế hoạch (từ “Xem sản lượng, tiền mua và cảnh báo” đến “Điều chỉnh rồi tính lại kế hoạch”)
- Quản lý sản xuất → Hệ thống (LED Planning, ERPNext) (từ “Bấm Duyệt kế hoạch” đến “Kiểm tra điều kiện duyệt”)
- Hệ thống (LED Planning, ERPNext) → Nhân viên kế hoạch (từ “Kiểm tra điều kiện duyệt” đến “Điều chỉnh rồi tính lại kế hoạch”)

**Vòng làm lại**

- “Điều chỉnh rồi tính lại kế hoạch” quay lại “Rà soát mục Cần chú ý của kế hoạch”

**Điểm chờ**

- Không có.

**Quyết định do người đưa ra**

- Đồng ý duyệt? (Quản lý sản xuất)

**Nhận xét**

- Người lập và người duyệt là hai vai trò khác nhau. Đây là lần chuyển việc cần giữ.
- Hệ thống không gửi thông báo khi kế hoạch chờ duyệt hoặc đã duyệt. Hai bên báo nhau bằng kênh của nhà máy. Có thể thêm bằng Notification của ERPNext.

Thời gian mỗi bước chưa được đo ở doanh nghiệp thật nên tài liệu không đưa ra thời gian trung bình của quy trình.

## Giả định khi vẽ

- Việc nhân viên kế hoạch báo cho quản lý rằng kế hoạch đã sẵn sàng diễn ra ngoài hệ thống.
- Số liệu của tình huống lấy từ bản demo nạp ngày 24/12/2026. Nạp vào ngày khác thì số có thể khác.
