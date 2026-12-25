# QT-07. Điều hành khi có sự cố hoặc bảo trì

![Sơ đồ Điều hành khi có sự cố hoặc bảo trì](QT-07_dieu_hanh_su_co.svg)

Tệp BPMN 2.0 để mở và sửa: [QT-07_dieu_hanh_su_co.bpmn](QT-07_dieu_hanh_su_co.bpmn). Ảnh để chèn vào báo cáo: [QT-07_dieu_hanh_su_co.png](QT-07_dieu_hanh_su_co.png), [QT-07_dieu_hanh_su_co.svg](QT-07_dieu_hanh_su_co.svg).

## Phiếu quy trình

| Mục | Nội dung |
|---|---|
| Mục đích | Chọn cách xử lý ít làm lỡ tuần bán nhất, với chi phí biết trước |
| Bắt đầu khi | Máy hỏng, thiếu người hoặc cần bảo trì |
| Kết thúc khi | Lịch sản xuất đã điều chỉnh; Giữ lịch cũ |
| Người nhận kết quả | Tổ sản xuất, nhân viên kế hoạch |
| Người chịu trách nhiệm | Quản lý sản xuất (giả định của nhóm) |
| Vai trò tham gia | Quản lý sản xuất, Hệ thống (LED Planning, ERPNext) |
| Trong phạm vi | Máy hỏng, thiếu người, tăng ca, bảo trì có kế hoạch |
| Ngoài phạm vi | Sửa chữa máy, chấm công, tính lương tăng ca |
| Chỉ số theo dõi | Số lô lỡ tuần bán, tổng ngày trễ, chi phí tăng ca |
| Màn hình | Bước 4. Điều hành sản xuất |
| Mã nguồn | `engine/capacity.py`, `services/control.py` |
| Phiên bản | 1.0, ngày 24/12/2026 |

## Các bước

| # | Bước | Ai | Loại | Tiếp theo | Quy tắc, chứng từ |
|---|---|---|---|---|---|
| 1 | Máy hỏng, thiếu người hoặc cần bảo trì | Quản lý sản xuất | Bắt đầu | 2 |  |
| 2 | Cần tìm ngày bảo trì? | Quản lý sản xuất | Quyết định | Không: 6, Có: 3 |  |
| 3 | Chọn máy và số ngày dừng | Quản lý sản xuất | Người, trên hệ thống | 4 |  |
| 4 | Thử từng ngày bắt đầu trong 8 tuần tới | Hệ thống (LED Planning, ERPNext) | Hệ thống | 5 |  |
| 5 | Chọn một trong năm ngày ít ảnh hưởng nhất | Quản lý sản xuất | Người, trên hệ thống | 6 |  |
| 6 | Nhập sự cố và giờ tăng ca tối đa | Quản lý sản xuất | Người, trên hệ thống | 7 | Máy, ngày, số ngày. Tăng ca tối đa nửa ngày làm việc (BR-016) |
| 7 | Mô phỏng bốn phương án cho mọi lô còn mở | Hệ thống (LED Planning, ERPNext) | Hệ thống | 8 | Không làm gì, chuyển máy cùng loại, tăng ca, cả hai (BR-006). Dữ liệu: đọc Work Order, máy, lịch, kế hoạch đã duyệt |
| 8 | Đề xuất phương án | Hệ thống (LED Planning, ERPNext) | Hệ thống, theo quy tắc | 9 | Ít lô lỡ tuần bán nhất, rồi ít ngày trễ nhất, rồi rẻ nhất |
| 9 | So sánh lô trễ, nguy cơ hết hàng, chi phí | Quản lý sản xuất | Người, trên hệ thống | 10 |  |
| 10 | Áp dụng một phương án? | Quản lý sản xuất | Quyết định | Có: 12, Không: 11 | Chỉ quản lý sản xuất có quyền áp dụng, chỉ với kế hoạch đã duyệt |
| 11 | Giữ lịch cũ | Quản lý sản xuất | Kết thúc | – |  |
| 12 | Ghi sự kiện, dời ngày xong dự kiến | Hệ thống (LED Planning, ERPNext) | Hệ thống | 13 | LED Production Event. Ghi ngày xong và chi phí tăng ca vào Lệnh sản xuất còn nháp. Dữ liệu: ghi Work Order, LED Production Event |
| 13 | Lịch sản xuất đã điều chỉnh | Hệ thống (LED Planning, ERPNext) | Kết thúc | – |  |

## Chạy thử với tình huống thật của bản demo

1. **Final Assembly Bench 1 hỏng 7 ngày, Quý 1/2027.** Không làm gì: 2 lô trễ, 1 lô lỡ tuần bán. Chỉ chuyển máy hoặc chỉ tăng ca 2 giờ mỗi ngày: còn 1 lô trễ 1 ngày. Làm cả hai: không lô nào trễ, thêm 10,8 giờ tăng ca và khoảng 324.500 ₫. Hệ thống đề xuất làm cả hai.
2. **Bảo trì Final Assembly Bench 1 trong 3 ngày.** Hệ thống thử 8 tuần tới và đưa năm ngày bắt đầu, trong đó ba ngày không làm lô nào trễ. Quản lý chọn một ngày rồi áp dụng.
3. **Nhân viên mua hàng thử kịch bản.** Tài khoản `muahang` xem được bốn phương án nhưng không áp dụng được. Lịch giữ nguyên.

## Phân tích

| Chỉ số | Số lượng |
|---|---|
| Hoạt động | 8 |
| Do người làm | 4 |
| Do hệ thống làm | 4 |
| Gửi thông tin | 0 |
| Quy trình con | 0 |
| Điểm quyết định | 2 |
| Lần chuyển việc giữa các vai trò | 5 |
| Vòng làm lại | 0 |
| Điểm chờ | 0 |
| Trạng thái kết thúc | 2 |
| Số đường đi từ đầu đến cuối (không tính vòng lặp) | 4 |

**Chuyển việc giữa các vai trò**

- Quản lý sản xuất → Hệ thống (LED Planning, ERPNext) (từ “Chọn máy và số ngày dừng” đến “Thử từng ngày bắt đầu trong 8 tuần tới”)
- Hệ thống (LED Planning, ERPNext) → Quản lý sản xuất (từ “Thử từng ngày bắt đầu trong 8 tuần tới” đến “Chọn một trong năm ngày ít ảnh hưởng nhất”)
- Quản lý sản xuất → Hệ thống (LED Planning, ERPNext) (từ “Nhập sự cố và giờ tăng ca tối đa” đến “Mô phỏng bốn phương án cho mọi lô còn mở”)
- Hệ thống (LED Planning, ERPNext) → Quản lý sản xuất (từ “Đề xuất phương án” đến “So sánh lô trễ, nguy cơ hết hàng, chi phí”)
- Quản lý sản xuất → Hệ thống (LED Planning, ERPNext) (từ “So sánh lô trễ, nguy cơ hết hàng, chi phí” đến “Ghi sự kiện, dời ngày xong dự kiến”)

**Vòng làm lại**

- Không có.

**Điểm chờ**

- Không có.

**Quyết định do người đưa ra**

- Cần tìm ngày bảo trì? (Quản lý sản xuất)
- Áp dụng một phương án? (Quản lý sản xuất)

**Nhận xét**

- Gỡ sự kiện khi máy chạy lại sớm: ngày xong dự kiến được tính lại như trước. Sửa hoặc xóa chứng từ LED Production Event cũng vậy.
- Kế hoạch đã đóng chỉ xem được, nên không ghi và không gỡ sự cố.
- ERPNext không cho sửa chi phí tăng ca trên lệnh đã gửi. Khi đó tăng ca phải ghi vào phiếu hoàn thành ở QT-06; QT-09 nhắc nếu thiếu.

Thời gian mỗi bước chưa được đo ở doanh nghiệp thật nên tài liệu không đưa ra thời gian trung bình của quy trình.

## Giả định khi vẽ

- Người phát hiện sự cố báo cho quản lý bằng kênh của nhà máy.
- Mô phỏng coi mỗi máy có tổ vận hành riêng.
- Số liệu của tình huống lấy từ bản demo nạp ngày 24/12/2026. Nạp vào ngày khác thì số có thể khác.
