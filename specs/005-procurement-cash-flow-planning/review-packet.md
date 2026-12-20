# Feature 005 – Hồ sơ duyệt đặc tả nghiệp vụ

Dành cho: chủ dự án và người phản biện học thuật · 19/12/2026 · Trạng thái: **đã duyệt ngày 19/12/2026** kèm làm rõ ([business-approval.md](business-approval.md)). Nội dung dưới đây giữ như lúc trình; bản hiện hành là [spec.md](spec.md) và [technical-review.md](technical-review.md)

## 1. Tính năng làm gì

Từ nhu cầu vật tư đã tính trong MRP, tính năng giúp người dùng gộp nhu cầu, so sánh nhà cung cấp (NCC), duyệt phương án mua và thấy trước lịch tiền phải trả. Nó **không đặt hàng và không hạch toán**.

MRP → Đề xuất mua → Người có quyền duyệt → *Phát hành theo Feature 003 (cấp phép riêng)* → Chứng từ ERPNext

Khi phát hành còn khóa, mọi phần hỗ trợ quyết định vẫn dùng được. Trang không có nút đặt hàng thay thế.

## 2. Phần nào thực hiện được mà vẫn truy vết chính xác

Kết luận từ đọc mã nguồn, chưa chạy thử.

| Trường hợp | Kết quả |
|---|---|
| Gộp nhiều dòng nhu cầu vào một PO | Được: mỗi dòng nhu cầu có một Material Request, PO có một dòng cho mỗi Material Request |
| Chia nhiều đợt giao | Được, nếu tổng đặt không vượt lượng trên Material Request |
| Lượng dư do tối thiểu hoặc quy cách đóng gói | **Chưa được**: chỉ tư vấn (quyết định D1) |

Feature 003 còn có hai giới hạn thực tế: phải phát hành đúng ngày lập MRP, và đợt mua trước phải nhận đủ hàng mới mở được đợt sau.

## 3. Các điểm đã sửa so với báo cáo khảo sát

- Bỏ hướng tạo PO không gắn Material Request.
- Bốn loại tiền chỉ cộng bằng giá trị ban đầu khi giá, thuế, số lượng không đổi. Chênh lệch được tách riêng.
- Tiền tạm ứng trừ vào hóa đơn được đọc từ chứng từ, không suy theo tỷ lệ.
- Số tiền thanh toán đã gồm thuế; so sánh NCC vẫn dùng giá trước thuế.

## 4. Ví dụ chính

Cần mua thêm 1.930 chip LED 3030.

| | NCC A | NCC B | NCC C |
|---|---|---|---|
| Đơn giá | 2.400 đ | 2.150 đ | 2.550 đ |
| Lượng đặt | 2.000 | 5.000 | 2.000 |
| Tổng tiền hàng | **4.800.000 đ** | 10.750.000 đ | 5.100.000 đ |
| Thiếu hàng | Không | Có, đến 13/01 | Không |

Hệ thống gợi ý A và giải thích vì sao B rẻ hơn theo đơn giá nhưng không phù hợp. Phương án A dư 70 chip nên hiện chỉ có giá trị tư vấn. Nếu kéo dài kỳ MRP và có thêm 300 chip nhu cầu thật, đơn 2.000 chip không còn lượng dư và có thể phát hành.

Ví dụ tiền: nếu 200 vỏ nhôm được xuất hóa đơn với giá cao hơn 1.000 đ/cái, tổng tăng đúng 220.000 đ (gồm thuế 10%) và hệ thống chỉ ra nguyên nhân.

Giá và thời gian giao của NCC A lấy từ dữ liệu demo. NCC B, C, mức tối thiểu, thuế và điều khoản là giả định minh họa.

## 5. Quyết định còn mở

| # | Câu hỏi | Đề xuất | Nếu chọn khác |
|---|---|---|---|
| **D1** | Xử lý lượng dư thế nào? | Chỉ tư vấn, giữ nguyên Feature 003 | Muốn phát hành lượng dư phải mở rộng Feature 003 thành một phạm vi riêng |
| **D2** | Production Manager có được xem giá NCC khi duyệt? | Có, chỉ giá nằm trong đề xuất cần duyệt | Nếu không, cần người duyệt khác có quyền xem giá |
| **D3** | Lượng tối thiểu theo NCC lấy từ đâu? ERPNext chỉ lưu theo mặt hàng | Purchasing Officer nhập, kèm nguồn tham chiếu | Nếu chỉ dùng mức của mặt hàng thì không so sánh được theo NCC |
| **D4** | Tạm ứng dự kiến ghi thế nào? Điều khoản ERPNext chỉ tính từ ngày hóa đơn | Nhập tỷ lệ và lý do trên đề xuất, gắn nhãn giả định | Nếu không, lịch tiền bỏ sót tạm ứng cho tới khi có phiếu chi |
| **D5** | Có lập site thử nghiệm riêng, bật Feature 003? | Đồng ý về nguyên tắc, cấp phép khi lập kế hoạch kỹ thuật | Nếu không, phần liên kết chứng từ chỉ được kiểm thử từng phần |

Đề xuất chưa cấp quyền mới nào. Quyền cụ thể sẽ trình ở cổng duyệt thiết kế.

## 6. Liên hệ luận văn

So sánh phương án mua, giao trễ và truy vết thiếu hụt thuộc mục tiêu gốc. Lịch thanh toán là phần mở rộng do chủ dự án duyệt. Hồ sơ hiện **không có góp ý nào của giảng viên** về mua hàng hay thanh toán, nên luận văn cần ghi đúng như vậy.

## 7. Tài liệu

[Đặc tả](spec.md) · [Ranh giới tích hợp và đối chiếu tiền](native-integration.md) · [Tình huống số](scenarios.md) · [tiêu chí nghiệm thu và truy vết](acceptance.md) (38 tiêu chí khi trình; hiện là 52, xem [traceability.md](traceability.md)) · [Yêu cầu gốc](owner-request.md) · [Báo cáo khảo sát](discovery-report.md)
