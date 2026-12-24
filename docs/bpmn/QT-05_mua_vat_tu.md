# QT-05. Mua vật tư theo kế hoạch

![Sơ đồ Mua vật tư theo kế hoạch](QT-05_mua_vat_tu.svg)

Tệp BPMN 2.0 để mở và sửa: [QT-05_mua_vat_tu.bpmn](QT-05_mua_vat_tu.bpmn). Ảnh để chèn vào báo cáo: [QT-05_mua_vat_tu.png](QT-05_mua_vat_tu.png), [QT-05_mua_vat_tu.svg](QT-05_mua_vat_tu.svg).

## Phiếu quy trình

| Mục | Nội dung |
|---|---|
| Mục đích | Biến kế hoạch mua thành đơn thật và có vật tư trước khi lô bắt đầu |
| Bắt đầu khi | Kế hoạch đã duyệt |
| Kết thúc khi | Vật tư sẵn sàng cho lô |
| Người nhận kết quả | Tổ sản xuất |
| Người chịu trách nhiệm | Nhân viên mua hàng (giả định của nhóm) |
| Vai trò tham gia | Nhân viên mua hàng, Hệ thống (LED Planning, ERPNext), Nhân viên kho, Nhà cung cấp |
| Trong phạm vi | Tạo, kiểm tra, gửi đơn mua, nhận hàng |
| Ngoài phạm vi | Yêu cầu mua hàng (Material Request), hóa đơn, thanh toán, trả hàng |
| Chỉ số theo dõi | Tỷ lệ giao đúng hẹn, số đơn đặt trễ |
| Màn hình | Bước 3, nút Tạo Đơn mua hàng nháp; sau đó là Purchase Order và Purchase Receipt của ERPNext |
| Mã nguồn | `services/orders.py`, `services/links.py` |
| Phiên bản | 1.0, ngày 24/12/2026 |

## Các bước

| # | Bước | Ai | Loại | Tiếp theo | Quy tắc, chứng từ |
|---|---|---|---|---|---|
| 1 | Kế hoạch đã duyệt | Nhân viên mua hàng | Bắt đầu | 2 |  |
| 2 | Bấm Tạo Đơn mua hàng nháp | Nhân viên mua hàng | Người, trên hệ thống | 3 | Người mua hàng hoặc quản lý sản xuất |
| 3 | Tạo đơn nháp theo nơi bán và ngày đặt | Hệ thống (LED Planning, ERPNext) | Hệ thống | 4 | Bỏ qua dòng đã có đơn nên không tạo trùng. Giá và bậc giá lấy từ kế hoạch. Dữ liệu: ghi Purchase Order (nháp) |
| 4 | Đến ngày đặt hàng | Nhân viên mua hàng | Chờ | 5 |  |
| 5 | Kiểm tra đơn mua nháp | Nhân viên mua hàng | Người, trên hệ thống | 6 |  |
| 6 | Đơn còn đúng? | Nhân viên mua hàng | Quyết định | Đúng: 8, Chưa đúng: 7 |  |
| 7 | Sửa đơn nháp | Nhân viên mua hàng | Người, trên hệ thống | 8 | Hoặc xóa đơn: kế hoạch cho tạo lại đơn khác |
| 8 | Gửi (Submit) đơn cho nhà cung cấp | Nhân viên mua hàng | Gửi thông tin | 9 | Chứng từ Purchase Order |
| 9 | Hàng đến kho | Nhân viên kho | Chờ | 10 |  |
| 10 | Kiểm tra và lập Phiếu nhập kho | Nhân viên kho | Người, trên hệ thống | 11 | Purchase Receipt. Kế hoạch chừa 2 ngày kiểm tra đầu vào |
| 11 | Tăng tồn kho, ghi ngày nhận thật | Hệ thống (LED Planning, ERPNext) | Hệ thống | 12 | ERPNext ghi sổ kho. Ngày nhận dùng để đo tỷ lệ đúng hẹn ở kế hoạch sau (BR-012). Dữ liệu: ghi Stock Ledger, Purchase Receipt |
| 12 | Vật tư sẵn sàng cho lô | Hệ thống (LED Planning, ERPNext) | Kết thúc | – |  |

## Chạy thử với tình huống thật của bản demo

1. **Quý 2/2027.** Sau khi duyệt, `muahang` bấm một lần và có 17 đơn nháp, tổng 531.333.000 ₫, đúng bằng tiền mua của kế hoạch.
2. **Quý 1/2027.** Mọi lần giao đã có đơn (27 đơn: 14 đã gửi, 13 nháp chờ ngày đặt). Nút không còn, trang ghi “Mọi lần giao đã có Đơn mua hàng”.
3. **Xóa nhầm đơn nháp.** Kế hoạch gỡ liên kết với đơn đã xóa. Bấm tạo lần nữa thì chỉ đơn bị thiếu được tạo lại.

## Phân tích

| Chỉ số | Số lượng |
|---|---|
| Hoạt động | 7 |
| Do người làm | 4 |
| Do hệ thống làm | 2 |
| Gửi thông tin | 1 |
| Quy trình con | 0 |
| Điểm quyết định | 1 |
| Lần chuyển việc giữa các vai trò | 4 |
| Vòng làm lại | 0 |
| Điểm chờ | 2 |
| Trạng thái kết thúc | 1 |
| Số đường đi từ đầu đến cuối (không tính vòng lặp) | 2 |

**Chuyển việc giữa các vai trò**

- Nhân viên mua hàng → Hệ thống (LED Planning, ERPNext) (từ “Bấm Tạo Đơn mua hàng nháp” đến “Tạo đơn nháp theo nơi bán và ngày đặt”)
- Hệ thống (LED Planning, ERPNext) → Nhân viên mua hàng (từ “Tạo đơn nháp theo nơi bán và ngày đặt” đến “Kiểm tra đơn mua nháp”)
- Nhân viên mua hàng → Nhân viên kho (từ “Gửi (Submit) đơn cho nhà cung cấp” đến “Kiểm tra và lập Phiếu nhập kho”)
- Nhân viên kho → Hệ thống (LED Planning, ERPNext) (từ “Kiểm tra và lập Phiếu nhập kho” đến “Tăng tồn kho, ghi ngày nhận thật”)

**Vòng làm lại**

- Không có.

**Điểm chờ**

- Đến ngày đặt hàng: ngày đặt = ngày cần − thời gian giao, hệ thống tính sẵn
- Hàng đến kho: nhà cung cấp giao theo ngày hẹn trên đơn; hệ thống không nhắc khi quá hẹn

**Quyết định do người đưa ra**

- Đơn còn đúng? (Nhân viên mua hàng)

**Nhận xét**

- Không có bước Yêu cầu mua hàng: việc duyệt kế hoạch thay cho bước đó.
- “Hàng đến kho” là điểm chờ không có nhắc hạn. ERPNext có báo cáo đơn mua quá hẹn; hệ thống chưa tự cảnh báo lô nào bị ảnh hưởng.

Thời gian mỗi bước chưa được đo ở doanh nghiệp thật nên tài liệu không đưa ra thời gian trung bình của quy trình.

## Giả định khi vẽ

- Nhân viên kho lập Purchase Receipt. Bản demo tạo sẵn các phiếu này, không có tài khoản riêng cho kho.
- Số liệu của tình huống lấy từ bản demo nạp ngày 24/12/2026. Nạp vào ngày khác thì số có thể khác.
