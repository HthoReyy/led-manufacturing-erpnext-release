# Đặc tả Feature 008: Bảng điều hành ngoại lệ

**Ngày**: 2026-12-20 · **Trạng thái**: đặc tả và thiết kế đã duyệt ngày 2026-12-20
**Phạm vi được duyệt**: [owner-approval.md](../integration-006-008/owner-approval.md), D4 · **Thiết kế**: [plan.md](plan.md)

## 1. Vấn đề và quyết định

Mỗi sáng, người phụ trách cần biết việc gì phải xử lý trước, ảnh hưởng đơn nào, ai làm và đã xong chưa.

Planning Dashboard hiện tập trung vào forecast, kế hoạch đã lưu và Material Request. Nó chưa có vấn đề sản xuất, người phụ trách hoặc tình trạng xử lý.

**Trong phạm vi**: phần đầu trang Planning Dashboard, bảy loại ngoại lệ, nhận việc, ghi chú, tự đóng và mở lại.
**Ngoài phạm vi**: email, thông báo đẩy, quét theo lịch, đóng tay, giao việc cho người khác, cảnh báo từ đề xuất mua của Feature 005.

## 2. Kịch bản người dùng

**US1 – Biết việc cần làm (P1).** Người dùng mở Planning Dashboard và thấy danh sách xếp theo ngày ảnh hưởng.
**US2 – Nhận và ghi chú (P1).** Người phụ trách nhận việc, ghi chú, mở đúng chứng từ để xử lý.
**US3 – Xác nhận đã hết (P1).** Sau khi chứng từ gốc được sửa, lần kiểm tra kế tiếp đóng ngoại lệ. Nếu tái diễn thì mở lại, giữ lịch sử.

## 3. Yêu cầu chức năng

- **FR-001**: Bốn con số đầu trang: lệnh chạy được ngay, lệnh thiếu hoặc chờ vật tư, lệnh trễ hoặc có nguy cơ trễ, đơn hàng có nguy cơ trễ. Bấm vào để mở danh sách tương ứng.
- **FR-002**: Mỗi ngoại lệ hiện: vấn đề, ảnh hưởng, ngày ảnh hưởng, chứng từ gốc, vai trò phụ trách, người nhận, trạng thái và một hành động chính.
- **FR-003**: Kết quả lấy từ cùng phép tính với 006 và 007, không tính lại theo cách khác.
- **FR-004**: Chỉ kết quả kiểm tra nguồn đầy đủ mới được đóng ngoại lệ. Không đọc được nguồn thì giữ nguyên và ghi "Không có dữ liệu".
- **FR-005**: Không có nút hoặc API đóng bằng tay.
- **FR-006**: Ngoại lệ tái diễn được mở lại trên cùng bản ghi, tăng số lần xuất hiện và chờ người nhận mới.
- **FR-007**: Người dùng chỉ thấy ngoại lệ có chứng từ gốc mà họ đọc được. Con số đầu trang cũng đếm trong phạm vi đó.
- **FR-008**: Ghi giờ kiểm tra gần nhất ở đầu danh sách.

## 4. Bảy loại ngoại lệ

| Mã | Vấn đề | Phát hiện khi | Phụ trách | Hành động chính | Tự hết khi |
|---|---|---|---|---|---|
| E1 | Thiếu vật tư | Lệnh ở trạng thái Thiếu, hoặc hàng về sau ngày bắt đầu | Production Planner | Xem vật tư của lệnh | Lệnh Sẵn sàng hoặc hàng về kịp |
| E2 | Lệnh trễ | Lệnh Trễ hoặc Có nguy cơ trễ ở 006 | Production Manager | Mở lệnh; Planner có thêm "Lập lại kế hoạch" | Lệnh Đúng hạn hoặc hoàn thành |
| E3 | PO trễ | Dòng PO mà một lệnh đang chờ đã quá ngày, hoặc về sau ngày cần | Purchasing Officer | Mở Purchase Order | Đã nhận hàng hoặc ngày mới kịp |
| E4 | Quá tải máy chính | Tải một ngày vượt số giờ của máy | Production Planner | Xem tải máy ngày đó | Tải không còn vượt |
| E5 | Nhu cầu lệch kế hoạch | Lượng dòng Sales Order khác tổng lượng trong Production Plan đã submit | Production Planner | Mở Sales Order | Hai lượng khớp |
| E6 | Phương án chưa thực hiện | Phương án 007 đã duyệt, ngày Work Order chưa khớp | Production Manager | Mở phương án | Mọi lệnh đã đổi đúng, đã bắt đầu, hoặc phương án hết hiệu lực |
| E7 | Dữ liệu cần kiểm tra | Lệnh ở trạng thái Cần kiểm tra | Warehouse Officer | Mở Work Order | Đối chiếu được |

PO trễ nhưng không lệnh nào đang chờ thì không phải ngoại lệ, để danh sách chỉ gồm việc có ảnh hưởng.

**Mức độ**: "Gấp" khi ngày ảnh hưởng là hôm nay hoặc đã qua; "Sắp tới" cho trường hợp còn lại. Sắp xếp theo mức độ, ngày, rồi mã chứng từ.

**Trạng thái**

```text
Mới → Đang xử lý (có người nhận) → Đã hết (nguồn xác nhận)
 ↑____________________________________|  tái diễn: Mở lại
Mới → Đã hết  (nguồn tự hết trước khi có người nhận)
```

## 5. Nút và hành động

| Nút | Ai dùng | Kết quả | Khi lỗi | Chứng từ nguồn |
|---|---|---|---|---|
| Check Now (Kiểm tra lại) | Planner, Production Manager | Đọc lại nguồn; thêm, đóng hoặc mở lại ngoại lệ; hiện số thay đổi | "Không đọc đủ dữ liệu, chưa đóng ngoại lệ nào"; người khác đang kiểm tra: thử lại | Nguồn của cả bảy loại |
| Con số đầu trang | Mọi người xem được | Mở danh sách đã lọc | "Không có dữ liệu", không hiện 0 | Kết quả 006 |
| Take (Nhận việc) | Vai trò phụ trách hoặc Production Manager | Đang xử lý, ghi tên người nhận | "Đã có người nhận"; Manager được nhận thay | Bản ghi ngoại lệ |
| Add Note (Ghi chú) | Người nhận hoặc Production Manager | Thêm một dòng lịch sử | Nội dung trống hoặc quá 1.000 ký tự; người khác vừa cập nhật: tải lại | Bản ghi ngoại lệ |
| Hành động chính | Người đọc được chứng từ | Mở chứng từ hoặc màn hình đúng bản ghi | Ẩn nếu không có quyền | Theo bảng mục 4 |
| Resolved (Đã hết) | Mọi người xem được | Danh sách đã đóng, kèm giờ và lịch sử | – | Bản ghi ngoại lệ |

## 6. Quyền

| Vai trò | Thấy |
|---|---|
| Production Planner, Production Manager, Auditor | Cả bảy loại; Auditor chỉ xem |
| Purchasing Officer | E3: PO của mình đọc được, vật tư, ngày cần. **Không** thấy mã Work Order |
| Warehouse Officer | E1, E2, E7 và E3 với Work Order, PO đọc được |
| Shop Floor | E1, E2, E7 chỉ xem |
| Demand Planner và vai trò khác | Phần hiện có của dashboard, không có danh sách sản xuất |

Không cấp thêm quyền native. DocType mới chỉ cấp quyền Đọc; ghi qua service.

## 7. Tiêu chí nghiệm thu

| Mã | Điều kiện | Kết quả phải đạt |
|---|---|---|
| 008-AC-01 | Dữ liệu cài sẵn đủ bảy loại | Phát hiện đúng danh sách dự kiến, không thiếu, không thừa |
| 008-AC-02 | Lệnh vừa thiếu vừa trễ | Có cả E1 và E2, hai người phụ trách khác nhau |
| 008-AC-03 | PO trễ không ai chờ | Không có ngoại lệ |
| 008-AC-04 | Nhận việc, ghi chú | Trạng thái và lịch sử đúng người, đúng giờ |
| 008-AC-05 | Sửa chứng từ gốc rồi kiểm tra lại | Ngoại lệ tự đóng, có giờ đóng |
| 008-AC-06 | Vấn đề quay lại | Mở lại cùng bản ghi, lần thứ hai, còn lịch sử cũ |
| 008-AC-07 | Gọi API để đóng tay | Không có đường nào; ghi trực tiếp bị từ chối |
| 008-AC-08 | Một nguồn không đọc được | Không đóng gì; hiện "Không có dữ liệu" |
| 008-AC-09 | Purchasing mở trang và gọi API | Chỉ E3, không có mã Work Order trong dữ liệu trả về |
| 008-AC-10 | Hai người nhận cùng lúc; hai người cùng kiểm tra | Một người nhận; không có bản ghi trùng |
| 008-AC-11 | Người dùng Company khác | Không thấy gì, kể cả qua con số tổng |
| 008-AC-12 | Mọi hành động của 008 | Không chứng từ native nào thay đổi |
| 008-AC-13 | Phương án đã duyệt, Manager sửa xong ngày | E6 xuất hiện rồi tự hết |

## 8. Kết quả đo được

- **SC-001**: Tỷ lệ phát hiện đúng và số cảnh báo thừa so với danh sách cài sẵn.
- **SC-002**: Từ danh sách tới đúng chứng từ gốc trong một lần bấm.
- **SC-003**: Mục tiêu mở danh sách dưới 5 giây trên dữ liệu demo; sẽ ghi số đo thật.

## 9. Giả định và giới hạn

- Không quét nền. Giờ đóng là giờ kiểm tra, không phải giờ chứng từ thay đổi. Vấn đề xuất hiện rồi hết giữa hai lần kiểm tra không được ghi lại. (K5)
- Danh sách chỉ phản ánh dữ liệu đã nhập vào ERPNext.

**Quyết định nghiệp vụ của chủ dự án**: duyệt ngày 2026-12-20 ([chỉ thị](../integration-006-008/owner-design-approval.md)).

## 10. Ghi chú sau triển khai (2026-12-20, được nêu trong [biên bản nghiệm thu](../integration-006-008/acceptance-record.md))

- Khi Planner hoặc Production Manager mở trang, hệ thống kiểm tra một lần để ghi nhận việc đã hết. Vai trò khác chỉ đọc.
- "Late order" ghi rõ là **Late** hay **At Risk**, kèm ngày dự kiến, ngày kế hoạch và ngày khách.
- Vai trò không mở được Production Control (Auditor, Warehouse, Purchasing) được đưa thẳng tới chứng từ native.
- Ô "Claims requiring attention" có từ trước, không thuộc 008. Nó mất khoảng 33 giây với dữ liệu tải lớn của Feature 005 trên site demo. Phần mới không chờ ô này.
