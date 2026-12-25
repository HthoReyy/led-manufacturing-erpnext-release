# QT-08. Theo dõi kỳ đang chạy

![Sơ đồ Theo dõi kỳ đang chạy](QT-08_theo_doi_ky.svg)

Tệp BPMN 2.0 để mở và sửa: [QT-08_theo_doi_ky.bpmn](QT-08_theo_doi_ky.bpmn). Ảnh để chèn vào báo cáo: [QT-08_theo_doi_ky.png](QT-08_theo_doi_ky.png), [QT-08_theo_doi_ky.svg](QT-08_theo_doi_ky.svg).

## Phiếu quy trình

| Mục | Nội dung |
|---|---|
| Mục đích | Biết sớm khi bán lệch dự báo để làm thêm hoặc làm bớt |
| Bắt đầu khi | Hằng tuần trong kỳ bán |
| Kết thúc khi | Giữ kế hoạch; Sản lượng kỳ này đã điều chỉnh; Chênh lệch chuyển sang kỳ sau |
| Người nhận kết quả | Quản lý sản xuất |
| Người chịu trách nhiệm | Nhân viên kế hoạch (giả định của nhóm) |
| Vai trò tham gia | Nhân viên kế hoạch, Hệ thống (LED Planning, ERPNext) |
| Trong phạm vi | So sánh dự báo với đơn đã nhận, dự báo lại, đề xuất |
| Ngoài phạm vi | Theo dõi giao hàng và tồn thành phẩm thật |
| Chỉ số theo dõi | Chênh lệch %, tồn cuối dự kiến so với tồn an toàn |
| Màn hình | Bước 1, nút So với đơn đã nhận |
| Mã nguồn | `services/tracking.py` |
| Phiên bản | 1.0, ngày 24/12/2026 |

## Các bước

| # | Bước | Ai | Loại | Tiếp theo | Quy tắc, chứng từ |
|---|---|---|---|---|---|
| 1 | Hằng tuần trong kỳ bán | Nhân viên kế hoạch | Bắt đầu | 2 |  |
| 2 | Bấm So với đơn đã nhận | Nhân viên kế hoạch | Người, trên hệ thống | 3 |  |
| 3 | Cộng số đã đặt, so với dự báo đến hôm qua | Hệ thống (LED Planning, ERPNext) | Hệ thống | 4 | Đơn đã đặt được coi như đã bán (BR-015). Dữ liệu: đọc Sales Order, Work Order |
| 4 | Dự báo lại phần còn lại của kỳ | Hệ thống (LED Planning, ERPNext) | Hệ thống | 5 | Cùng phương pháp với kế hoạch |
| 5 | Tính tồn cuối dự kiến và đề xuất | Hệ thống (LED Planning, ERPNext) | Hệ thống | 6 | Tồn đầu + đã làm + còn làm − đã đặt − dự báo còn lại (BR-015) |
| 6 | Xem chênh lệch và đề xuất | Nhân viên kế hoạch | Người, trên hệ thống | 7 |  |
| 7 | Cần đổi sản lượng? | Nhân viên kế hoạch | Quyết định | Không: 8, Có: 9 |  |
| 8 | Giữ kế hoạch | Nhân viên kế hoạch | Kết thúc | – |  |
| 9 | Còn lô chưa bắt đầu? | Nhân viên kế hoạch | Quyết định | Có: 10, Không: 11 |  |
| 10 | Sửa số lượng trên Lệnh sản xuất nháp | Nhân viên kế hoạch | Người, trên hệ thống | 12 | Người dùng sửa trong ERPNext; kế hoạch đã duyệt không đổi. Lần so sau tính theo số lượng mới của lệnh |
| 11 | Nhập tồn cuối làm tồn đầu của kỳ sau | Nhân viên kế hoạch | Người, trên hệ thống | 13 | Ở kế hoạch nháp của kỳ sau, theo QT-02 |
| 12 | Sản lượng kỳ này đã điều chỉnh | Nhân viên kế hoạch | Kết thúc | – |  |
| 13 | Chênh lệch chuyển sang kỳ sau | Nhân viên kế hoạch | Kết thúc | – |  |

## Chạy thử với tình huống thật của bản demo

1. **LED Industrial Custom, Quý 4/2026.** Đến 24/12 dự báo 648 đèn nhưng mới đặt 151. Tồn cuối dự kiến 564 đèn, đề xuất làm bớt 524. Không còn lô nào chưa bắt đầu, nên số tồn được nhập làm tồn đầu của kỳ sau.
2. **LED Downlight 12W, Quý 4/2026.** Đã đặt 1.101 so với dự báo 839, vượt 31,3%. Hệ thống đề xuất làm thêm 316 đèn. Không còn lô nào chưa bắt đầu, nên phần thiếu phải đưa vào kỳ sau.
3. **Chênh lệch nhỏ.** Tồn cuối dự kiến gần bằng tồn an toàn. Nhân viên kế hoạch giữ kế hoạch và xem lại tuần sau.

## Phân tích

| Chỉ số | Số lượng |
|---|---|
| Hoạt động | 7 |
| Do người làm | 4 |
| Do hệ thống làm | 3 |
| Gửi thông tin | 0 |
| Quy trình con | 0 |
| Điểm quyết định | 2 |
| Lần chuyển việc giữa các vai trò | 2 |
| Vòng làm lại | 0 |
| Điểm chờ | 0 |
| Trạng thái kết thúc | 3 |
| Số đường đi từ đầu đến cuối (không tính vòng lặp) | 3 |

**Chuyển việc giữa các vai trò**

- Nhân viên kế hoạch → Hệ thống (LED Planning, ERPNext) (từ “Bấm So với đơn đã nhận” đến “Cộng số đã đặt, so với dự báo đến hôm qua”)
- Hệ thống (LED Planning, ERPNext) → Nhân viên kế hoạch (từ “Tính tồn cuối dự kiến và đề xuất” đến “Xem chênh lệch và đề xuất”)

**Vòng làm lại**

- Không có.

**Điểm chờ**

- Không có.

**Quyết định do người đưa ra**

- Cần đổi sản lượng? (Nhân viên kế hoạch)
- Còn lô chưa bắt đầu? (Nhân viên kế hoạch)

**Nhận xét**

- Hai tình huống trên cho thấy xem ở cuối kỳ là quá muộn: không còn lô để sửa. Nên xem hằng tuần từ đầu kỳ.
- Hệ thống đề xuất nhưng không tự sửa lệnh. Quyết định thuộc về nhân viên kế hoạch và quản lý.

Thời gian mỗi bước chưa được đo ở doanh nghiệp thật nên tài liệu không đưa ra thời gian trung bình của quy trình.

## Giả định khi vẽ

- Nhịp hằng tuần là đề xuất của nhóm, bằng khoảng cách 7 ngày giữa hai lần xem xét trong bài báo PPC-WLS. Hệ thống cho xem vào bất kỳ ngày nào.
- Số liệu của tình huống lấy từ bản demo nạp ngày 24/12/2026. Nạp vào ngày khác thì số có thể khác.
