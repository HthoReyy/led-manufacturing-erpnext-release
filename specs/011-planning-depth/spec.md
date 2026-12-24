# Feature Specification: Hoạch định sâu hơn về nghiệp vụ

**Feature Branch**: `011-planning-depth`
**Created**: 2026-12-24
**Status**: Đã được chủ dự án duyệt phạm vi và cho phép thực hiện (xem cuối tài liệu)
**Thay đổi sau**: Feature 012 định nghĩa lại BR-008, BR-009, BR-010, BR-012, BR-013 và bỏ SC-006 theo quyết định của chủ dự án ngày 2026-12-24
(`specs/012-theory-alignment/spec.md`)
**Input**: Đề xuất ngày 2026-12-24 (sáu cải tiến nghiệp vụ, sáu yêu cầu phi chức năng) và câu trả lời của chủ dự án cùng ngày

## Scope and Evidence

**Business problem and decision**: Feature 010 đi hết năm bước, nhưng nhiều quy tắc còn đơn giản hơn cách một nhà máy thật
làm kế hoạch: tồn an toàn như nhau cho mọi sản phẩm, máy thiếu giờ thì chỉ cảnh báo, mua hàng không biết bậc giá, hàng đặt theo
dự án bị dự báo như hàng bán đều. Dữ liệu demo cũng quá đều nên các con số trông tốt hơn thực tế.

**AS-IS evidence** (từ `specs/010-quarterly-production-planning/evidence.md` và mã nguồn ngày 2026-12-24):

- Tồn an toàn = trung bình bán mỗi ngày × 3 ngày cho mọi sản phẩm, không dựa vào độ chắc chắn của dự báo.
- Lập lô không xét giờ máy. Thiếu giờ chỉ hiện ở bước 4. Các công đoạn coi như đi nối tiếp, kể cả khi hai bán thành phẩm làm song song được.
- Mua hàng có số lượng tối thiểu và quy cách đóng gói, nhưng không có bậc giá và không giữ tồn an toàn vật tư. Tỷ lệ giao đúng hạn do người nhập tay.
- Industrial Custom có sai số theo ngày 107–136% với cả hai phương pháp. Trang vẫn hiện dự báo từng ngày cho sản phẩm này.
- Hao hụt sản xuất lẫn vào "lượng vật tư". Tăng ca áp dụng sau khi Lệnh sản xuất đã gửi thì không vào giá thành thực tế.
- Dữ liệu bán `SYN-SO-20270101-v1` không có mùa vụ trong năm, không có Tết, gần như không có nhiễu ngẫu nhiên. Industrial Custom là đơn nhỏ hằng ngày, không phải đơn dự án.

**In scope**: Bảy câu chuyện dưới đây, trong năm bước sẵn có, cộng các yêu cầu phi chức năng không làm hệ thống phức tạp thêm.

**Out of scope**: Bán hàng, giao hàng, chăm sóc khách hàng (phân hệ SD); dòng tiền; nhân sự; phương pháp dự báo thứ ba;
tối ưu toán học cho lịch máy (chỉ dùng quy tắc san tải đơn giản); chạy nền bằng hàng đợi; dữ liệu của doanh nghiệp thật.

## User Scenarios & Testing *(mandatory)*

### User Story 5 - Dữ liệu demo sát thực tế (Priority: P1)

**Actor and trigger**: Nhóm khóa luận và giảng viên, khi xem bản demo.
**Inputs and outputs**: Bộ sinh dữ liệu có mùa vụ, Tết, ngày lễ, nhiễu ngẫu nhiên, đơn dự án; tài liệu giải thích từng giả định.
**Independent Test**: Đọc `docs/DU_LIEU_DEMO.md`, mỗi con số có lý do. Biểu đồ lịch sử thấy rõ đáy Tết và cao điểm cuối năm.
**Acceptance Scenarios**:

1. **Given** lịch sử bán từ 01/2024, **When** xem tuần Tết, **Then** gần như không có đơn; hai tuần trước Tết đơn tăng.
2. **Given** Industrial Custom, **When** xem lịch sử, **Then** đơn đến theo đợt dự án, phần lớn các ngày bằng 0.
3. **Given** cùng tham số và hạt giống, **When** sinh lại, **Then** ra đúng cùng dữ liệu.

### User Story 6 - Tồn an toàn theo mức phục vụ (Priority: P1)

**Actor and trigger**: Nhân viên kế hoạch, khi tính sản lượng.
**Inputs and outputs**: Sai số dự báo đã kiểm chứng, mức phục vụ mong muốn; kết quả là tồn an toàn từng sản phẩm và cách tính.
**Independent Test**: Sản phẩm có sai số lớn nhận tồn an toàn lớn hơn sản phẩm bán đều; trang hiện z, σ và kết quả.
**Acceptance Scenarios**:

1. **Given** mức phục vụ 95% và độ lệch chuẩn sai số 14 ngày là 20, **When** tính, **Then** tồn an toàn = 1,645 × 20 làm tròn lên = 33.
2. **Given** người dùng chọn cách cũ "số ngày bán", **When** tính, **Then** kết quả như Feature 010.

### User Story 7 - Lập lô có giới hạn giờ máy (Priority: P1)

**Actor and trigger**: Nhân viên kế hoạch, khi tính sản lượng.
**Inputs and outputs**: Lô, giờ máy, các lô của kế hoạch đã duyệt khác; kết quả là lô được san sớm hơn khi máy thiếu giờ, và phần không san được.
**Independent Test**: Một tuần cao điểm vượt giờ máy; sau khi tính, không ngày nào vượt giờ và mô phỏng không có lô trễ.
**Acceptance Scenarios**:

1. **Given** một ngày cần 600 phút trên máy chỉ có 480 phút, **When** tính, **Then** phần dư làm vào ngày làm việc trước đó còn trống.
2. **Given** không còn ngày trống từ sau ngày lập, **When** tính, **Then** phần dư giữ nguyên và Tổng quan báo số giờ thiếu.
3. **Given** module LED và bộ nguồn làm trên hai máy khác nhau, **When** mô phỏng, **Then** hai việc làm cùng lúc, lắp ráp chờ cả hai.

### User Story 8 - Mua hàng theo ràng buộc thật (Priority: P1)

**Actor and trigger**: Nhân viên kế hoạch hoặc mua hàng.
**Inputs and outputs**: Bậc giá (Pricing Rule), tồn an toàn vật tư (Item), lịch sử nhận hàng; kết quả là lượng đặt, giá theo bậc, tỷ lệ đúng hạn đo được.
**Independent Test**: Một vật tư có bậc giá; hệ thống mua lên bậc khi tổng tiền thấp hơn và nói rõ lý do.
**Acceptance Scenarios**:

1. **Given** chip LED 2.400 ₫ dưới 10.000 cái và 2.250 ₫ từ 10.000 cái, cần 9.300 cái, **When** tính, **Then** đặt 10.000 cái vì tổng tiền thấp hơn.
2. **Given** vật tư có tồn an toàn 2.000 và tồn hiện có 1.500, **When** tính, **Then** đơn đầu tiên mua thêm 500 để trả lại tồn an toàn.
3. **Given** nhà cung cấp có ít nhất 10 lần nhận hàng trong 365 ngày, **When** so sánh, **Then** dùng tỷ lệ đúng hạn đo được và ghi "đo được, N lần nhận hàng".

### User Story 9 - Hàng đặt không đều (Priority: P2)

**Actor and trigger**: Nhân viên kế hoạch, ở bước dự báo.
**Inputs and outputs**: Lịch sử bán; kết quả là kiểu nhu cầu (đều, dao động, gián đoạn, thất thường) và sai số theo tuần.
**Independent Test**: Industrial Custom được xếp "thất thường"; trang hiện dự báo theo tuần và sai số tuần thay cho từng ngày.

### User Story 10 - Giá thành chi tiết hơn (Priority: P2)

**Actor and trigger**: Quản lý, ở bước giá thành.
**Inputs and outputs**: Phiếu sản xuất có hao hụt và chi phí thêm; kết quả là năm nguyên nhân cộng đúng bằng chênh lệch.
**Independent Test**: Lô có 2% hỏng ở khâu kiểm điện hiện nguyên nhân "Hao hụt". Tăng ca ghi thêm trên phiếu sản xuất được tính vào giá thành.

### User Story 11 - Theo dõi trong kỳ, không làm bán hàng (Priority: P3)

**Actor and trigger**: Quản lý, khi kỳ đã bắt đầu.
**Inputs and outputs**: Sales Order đã ghi nhận trong kỳ (chỉ đọc, như lịch sử nhu cầu); kết quả là chênh lệch so với dự báo, dự báo lại phần còn lại, tồn cuối kỳ dự kiến và đề xuất cho các lô chưa làm.
**Independent Test**: Kỳ đang chạy; trang hiện "đã bán so với dự báo đến hôm qua" và số nên tăng hoặc giảm ở các lô chưa bắt đầu.
**Acceptance Scenarios**:

1. **Given** nhu cầu thực trong kỳ cao hơn dự báo 10%, **When** xem, **Then** tồn cuối kỳ dự kiến thấp hơn và đề xuất tăng các lô chưa làm.
2. **Given** kế hoạch đã duyệt, **When** xem đề xuất, **Then** kế hoạch không đổi; người dùng tự sửa Lệnh sản xuất nháp hoặc dùng số này cho kỳ sau.

### Edge Cases

- Sai số kiểm chứng không có (lịch sử ngắn): tồn an toàn theo mức phục vụ không tính được, dùng cách số ngày bán và báo rõ.
- Một ngày vượt giờ trên nhiều máy: dời đủ để máy thiếu nhiều nhất hết vượt.
- Bậc giá hết hiệu lực hoặc của nhà cung cấp khác: không dùng.
- Nhà cung cấp chưa đủ lịch sử nhận hàng: dùng số nhập tay, ghi "Nhập tay".
- Kỳ chưa bắt đầu: phần theo dõi trong kỳ không hiện.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-012**: Bộ sinh dữ liệu MUST có mùa vụ theo tháng, hiệu ứng Tết theo âm lịch, ngày lễ, nhiễu Poisson–Gamma và đơn dự án cho hàng đặt riêng; có phiên bản và hạt giống.
- **FR-013**: Tồn an toàn MUST tính được theo mức phục vụ từ sai số dự báo trên cửa sổ R+L ngày của cùng phương pháp; cách "số ngày bán" vẫn chọn được.
- **FR-014**: Lập lô MUST xét giờ máy thường của từng máy và giờ đã dùng cho các kế hoạch đã duyệt; phần vượt được làm sớm hơn.
- **FR-015**: Mô phỏng MUST cho các công đoạn của các bán thành phẩm khác nhau chạy song song; công đoạn cha chờ mọi công đoạn con.
- **FR-016**: So sánh nhà cung cấp MUST dùng bậc giá (Pricing Rule mua, theo nhà cung cấp và mã hàng), giữ tồn an toàn vật tư, và dùng tỷ lệ đúng hạn đo từ phiếu nhập kho khi đủ dữ liệu.
- **FR-017**: Dự báo MUST xếp kiểu nhu cầu theo ADI và CV² và cho thấy sai số theo tuần của cả hai phương pháp.
- **FR-018**: PPC-WLS MUST dùng ngày lễ của lịch nhà máy làm biến lịch (như biến sự kiện của M5 trong bài báo), chỉ với ngày đã biết trước.
- **FR-019**: Giá thành MUST tách thêm nguyên nhân hao hụt từ Process Loss của ERPNext, và lấy chi phí thêm thực tế từ bảng Additional Costs của phiếu sản xuất.
- **FR-020**: Kế hoạch đã duyệt và đang chạy MUST cho thấy nhu cầu thực trong kỳ so với dự báo, dự báo lại phần còn lại, tồn cuối kỳ dự kiến và đề xuất cho các lô chưa làm, không đổi kế hoạch.
- **FR-021**: Thay đổi tay về tồn đầu kỳ và nhà cung cấp MUST được ghi vào dòng thời gian của kế hoạch cùng lý do người dùng nhập.

### Business Rules and Process Impacts

| Rule ID | Trigger and inputs | Decision or calculation | Output and exception | Upstream/downstream impact |
|---|---|---|---|---|
| BR-008 | Mức phục vụ α, sai số tổng P = R + L = 14 ngày trên giai đoạn kiểm chứng | Tồn an toàn = làm tròn lên(z(α) × RMSE) | Không có sai số thì dùng số ngày bán | Sản lượng (BR-001) |
| BR-009 | Tải mỗi máy mỗi ngày = Σ số lượng × phút/đơn vị | Quét từ ngày cuối về trước; ngày vượt giờ dời phần dư của lô có tuần bán muộn nhất sang ngày làm việc trước | Không dời trước ngày lập + 1, và không quá 28 ngày trước ngày làm đầu tiên của lô. Phần còn dư là "thiếu giờ" | Thay BR-002 khi máy thiếu giờ: lô có thể dài hơn 7 ngày và chung ngày với lô trước |
| BR-010 | Bậc giá của nhà cung cấp | Giá = bậc cao nhất mà lượng đặt đạt; nếu mua lên bậc sau có tổng tiền thấp hơn thì mua lên | Lý do "Mua lên bậc giá" | Phần dư dùng cho đợt sau |
| BR-011 | Tồn vật tư O, tồn an toàn vật tư S | Tồn dùng được = max(0, O − S); nếu O < S thì đợt đầu mua thêm S − O | | Đơn mua |
| BR-012 | Phiếu nhập kho 365 ngày trước ngày lập | Đúng hạn = ngày nhập ≤ ngày hẹn trên đơn mua; cần ít nhất 10 dòng | Không đủ thì dùng số nhập tay | BR-004 |
| BR-013 | 365 ngày lịch sử | ADI = số ngày / số ngày có đơn; CV² của lượng các ngày có đơn. Ngưỡng 1,32 và 0,49 (Syntetos, Boylan, Croston 2005) | Đều, dao động, gián đoạn, thất thường | Cách hiển thị dự báo |
| BR-014 | Lô đã sản xuất có hao hụt L đơn vị | Hao hụt = L × giá chuẩn một đơn vị; lượng vật tư và giờ công so với chuẩn của (đạt + hao hụt) | Năm nguyên nhân cộng đúng tổng chênh lệch | Báo cáo giá thành (BR-007) |
| BR-015 | Kỳ đang chạy, hôm nay T | Tồn cuối dự kiến = tồn đầu + đã làm + còn làm − đã đặt đến T − dự báo lại T đến cuối kỳ; đề xuất = tồn an toàn − tồn cuối dự kiến | Chỉ đề xuất, không sửa kế hoạch | Lệnh sản xuất nháp, kế hoạch kỳ sau |

**Source and document lineage**: Không đổi. Thêm đọc Pricing Rule, Purchase Receipt, Item (Safety Stock), Stock Entry (Process Loss, Additional Costs).
**Authorization and approval**: Không đổi.
**Native ERPNext boundary**: App vẫn chỉ tạo bản nháp. Bậc giá, tồn an toàn vật tư, hao hụt và chi phí thêm dùng trường gốc của ERPNext.
**Lifecycle and change history**: Không đổi. Kế hoạch đã duyệt không đổi số vì đề xuất trong kỳ.

### Non-functional Requirements

- **NFR-001 Quy mô**: Phần tính của một kế hoạch 200 sản phẩm, 91 ngày, xong dưới 120 giây trên máy phát triển, đo bằng script.
- **NFR-002 Nâng cấp**: Site có dữ liệu Feature 010 chạy `migrate` lên 011 không lỗi; con số đã lưu của mọi kế hoạch không đổi; kế hoạch cũ vẫn mở,
  mô phỏng, tính giá thành được; kế hoạch nháp cũ tính lại được. Tính lại cho ra số mới vì dự báo và quy tắc đã đổi, đó là điều mong muốn.
- **NFR-003 Đồng thời**: Hai người cùng bấm tạo Lệnh sản xuất hoặc Đơn mua cho một kế hoạch không tạo trùng.
- **NFR-004 Truy vết**: Như FR-021; các thay đổi trên chứng từ kế hoạch vẫn theo lịch sử phiên bản của Frappe.
- **NFR-005 Minh bạch**: Mỗi con số mới có cách tính hiện trên trang (công thức, nguồn số liệu, số tay hay đo được).

## Success Criteria *(mandatory)*

- **SC-005**: Trên dữ liệu mới, mọi kế hoạch demo sau khi tính có 0 lô trễ khi không có sự cố, hoặc báo rõ số giờ thiếu.
- **SC-006**: Tồn an toàn của Industrial Custom lớn hơn của hai sản phẩm downlight tính theo số ngày bán tương đương. **Đã bỏ** ngày 2026-12-24,
  xem Feature 012.
- **SC-007**: Tổng năm nguyên nhân chênh lệch bằng tổng chênh lệch của từng lô, sai số không quá 1 ₫.
- **SC-008**: NFR-001 đến NFR-003 có bằng chứng trong `evidence.md`.

## Assumptions and Limitations

- Mọi dữ liệu vẫn là tổng hợp, không phải số của doanh nghiệp thật. `docs/DU_LIEU_DEMO.md` ghi lý do của từng giả định.
- Tồn an toàn theo phân phối chuẩn kém chính xác với hàng thất thường; đây là cách sách giáo khoa và được ghi là giới hạn.
- San tải là quy tắc đơn giản (dời về trước), không phải tối ưu lịch máy. Lô vẫn dùng máy ghi trên BOM; máy thay thế chỉ là phương án ở bước 4.
  Giới hạn 28 ngày được thêm khi triển khai, để một lô không được làm quá sớm so với tuần bán của nó (giữ tồn và vốn lâu); phần không dời được
  thì báo thiếu giờ để người dùng chọn tăng ca hoặc máy khác.
- Lượng đặt tối thiểu áp dụng cho từng đợt giao. Khi san tải chia nhu cầu một vật tư sang hai tháng, có thể phải mua tối thiểu hai lần.
- Theo dõi trong kỳ coi đơn bán đã ghi nhận là nhu cầu đã xảy ra, vì hệ thống không theo dõi giao hàng.

## Business Approval

**Owner decision**: Ngày 2026-12-24 chủ dự án viết: đề xuất 1, 2, 3, 4, 6 "rất hay"; đề xuất 5 "không phù hợp với ý tưởng ban đầu do nó
liên quan đến bán hàng... nhưng nếu bạn có cách hiện thực hoá nó tốt thì tôi vẫn cho phép thực hiện"; yêu cầu phi chức năng "nếu nó không
khiến chúng ta overengineering thì bạn cứ thực hiện"; dữ liệu đầu vào "bạn cũng phải tự tạo ban đầu sao cho phù hợp với thực tế nhất".
**Approval evidence**: Tin nhắn trong phiên làm việc ngày 2026-12-24. Đề xuất 5 được làm ở dạng chỉ đọc (US11), đọc Sales Order như lịch sử nhu cầu,
không thêm chức năng bán hàng. Nghiệm thu kết quả vẫn thuộc chủ dự án.
**Hàng thất thường**: sau khi xem `evidence.md`, chủ dự án quyết định ngày 2026-12-24 "Giữ cảnh báo": không thêm phương pháp dự báo thứ ba.
