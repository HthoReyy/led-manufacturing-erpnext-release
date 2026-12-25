# QT-10. Sửa đổi kế hoạch đã duyệt

![Sơ đồ Sửa đổi kế hoạch đã duyệt](QT-10_sua_doi_ke_hoach.svg)

Tệp BPMN 2.0 để mở và sửa: [QT-10_sua_doi_ke_hoach.bpmn](QT-10_sua_doi_ke_hoach.bpmn). Ảnh để chèn vào báo cáo: [QT-10_sua_doi_ke_hoach.png](QT-10_sua_doi_ke_hoach.png), [QT-10_sua_doi_ke_hoach.svg](QT-10_sua_doi_ke_hoach.svg).

## Phiếu quy trình

| Mục | Nội dung |
|---|---|
| Mục đích | Đổi kế hoạch đã duyệt mà vẫn giữ được bản cũ để đối chiếu |
| Bắt đầu khi | Cần đổi kế hoạch đã duyệt |
| Kết thúc khi | Giữ kế hoạch, xử lý theo QT-07, QT-08; Bản sửa đổi đã duyệt |
| Người nhận kết quả | Nhân viên mua hàng, tổ sản xuất |
| Người chịu trách nhiệm | Quản lý sản xuất (giả định của nhóm) |
| Vai trò tham gia | Nhân viên kế hoạch, Quản lý sản xuất, Hệ thống (LED Planning, ERPNext) |
| Trong phạm vi | Hủy, sửa đổi và duyệt lại |
| Ngoài phạm vi | Thương lượng hủy đơn với nhà cung cấp |
| Chỉ số theo dõi | Số lần sửa đổi mỗi kỳ |
| Màn hình | Chứng từ LED Plan của ERPNext (Cancel, Amend) |
| Mã nguồn | `led_planning/doctype/led_plan/led_plan.py`, `services/links.py` |
| Phiên bản | 1.0, ngày 24/12/2026 |

## Các bước

| # | Bước | Ai | Loại | Tiếp theo | Quy tắc, chứng từ |
|---|---|---|---|---|---|
| 1 | Cần đổi kế hoạch đã duyệt | Quản lý sản xuất | Bắt đầu | 2 |  |
| 2 | Bấm Hủy trên chứng từ LED Plan | Quản lý sản xuất | Người, trên hệ thống | 4 | Cần quyền Cancel |
| 3 | Giữ kế hoạch, xử lý theo QT-07, QT-08 | Quản lý sản xuất | Kết thúc | – |  |
| 4 | Kiểm tra đơn mua và lệnh đã gửi | Hệ thống (LED Planning, ERPNext) | Hệ thống, theo quy tắc | 6 |  |
| 5 | Các chứng từ đó hủy được? | Quản lý sản xuất | Quyết định | Có: 7, Không: 3 | Đã nhận hàng hoặc đã sản xuất thì không nên hủy |
| 6 | Còn chứng từ đã gửi? | Hệ thống (LED Planning, ERPNext) | Quyết định | Không: 8, Có: 5 |  |
| 7 | Hủy đơn mua, lệnh sản xuất đã gửi | Quản lý sản xuất | Người, trên hệ thống | 2 | Trong ERPNext, bởi người có quyền trên từng chứng từ |
| 8 | Hủy kế hoạch, xóa các đơn còn nháp | Hệ thống (LED Planning, ERPNext) | Hệ thống | 9 | Hỏi xác nhận trước, nêu số đơn nháp. Kế hoạch đã hủy được giữ làm lịch sử |
| 9 | Bấm Sửa đổi, đổi số liệu và tính lại | Nhân viên kế hoạch | Người, trên hệ thống | 10 | Amend tạo bản mới có liên kết với bản cũ |
| 10 | QT-04 Duyệt kế hoạch | Quản lý sản xuất | Quy trình con | 11 |  |
| 11 | Bản sửa đổi đã duyệt | Quản lý sản xuất | Kết thúc | – |  |

## Chạy thử với tình huống thật của bản demo

1. **Quý 2/2027 vừa duyệt, đơn còn nháp.** Quản lý bấm Hủy, không có chứng từ nào đã gửi nên hủy được; 17 đơn mua và 39 lệnh sản xuất nháp bị xóa theo. Nhân viên kế hoạch bấm Sửa đổi, đổi mức phục vụ, tính lại, quản lý duyệt bản mới.
2. **Quý 1/2027 đã gửi 14 đơn mua.** Hệ thống từ chối và nêu tên một số đơn đã gửi. Vì hàng đã về và 9 lô đã bắt đầu, quản lý giữ kế hoạch, dùng QT-07 và QT-08 để điều chỉnh.

## Phân tích

| Chỉ số | Số lượng |
|---|---|
| Hoạt động | 6 |
| Do người làm | 3 |
| Do hệ thống làm | 2 |
| Gửi thông tin | 0 |
| Quy trình con | 1 |
| Điểm quyết định | 2 |
| Lần chuyển việc giữa các vai trò | 4 |
| Vòng làm lại | 2 |
| Điểm chờ | 0 |
| Trạng thái kết thúc | 2 |
| Số đường đi từ đầu đến cuối (không tính vòng lặp) | 2 |

**Chuyển việc giữa các vai trò**

- Quản lý sản xuất → Hệ thống (LED Planning, ERPNext) (từ “Bấm Hủy trên chứng từ LED Plan” đến “Kiểm tra đơn mua và lệnh đã gửi”)
- Hệ thống (LED Planning, ERPNext) → Quản lý sản xuất (từ “Kiểm tra đơn mua và lệnh đã gửi” đến “Hủy đơn mua, lệnh sản xuất đã gửi”)
- Hệ thống (LED Planning, ERPNext) → Nhân viên kế hoạch (từ “Hủy kế hoạch, xóa các đơn còn nháp” đến “Bấm Sửa đổi, đổi số liệu và tính lại”)
- Nhân viên kế hoạch → Quản lý sản xuất (từ “Bấm Sửa đổi, đổi số liệu và tính lại” đến “QT-04 Duyệt kế hoạch”)

**Vòng làm lại**

- “Các chứng từ đó hủy được?” quay lại “Giữ kế hoạch, xử lý theo QT-07, QT-08”
- “Hủy đơn mua, lệnh sản xuất đã gửi” quay lại “Bấm Hủy trên chứng từ LED Plan”

**Điểm chờ**

- Không có.

**Quyết định do người đưa ra**

- Các chứng từ đó hủy được? (Quản lý sản xuất)

**Nhận xét**

- Kế hoạch đã duyệt không bao giờ bị sửa trực tiếp, nên số liệu trong báo cáo luôn truy được về một bản cụ thể.
- Đơn đã hủy của kế hoạch đã hủy không sửa đổi được nữa; đơn mới tạo từ bản sửa đổi. Nhờ vậy một nhu cầu không có hai đơn.

Thời gian mỗi bước chưa được đo ở doanh nghiệp thật nên tài liệu không đưa ra thời gian trung bình của quy trình.

## Giả định khi vẽ

- Câu hỏi “Các chứng từ đó hủy được?” do người quyết định; hệ thống chỉ chặn khi còn chứng từ đã gửi.
- Số liệu của tình huống lấy từ bản demo nạp ngày 24/12/2026. Nạp vào ngày khác thì số có thể khác.
