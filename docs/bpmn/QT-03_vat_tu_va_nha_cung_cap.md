# QT-03. Vật tư và chọn nhà cung cấp

![Sơ đồ Vật tư và chọn nhà cung cấp](QT-03_vat_tu_va_nha_cung_cap.svg)

Tệp BPMN 2.0 để mở và sửa: [QT-03_vat_tu_va_nha_cung_cap.bpmn](QT-03_vat_tu_va_nha_cung_cap.bpmn). Ảnh để chèn vào báo cáo: [QT-03_vat_tu_va_nha_cung_cap.png](QT-03_vat_tu_va_nha_cung_cap.png), [QT-03_vat_tu_va_nha_cung_cap.svg](QT-03_vat_tu_va_nha_cung_cap.svg).

## Phiếu quy trình

| Mục | Nội dung |
|---|---|
| Mục đích | Biết mua gì, bao nhiêu, của ai, đặt ngày nào để kịp từng lô |
| Bắt đầu khi | Đã có lịch lô sản xuất |
| Kết thúc khi | Có kế hoạch mua vật tư |
| Người nhận kết quả | Nhân viên mua hàng (dùng cho QT-05) |
| Người chịu trách nhiệm | Quản lý sản xuất (giả định của nhóm) |
| Vai trò tham gia | Nhân viên kế hoạch, Hệ thống (LED Planning, ERPNext) |
| Trong phạm vi | Nhu cầu vật tư, lượng đặt, so sánh và chọn nhà cung cấp |
| Ngoài phạm vi | Đàm phán giá, đánh giá năng lực nhà cung cấp, hợp đồng khung |
| Chỉ số theo dõi | Tổng tiền mua, số vật tư về trễ, tỷ lệ đúng hẹn |
| Màn hình | Bước 3. Vật tư và nhà cung cấp |
| Mã nguồn | `engine/explosion.py`, `engine/purchasing.py`, `services/masters.py` |
| Phiên bản | 1.0, ngày 24/12/2026 |

## Các bước

| # | Bước | Ai | Loại | Tiếp theo | Quy tắc, chứng từ |
|---|---|---|---|---|---|
| 1 | Đã có lịch lô sản xuất | Hệ thống (LED Planning, ERPNext) | Bắt đầu | 2 |  |
| 2 | Nổ định mức nhiều cấp ra vật tư | Hệ thống (LED Planning, ERPNext) | Hệ thống | 3 | Cần có vật tư trước ngày bắt đầu lô, đã trừ ngày kiểm tra đầu vào (BR-003). Dữ liệu: đọc BOM, tồn kho, Item |
| 3 | Trừ tồn dùng được, gộp nhu cầu theo tháng | Hệ thống (LED Planning, ERPNext) | Hệ thống | 4 | Không dùng tồn an toàn; thiếu thì lần giao đầu mua bù (BR-011) |
| 4 | Ước lượng tỷ lệ đúng hẹn của từng nơi | Hệ thống (LED Planning, ERPNext) | Hệ thống | 5 | Số nhập tay tính như 10 lần giao, cộng các lần giao đo được trong 365 ngày (BR-012). Dữ liệu: đọc Supplier, Purchase Receipt |
| 5 | Tính lượng đặt, giá bậc và ngày đặt | Hệ thống (LED Planning, ERPNext) | Hệ thống | 7 | Lượng tối thiểu, quy cách đóng gói; mua lên bậc khi vẫn rẻ hơn sau chi phí giữ hàng (BR-010). Dữ liệu: đọc Item Price, Pricing Rule |
| 6 | Bổ sung báo giá trong ERPNext | Nhân viên kế hoạch | Người, trên hệ thống | 2 | Item Price có ghi nhà cung cấp, còn hiệu lực ở ngày lập |
| 7 | Mọi vật tư có báo giá? | Hệ thống (LED Planning, ERPNext) | Quyết định | Có: 8, Không: 6 |  |
| 8 | Xếp hạng nhà cung cấp | Hệ thống (LED Planning, ERPNext) | Hệ thống, theo quy tắc | 9 | Kịp hạn, đủ tin cậy (từ 90%), rồi tổng tiền thấp nhất (BR-004) |
| 9 | Xem đề xuất, so sánh mọi báo giá | Nhân viên kế hoạch | Người, trên hệ thống | 10 |  |
| 10 | Đổi nhà cung cấp? | Nhân viên kế hoạch | Quyết định | Không: 13, Có: 11 |  |
| 11 | Chọn nơi khác và ghi lý do | Nhân viên kế hoạch | Người, trên hệ thống | 12 |  |
| 12 | Tính lại dòng, lưu lựa chọn và lý do | Hệ thống (LED Planning, ERPNext) | Hệ thống | 13 | Lựa chọn được giữ khi tính lại kế hoạch (FR-021) |
| 13 | Có kế hoạch mua vật tư | Nhân viên kế hoạch | Kết thúc | – |  |

## Chạy thử với tình huống thật của bản demo

1. **Chip LED 3030, Quý 2/2027.** Pearl Opto rẻ nhất nhưng tỷ lệ đúng hẹn 80%. Viet LED rẻ thứ hai, đúng hẹn 21/24 lần, ước lượng 89,7%, vẫn dưới 90%. Hệ thống đề xuất Hanoi Electronic Parts.
2. **Tản nhiệt nhôm, Quý 4/2026.** Cần 966 cái, theo quy cách là 980. Mua 1.000 cái để được giảm 5%: 35.387.500 ₫ thay vì 36.505.000 ₫, chi phí giữ 20 cái thêm là 13.573 ₫. Hệ thống ghi “mua lên bậc 1.000”.
3. **Người dùng chọn khác.** Nhân viên kế hoạch chọn Viet LED và ghi lý do. Lựa chọn được giữ khi tính lại, lý do nằm trong phần Hoạt động của kế hoạch.

## Phân tích

| Chỉ số | Số lượng |
|---|---|
| Hoạt động | 9 |
| Do người làm | 3 |
| Do hệ thống làm | 6 |
| Gửi thông tin | 0 |
| Quy trình con | 0 |
| Điểm quyết định | 2 |
| Lần chuyển việc giữa các vai trò | 4 |
| Vòng làm lại | 1 |
| Điểm chờ | 0 |
| Trạng thái kết thúc | 1 |
| Số đường đi từ đầu đến cuối (không tính vòng lặp) | 2 |

**Chuyển việc giữa các vai trò**

- Hệ thống (LED Planning, ERPNext) → Nhân viên kế hoạch (từ “Tính lượng đặt, giá bậc và ngày đặt” đến “Bổ sung báo giá trong ERPNext”)
- Nhân viên kế hoạch → Hệ thống (LED Planning, ERPNext) (từ “Bổ sung báo giá trong ERPNext” đến “Nổ định mức nhiều cấp ra vật tư”)
- Hệ thống (LED Planning, ERPNext) → Nhân viên kế hoạch (từ “Xếp hạng nhà cung cấp” đến “Xem đề xuất, so sánh mọi báo giá”)
- Nhân viên kế hoạch → Hệ thống (LED Planning, ERPNext) (từ “Chọn nơi khác và ghi lý do” đến “Tính lại dòng, lưu lựa chọn và lý do”)

**Vòng làm lại**

- “Bổ sung báo giá trong ERPNext” quay lại “Nổ định mức nhiều cấp ra vật tư”

**Điểm chờ**

- Không có.

**Quyết định do người đưa ra**

- Đổi nhà cung cấp? (Nhân viên kế hoạch)

**Nhận xét**

- So sánh báo giá, việc lặp lại nhiều nhất, do hệ thống làm. Người chỉ quyết định khi muốn chọn khác đề xuất.
- Vật tư chưa có báo giá không làm hỏng cả kế hoạch: dòng ghi “Không có nhà cung cấp” và việc duyệt ở QT-04 bị chặn cho đến khi bổ sung.

Thời gian mỗi bước chưa được đo ở doanh nghiệp thật nên tài liệu không đưa ra thời gian trung bình của quy trình.

## Giả định khi vẽ

- Người bổ sung báo giá được vẽ là nhân viên kế hoạch. Trong ERPNext, ai có quyền tạo Item Price đều làm được.
- Số liệu của tình huống lấy từ bản demo nạp ngày 24/12/2026. Nạp vào ngày khác thì số có thể khác.
