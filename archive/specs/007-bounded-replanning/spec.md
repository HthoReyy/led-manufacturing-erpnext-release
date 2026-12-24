# Đặc tả Feature 007: Lập lại kế hoạch có giới hạn

**Ngày**: 2026-12-20 · **Trạng thái**: đặc tả và thiết kế đã duyệt ngày 2026-12-20
**Phạm vi được duyệt**: [owner-approval.md](../integration-006-008/owner-approval.md), D2 và D3 · **Thiết kế**: [plan.md](plan.md)

## 1. Vấn đề và quyết định

Khi nhu cầu, nguồn cung, tiến độ hoặc ưu tiên thay đổi, Planner cần xem nếu đổi thứ tự lệnh thì đơn nào kịp, đơn nào trễ và còn thiếu gì. Production Manager quyết định có chấp nhận hay không.

Hiện chỉ có phép so sánh đúng hai lệnh, không lưu, không có phê duyệt.

**Trong phạm vi**: Work Order **đã submit, chưa bắt đầu**, có đúng một công đoạn ở máy chính; đổi thứ tự; tính lại ngày; so sánh trước–sau; phê duyệt; theo dõi đã thực hiện trên ERPNext chưa.
**Ngoài phạm vi**: sửa Work Order, chia lô, đổi số lượng, chạy lại MRP, đặt mua, lệnh đang chạy, tối ưu tự động, nhiều máy.

Lệnh nháp vẫn có mặt ở 006. Nó chưa có kế hoạch công đoạn native, nên cần submit trước khi vào phương án. (K3)

## 2. Kịch bản người dùng

**US1 – Lập và so sánh (P1).** Planner chọn lý do, đổi thứ tự lệnh, bấm tính, xem kế hoạch hiện tại bên cạnh phương án.

**US2 – Phê duyệt (P1).** Manager xem tác động và phần còn thiếu, rồi duyệt hoặc từ chối.

**US3 – Thực hiện (P1).** Manager mở từng Work Order và sửa ngày trên ERPNext. Phương án tự báo đã thực hiện khi ngày khớp.

**US4 – Dự báo thay đổi (P2).** Khi lý do là dự báo, màn hình dẫn về MM Planning hoặc MTS Planning và không lập phương án.

## 3. Yêu cầu chức năng

- **FR-001**: Chỉ nhận lệnh đã submit, chưa chuyển vật tư, chưa ghi Job Card, chưa nhập thành phẩm. Lệnh khác hiện ở phần "Giữ nguyên" kèm lý do.
- **FR-002**: Planner chọn lý do: nhu cầu, nguồn cung, tiến độ hoặc ưu tiên, và nhập giải thích ngắn.
- **FR-003**: Với mỗi lệnh, hiện ngày trên Work Order, dự kiến nếu giữ thứ tự, dự kiến theo phương án, ngày giao của Sales Order, số ngày trễ và vật tư còn thiếu.
- **FR-004**: Hiện tổng hợp trước–sau: số lệnh trễ, tổng ngày trễ, số dòng vật tư còn thiếu, số lệnh chưa xếp được ngày.
- **FR-005**: Hiện trung thực khi phương án không cải thiện hoặc làm đơn khác trễ.
- **FR-006**: Gửi duyệt và phê duyệt đều tính lại từ dữ liệu hiện tại. Dữ liệu ảnh hưởng đã đổi thì từ chối và nêu điểm thay đổi.
- **FR-007**: Người lập hoặc gửi không được duyệt, kể cả khi có nhiều vai trò.
- **FR-008**: Phê duyệt không tạo, sửa, submit hay hủy chứng từ native nào.
- **FR-009**: Phương án đã duyệt cấp thứ tự ưu tiên cho phép phân tích ở 006. Giao diện không gọi đó là giữ chỗ.
- **FR-010**: Theo dõi từng lệnh: chưa đổi, đã đổi đúng, đã đổi khác, đã bắt đầu. Chỉ suy ra từ Work Order.
- **FR-011**: Lưu lịch sử: người, thời điểm, hành động, lý do, số liệu trước–sau.

## 4. Quy tắc nghiệp vụ

| Mã | Quy tắc |
|---|---|
| BR-001 Phần cố định | Lệnh đang chạy giữ ngày và vật tư. Tải máy còn lại của chúng được trừ trước, tính cả thời gian kế hoạch của Job Card chưa xong |
| BR-002 Thứ tự mặc định | Ưu tiên đang hiệu lực, rồi ngày kết thúc kế hoạch, rồi mã lệnh |
| BR-003 Ngày bắt đầu ở máy | Sớm nhất là ngày đủ vật tư và không sớm hơn hôm nay, cộng độ lệch công đoạn theo kế hoạch native |
| BR-004 Công suất | Một máy chính, số giờ mỗi ngày theo Workstation, sức chứa 1. Phần vượt trong ngày chuyển sang ngày kế tiếp |
| BR-005 Lệnh đợi vật tư | Lệnh phía sau được dùng máy trong khi lệnh phía trước đợi hàng, nhưng không lấy vật tư đã dành cho lệnh phía trước |
| BR-006 Không có ngày | Lệnh còn phần thiếu chưa có nguồn thì không xếp ngày. Phương án vẫn gửi duyệt được, với phần thiếu nêu rõ |
| BR-007 Trễ | So với ngày giao của dòng Sales Order. Không có Sales Order thì so với ngày kết thúc kế hoạch. Không có cả hai thì không đánh giá |
| BR-008 Một ưu tiên | Mỗi Company có tối đa một phương án đang hiệu lực. Phương án mới được duyệt thay thế phương án cũ. (K4) |
| BR-009 Trong ngày | Phương án phải được tính trong ngày gửi và ngày duyệt |
| BR-010 Hết hiệu lực | Lệnh đã bắt đầu, hoàn thành hoặc đóng thì tự rời danh sách ưu tiên |

**Trạng thái**

```text
Nháp → Chờ duyệt → Đã duyệt → Đã thay thế / Đã hủy
  ↑________|  ↘ Từ chối
 (rút về)
```

"Đã thực hiện" là thông tin suy ra từ Work Order, không phải trạng thái bấm tay.

## 5. Nút và hành động

| Nút | Ai dùng | Kết quả | Khi lỗi | Chứng từ nguồn |
|---|---|---|---|---|
| Move Up / Move Down | Planner | Đổi thứ tự trên màn hình, kết quả cũ bị xóa | – | Work Order |
| Calculate Plan (Tính phương án) | Planner | Bảng trước–sau. **Không lưu** | Nêu lệnh hoặc dữ liệu cần kiểm tra; không hiện kết quả một phần | Work Order, Job Card, Bin, PO, Sales Order, Workstation |
| Save Draft (Lưu nháp) | Planner | Một bản ghi Nháp | "Dữ liệu đã đổi, hãy tính lại" | Như trên |
| Submit for Approval (Gửi duyệt) | Planner lập bản nháp | Chờ duyệt | Từ chối nếu dữ liệu đổi, qua ngày, hoặc thiếu lý do; bản nháp giữ nguyên | Như trên |
| Withdraw (Rút về) | Người đã gửi | Về Nháp | "Phương án đã được quyết định" | – |
| Approve (Duyệt) | Production Manager khác người lập và gửi | Đã duyệt; thứ tự có hiệu lực; phương án cũ bị thay thế | Dữ liệu đổi: nêu điểm đổi. Hệ thống bận quá 15 giây: thử lại. Trường hợp nào cũng không lưu gì | Như trên |
| Reject (Từ chối) | Production Manager, như trên | Từ chối, bắt buộc có lý do | "Nhập lý do" | – |
| Cancel Plan (Hủy hiệu lực) | Production Manager | Bỏ ưu tiên, bắt buộc có lý do | Như trên | – |
| Open Work Order | Người đọc được lệnh | Form native để Manager **tự sửa** ngày | Ẩn nếu không có quyền | Work Order |
| Check Progress (Kiểm tra thực hiện) | Người đọc được phương án | Đọc lại ngày hiện tại | Giữ kết quả trước, ghi rõ giờ đọc | Work Order |
| Open MM Planning / Open MTS Planning | Planner, khi lý do là dự báo | Mở trang lập kế hoạch; không lập phương án | – | LED Forecast Version |

## 6. Quyền

| DocType mới | Planner | Production Manager | Auditor | Khác |
|---|---|---|---|---|
| LED Production Replan | Đọc | Đọc, trừ bản Nháp | Đọc | Không |

Không vai trò nào có quyền ghi trực tiếp; mọi thay đổi đi qua service. System Manager và Manufacturing Manager không được duyệt chỉ nhờ vai trò đó. Người có User Permission làm mất một phần lệnh cần tính sẽ bị từ chối, vì phương án thiếu dữ liệu có thể sai.

## 7. Tiêu chí nghiệm thu

| Mã | Điều kiện | Kết quả phải đạt |
|---|---|---|
| 007-AC-01 | Nguồn cung đổi: PO lùi ngày | Dự kiến hiện tại của lệnh bị ảnh hưởng lùi theo |
| 007-AC-02 | Ưu tiên đổi: đưa B lên trước A | B nhận vật tư trước; A hiện phần thiếu; tổng tồn dùng không vượt tồn có |
| 007-AC-03 | Nhu cầu đổi: ngày giao Sales Order sớm hơn | Số ngày trễ tính theo ngày giao mới |
| 007-AC-04 | Tiến độ đổi: lệnh đang chạy chiếm máy | Tải còn lại bị trừ trước khi xếp lệnh chưa chạy |
| 007-AC-05 | Lệnh đang chạy, nháp, dừng, không có hoặc có nhiều công đoạn ở máy chính | Nằm ở "Giữ nguyên", có lý do |
| 007-AC-06 | Phương án làm lệnh khác trễ thêm | Hiện rõ, không che |
| 007-AC-07 | Nguồn đổi giữa lúc gửi và duyệt | Từ chối, nêu điểm đổi, không lưu |
| 007-AC-08 | Nguồn đổi trong lúc đang duyệt | Duyệt trên dữ liệu đang được giữ, hoặc từ chối; không duyệt trên số cũ |
| 007-AC-09 | Hai Manager duyệt hai phương án cùng lúc | Chỉ một phương án hiệu lực |
| 007-AC-10 | Người lập có thêm vai trò Manager tự duyệt; gọi API trực tiếp | Từ chối |
| 007-AC-11 | Duyệt thành công | Không chứng từ native nào đổi số lượng hoặc thời điểm sửa |
| 007-AC-12 | Manager sửa ngày Work Order | Dòng chuyển sang đã đổi đúng; đủ mọi lệnh thì phương án "Đã thực hiện" |
| 007-AC-13 | Bấm Duyệt hai lần hoặc tải lại trang | Một quyết định, một dòng lịch sử |
| 007-AC-14 | Lý do là dự báo | Mở trang lập kế hoạch, không tạo bản ghi |
| 007-AC-15 | Tải của ngày vượt số giờ máy | Phần vượt sang ngày sau; không báo lỗi trắng trang |

## 8. Kết quả đo được

- **SC-001**: Trên dữ liệu demo, báo cáo số lệnh trễ, tổng ngày trễ và dòng vật tư thiếu trước–sau, kể cả khi không cải thiện.
- **SC-002**: Không chứng từ native nào thay đổi do hành động của 007.
- **SC-003**: Mục tiêu tính phương án dưới 5 giây và phê duyệt dưới 30 giây trên dữ liệu demo. Đây là mục tiêu chưa đo.

## 9. Giả định và giới hạn

- Kết quả là lịch theo ngày cho một máy chính, không phải lịch tối ưu. Mọi ngày dương lịch có cùng số giờ.
- Các công đoạn trước và sau giữ độ lệch ngày của kế hoạch native.
- ERPNext không có trường ưu tiên trên Work Order. Thứ tự chỉ nằm trong phương án và ngày mà Manager sửa.
- Sửa ngày Work Order không đổi ngày Job Card. 006 hiện ghi chú khi hai ngày khác nhau.
- Chia lô chỉ có ở phần so sánh hai lệnh sẵn có, không có phê duyệt.

**Quyết định nghiệp vụ của chủ dự án**: duyệt ngày 2026-12-20 ([chỉ thị](../integration-006-008/owner-design-approval.md)).

## 10. Ghi chú sau triển khai (2026-12-20, được nêu trong [biên bản nghiệm thu](../integration-006-008/acceptance-record.md))

- Sau khi duyệt, lệnh bị lùi lại có thể hiện "At Risk" ở 006 và 008 cho tới khi Manager sửa ngày Work Order, vì ngày native vẫn là ngày cũ.
- Lúc duyệt, hệ thống giữ các chứng từ nguồn cho tới khi lưu xong. Nếu người khác đang sửa một chứng từ nguồn, việc duyệt bị từ chối với thông báo thử lại.
