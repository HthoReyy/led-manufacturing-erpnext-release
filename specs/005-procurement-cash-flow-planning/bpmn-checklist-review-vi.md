# Hồ sơ duyệt BPMN và design-review, Feature 005

**Ngày**: 2026-12-20 · **Người duyệt**: chủ dự án · **Trạng thái**: sơ đồ đã sửa, **chờ duyệt lại**. Chưa đánh dấu mục nào, chưa ghi sơ đồ nào là đã duyệt.

Hồ sơ này do bên triển khai soạn, **không phải đánh giá độc lập**. Không chạy lại kiểm thử ứng dụng.

## 1. Cần bạn duyệt

| Đối tượng | Thay đổi | Hình |
|---|---|---|
| `INTEGRATED/02` | Một ghi chú ở I07, giữ nguyên như lần trình trước | – |
| `INTEGRATED/03` | Ghi chú ở I02, thêm câu cảnh báo lượng dư | [03.png](../../../verification/f005-bpmn-review-20261220/03.png) |
| `INTEGRATED/04` | Đã sửa theo mục 2 | [04.png](../../../verification/f005-bpmn-review-20261220/04.png) |
| 32 mục checklist | 8 mục còn lưu ý, mục 3 | – |

## 2. Thay đổi trong sơ đồ 04 và ghi chú 03

| Điểm | Bước nghiệp vụ | Đã sửa | Đặc tả |
|---|---|---|---|
| A | Bàn giao (P01) | Thêm cổng "Nhiều forecast đã duyệt cùng phủ nhu cầu?" và **P01a** xác nhận phiên bản của kế hoạch | FR-003, AC-19 |
| B | Sau khi duyệt (P08) | Ghi chú: khớp quy tắc phát hành không có nghĩa đủ hàng. Kết thúc đổi thành "Chuyển sang **xét** phát hành" | FR-015, AC-23 |
| C | Gửi duyệt (P05) | Thêm **P05a** kiểm tra khi gửi và nhánh "Không đạt" (đề xuất vẫn là Nháp) | FR-013, AC-15, AC-46 |
| C | Phê duyệt (P07) | Tách P07 (tính lại, chưa giữ dữ liệu) và **P07a** (giữ dữ liệu, kiểm tra cuối); thêm kết quả "Bận quá 15 giây"; ghi chú mọi Company phải chờ 7 đến 9 giây | BR-006, AC-52 |
| D | Vòng đời | Ghi chú rút về, hủy, thay thế, bản sửa đổi mới | FR-012, BR-007 |
| E | Theo dõi thực hiện | Ghi chú liên kết None, Partial, Full, Needs Review; trỏ sang quy trình 03 | FR-020 |
| F | Lịch tiền (P11) | Ghi chú các vai trò khác cũng xem được Dự kiến | Bảng phân quyền |
| G | Bắt đầu | "Đã lưu kế hoạch vật tư", bỏ điều kiện "tính trong ngày" | Theo mã `hand_over` |
| H | Mọi phần tử | "Feature 005 nghiệm thu cho trình diễn và nghiên cứu (2026-12-20), chưa triển khai" | Biên bản |
| I | P02 | "Gộp nhu cầu, tính lại để kiểm tra và lập nháp" | FR-002, Clarifications |
| 03 | Lập PO (I02) | "Lượng dư do MOQ hoặc đóng gói chỉ để tham khảo, không đưa vào dòng PO liên kết với Material Request (liên kết sẽ thành Needs Review)" | D1, native-integration §3 |

Cổng và kết quả sau P07a gộp cả từ chối xảy ra ở P07; ghi chú trên sơ đồ nói rõ điều này.

**Đã kiểm tra**: ID không trùng; mọi luồng khớp `incoming`/`outgoing`; mọi phần tử được vẽ và nằm đúng một làn; `bpmn-js` 17 đọc 03 và 04 không có cảnh báo; đã xem hình để rà bố cục, đường nối và nhãn. **Chưa kiểm tra bằng XSD BPMN 2.0.**

## 3. 32 mục design-review

Checklist soạn cho cổng duyệt thiết kế. Thiết kế đã được duyệt ngày 2026-12-19 khi các mục còn trống, nên duyệt bây giờ là rà soát sau triển khai.

Ký hiệu: **Đủ** = có tài liệu và bằng chứng; **Lưu ý** = nên đọc ghi chú trước khi đánh dấu. Các phase nằm trong `verification/f005-ac52-closure-20261219/`.

### Phạm vi và thẩm quyền

| Mục | Nội dung | Bằng chứng | Nhận xét |
|---|---|---|---|
| CHK001 | Duyệt đề xuất không đặt hàng, không cấp quyền phát hành | FR-015, FR-016; AC-22, AC-36 | Đủ. Xem thêm điểm B của sơ đồ 04 |
| CHK002 | Liệt kê đủ điều kiện advisory, không có đường đặt hàng khác | native-integration §2, §3; contract "Five answers" | **Lưu ý**: §2 nêu lượng dư và ngày đã qua; contract thêm điều kiện độ chính xác Stock UOM. Bảy điều kiện thừa kế Feature 003 cũng giới hạn phát hành nhưng không gắn nhãn advisory |
| CHK003 | Tách ý kiến giảng viên (do bạn thuật lại) khỏi giải pháp của nhóm | acceptance.md, mục advisor feedback | Đủ |
| CHK004 | Phân biệt hành vi có sẵn, đề xuất và chưa kiểm chứng | research.md V1 đến V11 | **Lưu ý**: research.md nay ghi bằng chứng cho từng V. **V3 và V11 chưa có bằng chứng chạy thật**; V7 mới một phần; V10 không chạy lại trên mã nguồn cuối. Câu "chưa chạy" đã cũ trong native-integration.md, research.md, plan.md, spec.md đã sửa |

### Số lượng, giao hàng, gợi ý

| Mục | Nội dung | Bằng chứng | Nhận xét |
|---|---|---|---|
| CHK005 | Thứ tự MOQ, đóng gói, quy đổi UOM, giá trị biên | BR-002; AC-04, AC-05 | Đủ |
| CHK006 | Thế nào là một đơn khi ngày đặt khác nhau | BR-011; AC-40 | Đủ |
| CHK007 | Thiếu hàng theo ngày không bị che bởi tổng đủ | BR-003; S2b, AC-06 | Đủ |
| CHK008 | Năm câu trả lời độc lập, kể cả đơn một phần | FR-015; AC-23, AC-39; S1, S3 | Đủ |
| CHK009 | Xếp hạng đầy đủ, lặp lại được, không trọng số ẩn | BR-004; AC-10 | Đủ |
| CHK010 | Dữ liệu thiếu được gắn nhãn, không đoán | FR-008; AC-12, AC-13 | Đủ |
| CHK011 | Giá báo cho lượng khác; nhiều giá | AC-41 | Đủ |

### Vòng đời, độ mới, đồng thời

| Mục | Nội dung | Bằng chứng | Nhận xét |
|---|---|---|---|
| CHK012 | Mọi chuyển trạng thái, người thực hiện, điều kiện từ chối | contracts/procurement-planning.md | **Lưu ý**: đã sửa contract để nói rõ bản sửa đổi từ Approved hoặc Rejected là bản ghi Nháp mới, bản cũ giữ trạng thái. Bạn xác nhận cách hiểu này |
| CHK013 | Quy tắc cùng ngày giữa ba vai trò dùng được hằng ngày | BR-006; AC-46 | **Lưu ý**: đúng về kiểm soát, nhưng phê duyệt 174 đến 291 giây, bàn giao đến 395 giây; phát hành còn cần run tính trong ngày. Chưa đủ điều kiện vận hành hằng ngày |
| CHK014 | Hai manager duyệt cùng lúc | BR-007; AC-17, AC-52; phase `a`, `protected` | Đủ. Người thứ hai nhận thông báo bận hoặc đã có đề xuất |
| CHK015 | Nguồn đổi sau khi duyệt, kể cả NCC bị khóa | AC-16, AC-44; phase `closure`, `b` | Đủ |
| CHK016 | Thay thế sau khi mua một phần, không mất hay nhân đôi lượng | BR-013, BR-014; S10, S12; AC-42, AC-48 | Đủ |

### Liên kết chứng từ và tiền

| Mục | Nội dung | Bằng chứng | Nhận xét |
|---|---|---|---|
| CHK017 | Liên kết gốc theo tham chiếu chứng từ | BR-008; AC-25 | Đủ |
| CHK018 | Mỗi khoản chỉ ở một loại | native-integration §4; AC-50; đối chiếu 0 VND | Đủ |
| CHK019 | Tạm ứng kế hoạch, đã trả, đã phân bổ tách nhau | BR-012, BR-015; AC-43, AC-49 | Đủ |
| CHK020 | Quy tắc lịch hóa đơn: lớn hơn, bằng, nhỏ hơn số dư | native-integration §5; S9; phase `c` | Đủ |
| CHK021 | Bốn tổng tiền tương lai; Paid và Unresolved để ngoài | BR-010; AC-31, AC-50; 30.624.000 và 25.344.000 VND | Đủ |
| CHK022 | Thuế, làm tròn, khoản chưa giải thích được hiển thị | contract "Unresolved"; AC-11; phase `c` | Đủ. PO có cả tạm ứng và hóa đơn bị loại khỏi Committed nếu người xem không đọc được Payment Entry, và được ghi rõ |

### Quyền và bảo vệ dữ liệu

| Mục | Nội dung | Bằng chứng | Nhận xét |
|---|---|---|---|
| CHK023 | Mỗi quyền đúng mục đích, gồm quy tắc NCC và tệp đính kèm | contracts/permissions.md; AC-47; phase `attachments` | Đủ. Chỉ cấp trên site cô lập |
| CHK024 | Bốn phép đọc nội bộ hẹp có chấp nhận được | permissions.md; bạn đã duyệt có điều kiện (T4) | Đủ. Mục này là phán đoán của bạn |
| CHK025 | Không lộ số tiền qua tổng, chênh lệch, cảnh báo, lỗi | AC-45, AC-51; 269 lần truy cập trực tiếp | **Lưu ý (giữ nguyên)**: Planner vốn đọc được PO gồm giá, nên giá ẩn trong đề xuất có thể lộ sau khi có PO. Người đọc PO cũng thấy "Advance Paid" |
| CHK026 | Không ai tự duyệt, kể cả quản trị | AC-20; phase `a` | Đủ |

### Giao diện

| Mục | Nội dung | Bằng chứng | Nhận xét |
|---|---|---|---|
| CHK027 | Mỗi phần tử phục vụ một quyết định | plan.md "Page design"; ảnh chụp `browser-*` | Đủ. Đây là đánh giá giao diện, nên bạn xem ảnh |
| CHK028 | Lối vào, hành động chính, thông báo "chưa đặt gì" cho từng vai trò | FR-023, FR-024; trình duyệt đạt | Đủ |

### Triển khai và phục hồi

| Mục | Nội dung | Bằng chứng | Nhận xét |
|---|---|---|---|
| CHK029 | Migration, rollback, thẩm định lại phát hành | data-model.md; research.md; phase `b` | **Lưu ý**: migration và thẩm định lại đã làm. **Rollback chưa diễn tập**; data-model.md nay ghi rõ |
| CHK030 | Site cô lập bảo vệ site khác, không phát hành nhầm | quickstart.md; final-qualification §10 (25/25 cấu hình không đổi) | Đủ |
| CHK031 | Khối lượng và giới hạn thực tế, không hứa hiệu năng | quickstart §4; final-qualification §7 | **Lưu ý**: số đo tải chỉ cho lịch tiền (giới hạn 2,9 giây; 350 đề xuất liên kết 21,5 giây). Các màn khác chỉ có thời gian đo trên dữ liệu demo |
| CHK032 | Mọi yêu cầu và quy tắc nối với task và test | traceability.md (52 AC, 24 FR, 15 BR) | **Lưu ý nhỏ**: traceability.md đủ 52 AC, 24 FR, 15 BR, 7 SC (kiểm tra lại hôm nay). Câu "38 tiêu chí" trong review-packet.md đã ghi chú là số lúc trình |

## 4. Việc bạn cần quyết

1. Ghi chú 02, ghi chú 03 và sơ đồ 04: duyệt, hoặc nêu chỗ cần sửa.
2. 32 mục: bạn tự đánh dấu, hoặc chỉ định rõ mục nào đạt để tôi ghi. Tám mục còn lưu ý: CHK002, 004, 012, 013, 025, 029, 031, 032.
3. V3, V11 và diễn tập rollback: chấp nhận là khoảng trống, hoặc cho phép chạy trên site cô lập.
