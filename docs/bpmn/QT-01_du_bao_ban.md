# QT-01. Dự báo bán

![Sơ đồ Dự báo bán](QT-01_du_bao_ban.svg)

Tệp BPMN 2.0 để mở và sửa: [QT-01_du_bao_ban.bpmn](QT-01_du_bao_ban.bpmn). Ảnh để chèn vào báo cáo: [QT-01_du_bao_ban.png](QT-01_du_bao_ban.png), [QT-01_du_bao_ban.svg](QT-01_du_bao_ban.svg).

## Phiếu quy trình

| Mục | Nội dung |
|---|---|
| Mục đích | Cho biết mỗi ngày và cả kỳ sẽ bán khoảng bao nhiêu, dự báo sai cỡ nào |
| Bắt đầu khi | Cần kế hoạch cho kỳ bán mới |
| Kết thúc khi | Có dự báo theo ngày cho cả kỳ |
| Người nhận kết quả | Nhân viên kế hoạch (dùng cho QT-02) |
| Người chịu trách nhiệm | Quản lý sản xuất (giả định của nhóm) |
| Vai trò tham gia | Nhân viên kế hoạch, Hệ thống (LED Planning, ERPNext) |
| Trong phạm vi | Đọc lịch sử bán, dự báo, đo sai số, phân loại nhu cầu |
| Ngoài phạm vi | Ghi nhận đơn bán, dự báo theo từng khách hàng, dự báo giá |
| Chỉ số theo dõi | WAPE 14 ngày, theo ngày và theo tuần của PPC-WLS so với Seasonal Naive |
| Màn hình | Bước 1. Dự báo bán |
| Mã nguồn | `engine/forecasting.py`, `engine/reconciliation.py`, `services/demand.py` |
| Phiên bản | 1.0, ngày 24/12/2026 |

## Các bước

| # | Bước | Ai | Loại | Tiếp theo | Quy tắc, chứng từ |
|---|---|---|---|---|---|
| 1 | Cần kế hoạch cho kỳ bán mới | Nhân viên kế hoạch | Bắt đầu | 2 |  |
| 2 | Chọn kỳ bán, kho và phương pháp dự báo | Nhân viên kế hoạch | Người, trên hệ thống | 3 | Hệ thống điền sẵn quý kế tiếp chưa có kế hoạch. Mặc định PPC-WLS |
| 3 | Đọc lịch sử bán và ngày lễ | Hệ thống (LED Planning, ERPNext) | Hệ thống | 5 | Chỉ dùng đơn đã biết trước ngày lập kế hoạch. Dữ liệu: đọc Sales Order, Holiday List |
| 4 | Bổ sung đơn bán, BOM hoặc chọn Seasonal Naive | Nhân viên kế hoạch | Người, trên hệ thống | 3 | Thông báo lỗi nêu tên sản phẩm thiếu |
| 5 | Đủ dữ liệu để dự báo? | Hệ thống (LED Planning, ERPNext) | Quyết định | Đủ: 6, Thiếu: 4 | Sản phẩm phải có đơn bán trong 365 ngày và BOM mặc định. PPC-WLS cần lịch sử đủ dài |
| 6 | Huấn luyện bốn mô hình LightGBM | Hệ thống (LED Planning, ERPNext) | Hệ thống | 7 | Khối 1, 7, 14 và 28 ngày; lịch lễ Tết là biến đầu vào |
| 7 | Đo sai số 14 ngày tại 12 thời điểm gốc | Hệ thống (LED Planning, ERPNext) | Hệ thống | 8 | Dùng cho trọng số WLS và tồn an toàn ở QT-02 |
| 8 | Tính WAPE của hai phương pháp | Hệ thống (LED Planning, ERPNext) | Hệ thống | 9 | 84 ngày gần nhất: theo 14 ngày, theo ngày, theo tuần (BR-013) |
| 9 | Phương pháp đã chọn? | Hệ thống (LED Planning, ERPNext) | Quyết định | PPC-WLS: 10, Seasonal Naive: 11 |  |
| 10 | Dự báo PPC-WLS có đối chiếu nhất quán | Hệ thống (LED Planning, ERPNext) | Hệ thống | 12 | 35 nút dự báo mỗi 28 ngày, chiếu về một đường theo ngày |
| 11 | Lặp lại 7 ngày bán gần nhất | Hệ thống (LED Planning, ERPNext) | Hệ thống | 12 | Seasonal Naive |
| 12 | Phân loại kiểu nhu cầu theo ADI và CV² | Hệ thống (LED Planning, ERPNext) | Hệ thống, theo quy tắc | 13 | Ngưỡng 1,32 và 0,49; cần ít nhất 20 ngày có đơn (BR-013) |
| 13 | Xem dự báo, sai số và cảnh báo | Nhân viên kế hoạch | Người, trên hệ thống | 14 | Hàng gián đoạn hoặc thất thường: chỉ dùng tổng tuần và tổng kỳ |
| 14 | Có dự báo theo ngày cho cả kỳ | Nhân viên kế hoạch | Kết thúc | – |  |

## Chạy thử với tình huống thật của bản demo

1. **LED Downlight 9W, Quý 2/2027.** Bán gần như mỗi ngày nên thuộc kiểu Đều. PPC-WLS có WAPE 14 ngày 15,8%, tốt hơn Seasonal Naive 21,9%. Dự báo cả kỳ 997 đèn.
2. **LED Industrial Custom, Quý 2/2027.** Năm qua chỉ có đơn khoảng 54 ngày nên thuộc kiểu Thất thường. WAPE 14 ngày 135,0%, kém hơn Seasonal Naive 104,4%. Trang vẫn hiện cả hai số và khuyên lập kế hoạch theo tổng.
3. **Sản phẩm chưa từng bán.** Hệ thống dừng ở câu hỏi “Đủ dữ liệu để dự báo?” và nêu tên sản phẩm. Người dùng bổ sung đơn bán hoặc bỏ sản phẩm rồi tính lại.

## Phân tích

| Chỉ số | Số lượng |
|---|---|
| Hoạt động | 10 |
| Do người làm | 3 |
| Do hệ thống làm | 7 |
| Gửi thông tin | 0 |
| Quy trình con | 0 |
| Điểm quyết định | 2 |
| Lần chuyển việc giữa các vai trò | 4 |
| Vòng làm lại | 1 |
| Điểm chờ | 0 |
| Trạng thái kết thúc | 1 |
| Số đường đi từ đầu đến cuối (không tính vòng lặp) | 2 |

**Chuyển việc giữa các vai trò**

- Nhân viên kế hoạch → Hệ thống (LED Planning, ERPNext) (từ “Chọn kỳ bán, kho và phương pháp dự báo” đến “Đọc lịch sử bán và ngày lễ”)
- Hệ thống (LED Planning, ERPNext) → Nhân viên kế hoạch (từ “Đọc lịch sử bán và ngày lễ” đến “Bổ sung đơn bán, BOM hoặc chọn Seasonal Naive”)
- Nhân viên kế hoạch → Hệ thống (LED Planning, ERPNext) (từ “Bổ sung đơn bán, BOM hoặc chọn Seasonal Naive” đến “Đọc lịch sử bán và ngày lễ”)
- Hệ thống (LED Planning, ERPNext) → Nhân viên kế hoạch (từ “Phân loại kiểu nhu cầu theo ADI và CV²” đến “Xem dự báo, sai số và cảnh báo”)

**Vòng làm lại**

- “Bổ sung đơn bán, BOM hoặc chọn Seasonal Naive” quay lại “Đọc lịch sử bán và ngày lễ”

**Điểm chờ**

- Không có.

**Quyết định do người đưa ra**

- Không có. Mọi rẽ nhánh do hệ thống xác định theo quy tắc.

**Nhận xét**

- Hệ thống luôn đo cả hai phương pháp và hiện cả khi PPC-WLS kém hơn. Người lập kế hoạch là người chọn.
- Dự báo là phần tính lâu nhất: 48,8 trong 49,5 giây khi thử với 200 sản phẩm.

Thời gian mỗi bước chưa được đo ở doanh nghiệp thật nên tài liệu không đưa ra thời gian trung bình của quy trình.

## Giả định khi vẽ

- Các mô hình được huấn luyện khi lịch sử đủ dài, dù phương pháp được chọn là gì, vì trang so sánh cả hai. Lịch sử ngắn mà chọn Seasonal Naive thì hai bước huấn luyện và đo tại 12 thời điểm được bỏ qua cho PPC-WLS.
- Hình vẽ gộp ba lỗi dữ liệu (thiếu đơn bán, thiếu BOM, lịch sử ngắn) vào một câu hỏi.
- Số liệu của tình huống lấy từ bản demo nạp ngày 24/12/2026. Nạp vào ngày khác thì số có thể khác.
