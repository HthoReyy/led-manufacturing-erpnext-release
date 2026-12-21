# Feature Specification: Hoạch định sản xuất theo quý

**Feature Branch**: `010-quarterly-production-planning`
**Created**: 2026-12-21
**Status**: Đã được chủ dự án duyệt phạm vi và giao toàn quyền thực thi (xem cuối tài liệu)
**Input**: Yêu cầu của chủ dự án ngày 2026-12-21 "thực hiện lại toàn bộ dự án" và ba câu trả lời cùng ngày

## Scope and Evidence

**Business problem and decision**: Đầu mỗi quý hoặc năm tài chính, doanh nghiệp cần biết quý sắp tới mỗi ngày
bán được bao nhiêu, tổng cả kỳ là bao nhiêu, để từ đó quyết định sản xuất bao nhiêu, mua vật tư gì, của ai, khi nào;
trong lúc sản xuất thì xử lý sự cố máy và nhân công ra sao; và lô hàng làm ra có đắt hơn tiêu chuẩn không.

**AS-IS evidence**: Nhánh `integration/001-009` có 14 DocType, 8 trang và 5 phương pháp dự báo. Kế hoạch duyệt xong
không tạo được chứng từ vì khóa phát hành luôn tắt. Production Control chỉ so sánh một máy, không có sự cố hay máy thay thế.
PPC-WLS dùng trung bình đơn giản làm dự báo gốc và 3 mốc hiệu chỉnh, khác bài báo của nhóm.

**In scope**: Một kế hoạch đi hết năm bước: dự báo, sản lượng, mua hàng, điều hành sản xuất, giá thành lô.

**Out of scope**: Bán hàng, giao hàng, chăm sóc khách hàng; dòng tiền và thanh toán; nhân sự và tính lương; tối ưu
hiệu năng (chủ dự án sẽ yêu cầu sau). Sales Order chỉ dùng làm lịch sử nhu cầu cho dự báo.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Biết nhu cầu và sản lượng của kỳ tới (Priority: P1)

**Actor and trigger**: Nhân viên kế hoạch, đầu quý. Ví dụ ngày lập 01/01, kỳ hoạch định 01/04 đến 30/06.
**Inputs and outputs**: Sales Order đã ghi nhận đến trước ngày lập; kết quả là số bán dự báo từng ngày, tổng cả kỳ,
số cần sản xuất từng ngày và các lô sản xuất theo tuần.
**Independent Test**: Tạo một kế hoạch, bấm Tính kế hoạch, đọc được hai con số "mỗi ngày" và "cả kỳ" của từng sản phẩm.
**Acceptance Scenarios**:

1. **Given** lịch sử Sales Order hơn hai năm, **When** tính kế hoạch cho 01/04 đến 30/06, **Then** mỗi sản phẩm có đúng 91 ngày
   dự báo và tổng cả kỳ bằng tổng các ngày.
2. **Given** tồn đầu kỳ 100 và tồn an toàn 40, **When** nhu cầu kỳ là 1.000, **Then** cần sản xuất 940.
3. **Given** kế hoạch đã tính, **When** xem một lô, **Then** lô được sản xuất và kiểm định xong trước tuần bán tương ứng.

### User Story 2 - Mua vật tư gì, của ai, khi nào (Priority: P1)

**Actor and trigger**: Nhân viên kế hoạch hoặc mua hàng, sau khi có sản lượng.
**Inputs and outputs**: BOM, tồn vật tư, báo giá của các nhà cung cấp; kết quả là lượng mua, nhà cung cấp, ngày đặt, ngày nhận.
**Independent Test**: Mỗi vật tư có ít nhất hai báo giá; hệ thống chọn một và nói rõ lý do; người dùng đổi được.
**Acceptance Scenarios**:

1. **Given** A rẻ nhưng giao trễ hạn, B đắt hơn nhưng kịp, **When** tính, **Then** chọn B và nêu lý do.
2. **Given** A và B đều kịp và đủ độ tin cậy, **When** tính, **Then** chọn bên có tổng tiền thấp hơn.
3. **Given** kế hoạch đã duyệt, **When** bấm Tạo đơn mua, **Then** có Purchase Order nháp theo nhà cung cấp và ngày đặt; bấm lần nữa không tạo trùng.

### User Story 3 - Điều hành sản xuất khi có sự cố (Priority: P1)

**Actor and trigger**: Quản lý sản xuất, khi máy hỏng, cần bảo trì, thiếu người hoặc muốn tăng ca.
**Inputs and outputs**: Các lô chưa xong, giờ máy, sự cố; kết quả là ngày xong mới của từng lô, lô trễ, nguy cơ hết hàng, chi phí tăng ca.
**Independent Test**: Nhập "máy 1 hỏng 7 ngày", thấy bốn phương án cạnh nhau và một đề xuất.
**Acceptance Scenarios**:

1. **Given** máy số 1 hỏng 7 ngày, **When** mô phỏng, **Then** thấy số lô trễ, số ngày trễ khi không can thiệp, khi chuyển máy, khi tăng ca, và khi làm cả hai.
2. **Given** một phương án không trễ, **When** so sánh, **Then** đề xuất phương án không trễ có chi phí thêm thấp nhất.
3. **Given** cần bảo trì N ngày, **When** tìm lịch, **Then** hệ thống chỉ ra ngày bắt đầu ít ảnh hưởng nhất.
4. **Given** quản lý chọn một phương án, **When** áp dụng, **Then** sự cố và cách xử lý được lưu, ngày xong mới của các lô được cập nhật.

### User Story 4 - Giá thành lô so với tiêu chuẩn (Priority: P1)

**Actor and trigger**: Quản lý, trong và sau khi sản xuất một lô.
**Inputs and outputs**: Giá tiêu chuẩn chốt lúc duyệt, giá mua, Work Order và chứng từ kho thực tế; kết quả là chênh lệch và nguyên nhân.
**Independent Test**: Một lô có giá nhôm tăng và có tăng ca hiện đúng hai nguyên nhân đó.
**Acceptance Scenarios**:

1. **Given** lô chưa sản xuất, **When** xem giá thành, **Then** thấy tiêu chuẩn và dự kiến (theo giá mua đã chọn và tăng ca đã áp dụng).
2. **Given** lô đã sản xuất, **When** xem, **Then** chênh lệch tách thành giá vật tư, lượng vật tư, giờ công/máy và tăng ca; tổng các phần bằng đúng tổng chênh lệch.

### Edge Cases

- Lịch sử quá ngắn cho PPC-WLS: báo rõ, cho dùng Seasonal Naive, không tự đổi phương pháp.
- Ngày lập quá sát kỳ: vẫn tính, đánh dấu lô và vật tư không kịp.
- Không có báo giá: dòng vật tư ghi "Chưa có nhà cung cấp", không cho tạo đơn mua dòng đó.
- Tuần nghỉ lễ (ví dụ Tết): lô được dời sớm hơn để đủ 5 ngày làm việc.
- Đơn nháp bị xóa: kế hoạch tạo lại được. Đơn bị hủy rồi sửa: kế hoạch theo đơn mới.
- Hai kế hoạch đã duyệt trùng kỳ: không cho duyệt cái thứ hai.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Hệ thống MUST lập kế hoạch cho một khoảng ngày tùy chọn (1 đến 366 ngày) sau ngày lập, mặc định là quý kế sau.
- **FR-002**: Chỉ có hai phương pháp dự báo: PPC-WLS (mặc định) và Seasonal Naive.
- **FR-003**: PPC-WLS MUST theo mục 3.3 và 3.4 của bài báo: bốn mô hình LightGBM Poisson độc lập (1, 7, 14, 28 ngày), 12 mốc hiệu chỉnh,
  trọng số phương sai, ràng buộc không âm và ràng buộc lượng nhu cầu trong R+L ngày; nghiệm lỗi thì về dự báo ngày và ghi lại.
- **FR-004**: Dự báo MUST chỉ dùng dữ liệu trước ngày lập, và cho thấy sai số (WAPE) của cả hai phương pháp trên cùng giai đoạn kiểm chứng.
- **FR-005**: Hệ thống MUST tính sản lượng từng ngày làm việc và gom thành lô theo tuần, có thời gian kiểm định trước khi bán.
- **FR-006**: Hệ thống MUST tính vật tư theo BOM nhiều cấp, trừ phần tồn chưa dành cho kế hoạch khác, và cộng thời gian kiểm hàng.
- **FR-007**: Hệ thống MUST so sánh nhà cung cấp theo giá, thời gian giao và tỷ lệ giao đúng hạn, nêu lý do chọn, và cho người dùng đổi.
- **FR-008**: Duyệt là Submit chứng từ, chỉ quản lý làm được. Sau khi duyệt mới tạo được Purchase Order và Work Order, luôn ở dạng nháp, không tạo trùng.
- **FR-009**: Hệ thống MUST mô phỏng hỏng máy, bảo trì, thiếu người, tăng ca và chuyển máy, và so sánh các phương án.
- **FR-009a**: Kế hoạch nháp cũng mô phỏng được, để biết trước khi duyệt là máy có đủ giờ hay không. Chỉ kế hoạch đã duyệt mới áp dụng được phương án.
- **FR-010**: Hệ thống MUST đọc tiến độ thực tế từ Work Order và tính lại phần còn lại từ hôm nay.
- **FR-011**: Hệ thống MUST so sánh giá thành lô với tiêu chuẩn đã chốt và tách nguyên nhân.

### Business Rules and Process Impacts

| Rule ID | Trigger and inputs | Decision or calculation | Output and exception | Upstream/downstream impact |
|---|---|---|---|---|
| BR-001 | Nhu cầu kỳ D, tồn đầu O, tồn an toàn S | Sản xuất = max(0, làm tròn lên(D + S − O)) | Số nguyên theo sản phẩm | Lô, vật tư |
| BR-002 | Tuần bán bắt đầu ngày B, kiểm định Q ngày | Sản xuất trong 7 ngày kết thúc ở B − 1 − Q, chia đều ngày làm việc | Các lô cùng sản phẩm không chung ngày. Tuần có nghỉ lễ thì lô bắt đầu sớm hơn để đủ 5 ngày làm việc | Lịch máy |
| BR-003 | Lô bắt đầu ngày P, kiểm hàng I ngày | Vật tư phải về trước ngày P − I | Trễ thì cảnh báo | Mua hàng |
| BR-004 | Các báo giá còn hiệu lực | Kịp hạn và đủ độ tin cậy, tổng tiền thấp nhất; nếu không có thì bên kịp hạn; nếu không có thì bên về sớm nhất | Lý do chọn | Đơn mua |
| BR-005 | Tồn đầu kỳ | Lấy tồn cuối của kế hoạch duyệt liền trước, không có thì lấy tồn kho hiện tại; sửa được | | Sản lượng |
| BR-006 | Lô, giờ máy, sự cố | Xếp theo hạn, công đoạn sau chờ công đoạn trước, tăng ca chỉ dùng khi có việc trễ | Ngày xong mới | Tiến độ, giá thành |
| BR-007 | Lô đã sản xuất | Chênh giá = lượng thực × (giá thực − giá chuẩn); chênh lượng = (lượng thực − lượng chuẩn) × giá chuẩn; tương tự cho giờ | Tổng khớp | Báo cáo giá thành |

**Source and document lineage**: Sales Order → LED Plan → Purchase Order, Work Order → Job Card, Stock Entry → giá thành lô.
**Authorization and approval**: LED Production Planner lập và tính; LED Production Manager duyệt và áp dụng phương án; tạo đơn mua và lệnh sản xuất cần quyền gốc của ERPNext.
**Native ERPNext boundary**: App tạo bản nháp. Con người Submit. Kho và sổ cái do ERPNext ghi.
**Lifecycle and change history**: Nháp → Đã duyệt → (Hủy). Kế hoạch đã duyệt không đổi con số; muốn đổi thì hủy và lập bản sửa.

### Key Entities

- **LED Plan** (mới): một kỳ hoạch định, gồm sản phẩm, ngày, lô và vật tư.
- **LED Production Event** (mới): một sự cố hoặc điều chỉnh, cùng cách xử lý đã chọn.
- **Gốc ERPNext**: Item, Item Price, Supplier, BOM, Workstation, Workstation Type, Holiday List, Sales Order, Purchase Order, Work Order, Job Card, Stock Entry.

## Success Criteria *(mandatory)*

- **SC-001**: Từ kế hoạch trống đến khi thấy số bán mỗi ngày, tổng kỳ, lô, vật tư và nhà cung cấp chỉ cần một lần bấm tính, dưới 60 giây.
- **SC-002**: Tổng ngày = tổng kỳ; tổng lô = tổng sản xuất; tổng nguyên nhân chênh lệch = tổng chênh lệch, sai số không quá làm tròn hiển thị.
- **SC-003**: Kịch bản "máy 1 hỏng 7 ngày" cho kết quả của bốn phương án và một đề xuất trong dưới 10 giây.
- **SC-004**: Chạy được trọn luồng trên site demo, từ dự báo đến giá thành của một lô đã sản xuất.

## Assumptions and Limitations

- Số liệu là tổng hợp, dùng để trình diễn. Dataset nhu cầu giữ nguyên bộ `SYN-SO-20270101-v1`.
- Chỉ có ba sản phẩm nên mô hình học được ít hơn bài báo (200 chuỗi). Chính sách chọn lọc ở mục 3.6 của bài báo cần nhóm lớn nên không làm; δ cố định 0,05.
- Kỳ dài hơn 28 ngày được dự báo theo từng khối 28 ngày nối tiếp, càng xa càng kém chắc chắn.
- Không theo dõi giao hàng nên tồn thành phẩm trong kỳ là tồn dự kiến, không phải tồn kho thực.

## Business Approval

**Owner decision**: Đã duyệt ngày 2026-12-21, toàn quyền thực thi đến khi hoàn thành.
**Approval evidence**: Tin nhắn yêu cầu của chủ dự án và ba lựa chọn: (1) bỏ khóa phát hành Feature 003, tạo chứng từ nháp sau khi duyệt;
(2) làm PPC-WLS theo bài báo của nhóm; (3) chuyển thí nghiệm cũ sang thư mục lưu trữ. Nghiệm thu kết quả vẫn thuộc chủ dự án.
