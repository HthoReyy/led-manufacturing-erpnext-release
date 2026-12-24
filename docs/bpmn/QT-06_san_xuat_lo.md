# QT-06. Sản xuất một lô

![Sơ đồ Sản xuất một lô](QT-06_san_xuat_lo.svg)

Tệp BPMN 2.0 để mở và sửa: [QT-06_san_xuat_lo.bpmn](QT-06_san_xuat_lo.bpmn). Ảnh để chèn vào báo cáo: [QT-06_san_xuat_lo.png](QT-06_san_xuat_lo.png), [QT-06_san_xuat_lo.svg](QT-06_san_xuat_lo.svg).

## Phiếu quy trình

| Mục | Nội dung |
|---|---|
| Mục đích | Làm xong từng lô trước tuần bán và ghi lại giờ công, vật tư, hao hụt thật |
| Bắt đầu khi | Kế hoạch đã duyệt |
| Kết thúc khi | Lô sẵn sàng để bán |
| Người nhận kết quả | Bộ phận bán hàng (ngoài phạm vi) |
| Người chịu trách nhiệm | Quản lý sản xuất (giả định của nhóm) |
| Vai trò tham gia | Nhân viên kế hoạch, Hệ thống (LED Planning, ERPNext), Tổ sản xuất, Nhân viên kho |
| Trong phạm vi | Lệnh sản xuất, thẻ công việc, phiếu hoàn thành, kiểm tra cuối |
| Ngoài phạm vi | Cấp phát vật tư theo từng công đoạn, truy xuất số sê-ri, giao hàng |
| Chỉ số theo dõi | Lô xong đúng ngày, tỷ lệ hỏng, giờ thật so với giờ chuẩn |
| Màn hình | Bước 2, nút Tạo Lệnh sản xuất nháp; sau đó là Work Order, Job Card, Stock Entry của ERPNext |
| Mã nguồn | `services/orders.py`, phần còn lại là ERPNext |
| Phiên bản | 1.0, ngày 24/12/2026 |

## Các bước

| # | Bước | Ai | Loại | Tiếp theo | Quy tắc, chứng từ |
|---|---|---|---|---|---|
| 1 | Kế hoạch đã duyệt | Nhân viên kế hoạch | Bắt đầu | 2 |  |
| 2 | Bấm Tạo Lệnh sản xuất nháp | Nhân viên kế hoạch | Người, trên hệ thống | 3 | Nhân viên kế hoạch hoặc quản lý sản xuất |
| 3 | Tạo một lệnh nháp cho mỗi lô | Hệ thống (LED Planning, ERPNext) | Hệ thống | 4 | Số lượng, ngày và BOM theo kế hoạch; không tạo trùng. Dữ liệu: ghi Work Order (nháp) |
| 4 | Đến ngày bắt đầu lô | Nhân viên kế hoạch | Chờ | 5 |  |
| 5 | Kiểm tra và gửi Lệnh sản xuất | Nhân viên kế hoạch | Người, trên hệ thống | 6 | Submit Work Order |
| 6 | Tạo Thẻ công việc cho từng công đoạn | Hệ thống (LED Planning, ERPNext) | Hệ thống | 7 | ERPNext tạo Job Card |
| 7 | Tách nhánh | Tổ sản xuất | Tách nhánh song song | 8, 9 |  |
| 8 | Lắp module LED | Tổ sản xuất | Người, ngoài hệ thống | 10 | LED Module Bench. Ghi giờ trên Job Card |
| 9 | Lắp bộ nguồn | Tổ sản xuất | Người, ngoài hệ thống | 10 | Driver Assembly Bench. Ghi giờ trên Job Card |
| 10 | Lắp ráp cuối | Tổ sản xuất | Người, ngoài hệ thống | 11 | Final Assembly Bench. Chờ đủ module và bộ nguồn |
| 11 | Kiểm tra điện, ghi số hỏng | Tổ sản xuất | Người, ngoài hệ thống | 12 | Electrical Test Bench. Số hỏng là Process Loss |
| 12 | Đóng gói đèn đạt | Tổ sản xuất | Người, ngoài hệ thống | 13 | Packaging Bench |
| 13 | Lập phiếu hoàn thành, ghi chi phí thêm | Nhân viên kho | Người, trên hệ thống | 14 | Stock Entry loại Manufacture; tăng ca ghi ở Additional Costs |
| 14 | Trừ vật tư, nhập thành phẩm, tính giá trị lô | Hệ thống (LED Planning, ERPNext) | Hệ thống | 15 | ERPNext ghi sổ kho. Số liệu dùng cho QT-09 |
| 15 | Kiểm tra cuối trước tuần bán | Nhân viên kho | Người, ngoài hệ thống | 16 | Kế hoạch chừa 2 ngày |
| 16 | Lô sẵn sàng để bán | Nhân viên kho | Kết thúc | – |  |

## Chạy thử với tình huống thật của bản demo

1. **Quý 4/2026.** 41 lô, 39 lô đã xong, 2 lô đang làm. Mỗi lô có Lệnh sản xuất, Thẻ công việc và phiếu hoàn thành riêng.
2. **Lô có đèn hỏng.** Kiểm tra điện phát hiện một số đèn hỏng. Số này ghi vào Process Loss, thành phẩm nhập kho ít hơn, và QT-09 tính phần hao hụt vào giá thành của lô.
3. **Module xong trước bộ nguồn.** Hai cụm làm song song trên hai loại máy. Lắp ráp cuối chỉ bắt đầu khi cả hai đã có.

## Phân tích

| Chỉ số | Số lượng |
|---|---|
| Hoạt động | 12 |
| Do người làm | 9 |
| Do hệ thống làm | 3 |
| Gửi thông tin | 0 |
| Quy trình con | 0 |
| Điểm quyết định | 0 |
| Lần chuyển việc giữa các vai trò | 8 |
| Vòng làm lại | 0 |
| Điểm chờ | 1 |
| Trạng thái kết thúc | 1 |
| Số đường đi từ đầu đến cuối (không tính vòng lặp) | 1 |

**Chuyển việc giữa các vai trò**

- Nhân viên kế hoạch → Hệ thống (LED Planning, ERPNext) (từ “Bấm Tạo Lệnh sản xuất nháp” đến “Tạo một lệnh nháp cho mỗi lô”)
- Hệ thống (LED Planning, ERPNext) → Nhân viên kế hoạch (từ “Tạo một lệnh nháp cho mỗi lô” đến “Kiểm tra và gửi Lệnh sản xuất”)
- Nhân viên kế hoạch → Hệ thống (LED Planning, ERPNext) (từ “Kiểm tra và gửi Lệnh sản xuất” đến “Tạo Thẻ công việc cho từng công đoạn”)
- Hệ thống (LED Planning, ERPNext) → Tổ sản xuất (từ “Tạo Thẻ công việc cho từng công đoạn” đến “Lắp module LED”)
- Hệ thống (LED Planning, ERPNext) → Tổ sản xuất (từ “Tạo Thẻ công việc cho từng công đoạn” đến “Lắp bộ nguồn”)
- Tổ sản xuất → Nhân viên kho (từ “Đóng gói đèn đạt” đến “Lập phiếu hoàn thành, ghi chi phí thêm”)
- Nhân viên kho → Hệ thống (LED Planning, ERPNext) (từ “Lập phiếu hoàn thành, ghi chi phí thêm” đến “Trừ vật tư, nhập thành phẩm, tính giá trị lô”)
- Hệ thống (LED Planning, ERPNext) → Nhân viên kho (từ “Trừ vật tư, nhập thành phẩm, tính giá trị lô” đến “Kiểm tra cuối trước tuần bán”)

**Vòng làm lại**

- Không có.

**Điểm chờ**

- Đến ngày bắt đầu lô: vật tư của lô đã về và kiểm tra xong theo QT-05

**Quyết định do người đưa ra**

- Không có. Mọi rẽ nhánh do hệ thống xác định theo quy tắc.

**Nhận xét**

- Hai cụm bán thành phẩm chạy song song giúp lô ngắn hơn so với làm lần lượt. Mô phỏng ở QT-07 cũng theo cấu trúc này.
- Phần từ Job Card trở đi là chức năng gốc của ERPNext. LED Planning chỉ tạo lệnh nháp và đọc kết quả.

Thời gian mỗi bước chưa được đo ở doanh nghiệp thật nên tài liệu không đưa ra thời gian trung bình của quy trình.

## Giả định khi vẽ

- Tổ sản xuất và nhân viên kho được vẽ theo chứng từ của ERPNext; bản demo tạo sẵn các chứng từ này.
- Đèn hỏng ở kiểm tra điện được bỏ, không sửa lại. Quy trình sửa hàng hỏng nằm ngoài phạm vi.
- Số liệu của tình huống lấy từ bản demo nạp ngày 24/12/2026. Nạp vào ngày khác thì số có thể khác.
