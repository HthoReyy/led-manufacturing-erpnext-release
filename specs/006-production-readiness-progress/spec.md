# Đặc tả Feature 006: Sẵn sàng và tiến độ sản xuất

**Ngày**: 2026-12-20 · **Trạng thái**: đặc tả và thiết kế đã duyệt ngày 2026-12-20, kèm điều kiện K1, K2
**Phạm vi được duyệt**: [owner-approval.md](../integration-006-008/owner-approval.md) · **Thiết kế**: [plan.md](plan.md)

## 1. Vấn đề và quyết định

Production Manager và Planner cần biết: lệnh nào chạy được ngay, lệnh nào phải chờ, chờ vật tư gì và đến khi nào.

Trang Production Control hiện trả lời sai trong ba trường hợp đã tái hiện ngày 2026-12-20 bằng hàm tính thuần:

| Lỗi | Hiện tại |
|---|---|
| L1 | Hai lệnh cùng cần 10 đơn vị, kho có 10, cả hai đều "Ready" |
| L2 | Lệnh đã nhập kho một phần bằng Stock Entry loại Manufacture bị chuyển sang "Needs Review" |
| L3 | Lệnh trễ chỉ hiện "At Risk", che mất tình trạng vật tư |

Đọc mã còn thấy hai lỗi, chưa chạy trên site:

| Lỗi | Hiện tại |
|---|---|
| L4 | Tải máy bỏ qua "Từ ngày" khi đã chọn "Đến ngày" |
| L5 | So sánh công suất trừ `reserved_qty_for_production`, trong khi native tính số này từ chính các lệnh đang so sánh. Lệnh đã submit vì thế có thể bị báo thiếu dù đủ hàng |

**Trong phạm vi**: tình trạng vật tư, ngày dự kiến đủ, tiến độ, tải máy theo ngày, sửa L1–L5.
**Ngoài phạm vi**: giữ chỗ, tạo hoặc sửa chứng từ native, nhiều máy cho một công đoạn, ca làm, ngày nghỉ, nhu cầu của Production Plan chưa có Work Order.

## 2. Kịch bản người dùng

**US1 – Xem lệnh nào chạy được (P1).** Planner hoặc Production Manager mở Production Control, chọn Company, thấy từng lệnh với tình trạng vật tư, ngày dự kiến đủ và lượng làm được ngay.

**US2 – Theo dõi tiến độ (P1).** Sau khi xưởng ghi Job Card và kho nhập một phần thành phẩm, lượng hoàn thành, còn lại và đang ở WIP khớp với chứng từ native.

**US3 – Xem tải máy (P2).** Người dùng lọc tải máy theo khoảng ngày và mở được Job Card liên quan.

## 3. Yêu cầu chức năng

- **FR-001**: Tính tình trạng vật tư cho mọi Work Order nháp hoặc đã submit còn mở của Company. Bộ lọc chỉ thu hẹp phần hiển thị, không đổi kết quả tính.
- **FR-002**: Mỗi đơn vị tồn kho hoặc hàng đang về chỉ được tính cho một lệnh, theo thứ tự ở BR-002.
- **FR-003**: Mỗi lệnh có hai thông tin độc lập: tình trạng vật tư và tình trạng tiến độ.
- **FR-004**: Với mỗi vật tư, hiện lượng cần, đã chuyển, đã dùng, có thể dùng ngay, còn thiếu, ngày dự kiến đủ và chứng từ nguồn.
- **FR-005**: Hiện lượng thành phẩm làm được ngay với vật tư hiện có.
- **FR-006**: Chấp nhận chứng từ chuyển vật tư, tiêu hao và Manufacture đã submit. Đối chiếu với Stock Ledger và bộ đếm của Work Order.
- **FR-007**: Trường hợp không đối chiếu được chuyển sang "Cần kiểm tra" kèm lý do dễ hiểu, không đoán số.
- **FR-008**: Bộ lọc tải máy áp dụng cả hai đầu ngày.
- **FR-009**: Lệnh chưa chạy được tính tải theo ngày của Work Order. Nếu Job Card còn ngày khác, hiện ghi chú và liên kết tới Job Card.
- **FR-010**: Màn hình ghi rõ: "Phân tích theo thứ tự ưu tiên, chưa giữ chỗ trong kho."
- **FR-011**: Phần so sánh hai lệnh đang có được giữ lại, dùng cùng số tồn khả dụng với trang chính.

## 4. Quy tắc nghiệp vụ

| Mã | Quy tắc |
|---|---|
| BR-001 Tồn khả dụng | Tồn thực tế trong kho nguồn, trừ giữ chỗ native còn hiệu lực của mọi chứng từ. Phần khách hàng và gia công đã giữ cũng bị trừ; nếu cùng một nhu cầu xuất hiện ở hai nơi thì lấy số lớn hơn. Giữ chỗ của chính lệnh đó được dùng cho lệnh đó |
| BR-002 Thứ tự nhận vật tư | (0) giữ chỗ native của lệnh nào thuộc về lệnh đó, (1) lệnh đang chạy, (2) ưu tiên đã được Manager duyệt ở 007, (3) ngày kết thúc kế hoạch sớm hơn, (4) mã lệnh. Lệnh không có ngày đứng cuối (K1) |
| BR-003 Giữ phần | Lệnh đứng trước giữ phần vật tư của mình trong phân tích, kể cả khi còn thiếu vật tư khác (K2). Đây là kết quả phân tích, không phải giữ chỗ trong ERPNext. Giao diện phải nêu rõ lệnh đó còn thiếu vật tư nào và có chạy được ngay hay không |
| BR-004 Hàng đang về | Chỉ tính dòng Purchase Order đã submit, còn mở, có ngày từ hôm nay trở đi, và Work Order sản xuất chính vật tư đó vào đúng kho nguồn. PO quá ngày không được tính là nguồn tin cậy |
| BR-005 Ngày dự kiến đủ | Ngày muộn nhất trong các nguồn cần dùng để đủ mọi vật tư. Nếu còn phần chưa có nguồn thì không có ngày |
| BR-006 Lượng còn cần | Lượng cần trừ lượng đã chuyển vào WIP hoặc đã tiêu hao, không âm. Vật tư trong WIP thuộc về lệnh đó |
| BR-007 Làm được ngay | Số thành phẩm nguyên lớn nhất mà mọi vật tư đều đủ, không quá lượng còn lại |
| BR-008 Ngày hoàn thành dự kiến | Số lớn hơn giữa ngày kết thúc kế hoạch và ngày dự kiến đủ vật tư cộng thời lượng kế hoạch của lệnh |

**Tình trạng vật tư**

| Trạng thái (nhãn trên màn hình) | Điều kiện |
|---|---|
| Sẵn sàng (Ready) | Mọi vật tư còn cần đều có thể dùng ngay, hoặc đã ở WIP |
| Chờ hàng về (Awaiting Receipt) | Còn thiếu, nhưng phần thiếu đã có nguồn kèm ngày |
| Thiếu (Shortage) | Còn phần thiếu chưa có nguồn tin cậy |
| Cần kiểm tra (Needs Review) | Không đối chiếu được, thiếu kho nguồn, có trả hàng, hao hụt công đoạn hoặc vật tư thay thế |

Trạng thái "Một phần" trong báo cáo khảo sát được thay bằng con số "Làm được ngay", vì một lệnh có thể vừa làm được một phần vừa đang chờ hàng.

**Tình trạng tiến độ**

| Trạng thái | Điều kiện |
|---|---|
| Đúng hạn (On Time) | Dự kiến hoàn thành không muộn hơn kế hoạch và ngày giao của Sales Order |
| Có nguy cơ trễ (At Risk) | Dự kiến hoàn thành muộn hơn một trong hai ngày đó |
| Trễ (Late) | Đã qua ngày kết thúc kế hoạch mà còn lượng chưa hoàn thành |
| Chưa có ngày (No Date) | Work Order không có ngày kết thúc kế hoạch |

## 5. Nút và hành động

Mọi hành động ở 006 chỉ đọc. Không nút nào ghi dữ liệu.

| Nút | Ai dùng | Kết quả | Khi lỗi | Chứng từ nguồn |
|---|---|---|---|---|
| Refresh | Planner, Production Manager, Shop Floor, vai trò Manufacturing chuẩn | Tính lại từ dữ liệu hiện tại, hiện giờ đọc | Giữ thông báo, có nút thử lại; không hiện số cũ như số mới | Work Order, Stock Entry, Bin, giữ chỗ, PO |
| Bộ lọc (trạng thái, ngày, tình trạng) | Như trên | Thu hẹp danh sách | "Ngày kết thúc phải từ ngày bắt đầu trở đi" | – |
| Materials | Như trên | Mở chi tiết vật tư và nguồn | "Không có quyền xem chứng từ này" thay cho tên chứng từ | Work Order Item, PO, Work Order bán thành phẩm |
| Mở Work Order, Job Card, Production Plan, Sales Order, Purchase Order | Người đọc được chứng từ đó | Mở form native | Không hiện liên kết nếu không có quyền | Chính chứng từ đó |
| Plan Again (Lập lại kế hoạch) | Planner | Sang màn 007 của Company đang chọn | Ẩn với vai trò khác; backend cũng từ chối | – |

## 6. Quyền

- Cần quyền đọc Company. Danh sách chỉ gồm Work Order mà người dùng đọc được, kể cả giới hạn User Permission.
- Phép phân bổ vẫn xét đủ lệnh của Company để không báo sai. Nếu vật tư được dành cho lệnh mà người dùng không đọc được, chỉ ghi "lệnh khác có thứ tự trước".
- Shop Floor không có quyền đọc PO, nên chỉ thấy ngày dự kiến, không thấy mã PO.
- Không cấp thêm quyền native.

## 7. Tiêu chí nghiệm thu

| Mã | Điều kiện | Kết quả phải đạt |
|---|---|---|
| 006-AC-01 (L1) | Hai lệnh cùng cần 10, kho có 10 | Đúng một lệnh Sẵn sàng; lệnh kia thiếu 10 |
| 006-AC-02 (L2) | Lệnh 200, đã chuyển đủ vật tư, đã nhập 80 bằng Manufacture | Hoàn thành 80, còn 120, Sẵn sàng, không "Cần kiểm tra" |
| 006-AC-03 (L3) | Lệnh quá hạn và thiếu vật tư | Hiện đồng thời **Thiếu** và **Trễ** |
| 006-AC-04 | Lệnh quá hạn nhưng đủ vật tư | Hiện **Sẵn sàng** và **Trễ** |
| 006-AC-05 (L4) | Job Card ở ba ngày, lọc đúng ngày giữa | Chỉ còn ngày giữa; đúng cả khi chỉ nhập một đầu ngày |
| 006-AC-06 | Thiếu 220, PO 220 có ngày T+3 | Chờ hàng về, ngày dự kiến T+3 |
| 006-AC-07 | Như trên, PO đã quá ngày | Thiếu, kèm ghi chú PO quá ngày |
| 006-AC-08 | Có ưu tiên đã duyệt ở 007 | Lệnh ưu tiên nhận vật tư trước lệnh có ngày sớm hơn |
| 006-AC-09 | Giữ chỗ native cho lệnh B | Lệnh khác không được tính phần đó; B được tính |
| 006-AC-10 | Bộ đếm Work Order lệch Stock Ledger | Cần kiểm tra, có lý do |
| 006-AC-11 | Lọc theo ngày để ẩn lệnh đứng trước | Tình trạng của các lệnh còn lại không đổi |
| 006-AC-12 (L5) | Lệnh đã submit cần 10, kho có 10, mở so sánh hai lệnh | Không báo thiếu do tự trừ nhu cầu của chính nó |
| 006-AC-13 | Người dùng Company khác, Shop Floor, người bị giới hạn kho | Đúng mục 6; không lộ mã chứng từ qua lỗi hoặc tổng |
| 006-AC-14 | Đọc toàn bộ trang | Số lượng và thời điểm sửa chứng từ native, Bin, Stock Ledger không đổi |
| 006-AC-16 (K1) | Lệnh chưa chạy có giữ chỗ native, lệnh đang chạy cần cùng vật tư | Phần đã giữ chỗ thuộc lệnh có giữ chỗ; phần còn lại cho lệnh đang chạy trước |
| 006-AC-17 (K2) | Lệnh đứng trước thiếu vật tư X, đủ vật tư Y; lệnh sau cần Y | Dòng lệnh trước ghi tên X còn thiếu và "chưa chạy được ngay"; lệnh sau không nhận phần Y đã dành; màn hình ghi đây là phân tích |
| 006-AC-15 | Đổi ngày Work Order, Job Card còn ngày cũ | Tải máy theo ngày mới, kèm ghi chú |

## 8. Kết quả đo được

- **SC-001**: 100% lượng hoàn thành và còn lại trên dữ liệu demo khớp Work Order.
- **SC-002**: Không có hai lệnh cùng Sẵn sàng trên một đơn vị tồn kho trong mọi ca kiểm thử.
- **SC-003**: Mục tiêu mở trang dưới 5 giây với dữ liệu demo. Đây là mục tiêu, sẽ ghi số đo thật.

## 9. Giả định và giới hạn

- Phân tích không giữ hàng. Người khác vẫn có thể xuất kho phần đó.
- Nhu cầu của Production Plan chưa thành Work Order không cạnh tranh vật tư trong phép tính.
- Ngày hoàn thành dự kiến dựa trên thời lượng kế hoạch, không phải lịch chi tiết từng máy.
- Dữ liệu là tổng hợp, không chứng minh hiệu quả ở nhà máy thật.

**Quyết định nghiệp vụ của chủ dự án**: duyệt ngày 2026-12-20 ([chỉ thị](../integration-006-008/owner-design-approval.md)).

## 10. Ghi chú sau triển khai (2026-12-20, được nêu trong [biên bản nghiệm thu](../integration-006-008/acceptance-record.md))

Các điểm dưới đây làm rõ quy tắc đã duyệt. Nội dung đã duyệt ở trên được giữ nguyên.

- **Chưa đánh giá (Not Assessed)**: lệnh ở trạng thái Cần kiểm tra không có kết luận về tiến độ, vì số còn lại chưa tin cậy.
- **Có nguy cơ trễ** cũng áp dụng khi phần thiếu chưa có ngày về: không có ngày dự kiến thì không thể kết luận đúng hạn.
- **Lệnh đã dừng (Stopped)** hiện Cần kiểm tra ở trang này, nhưng 008 không tạo ngoại lệ vì việc dừng là quyết định của người.
- **Tải máy** tính từ số phút của công đoạn và lượng còn lại. Lý do: ERPNext để Job Card tạo cho phần còn lại có 0 phút và không có ngày; Job Card tách ra vẫn giữ số phút của cả lệnh.
- **FR-011**: phần so sánh hai lệnh không còn trừ nhu cầu của chính hai lệnh đang so sánh (AC-12). Vì vậy số khả dụng ở đó có thể khác trang chính. Trang chính phân bổ cho mọi lệnh theo thứ tự.
- Auditor và Warehouse không mở được trang Production Control, như trước 006. Họ xem vấn đề ở Planning Dashboard.
