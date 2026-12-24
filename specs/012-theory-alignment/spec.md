# Feature Specification: Căn chỉnh theo cơ sở lý thuyết

**Feature Branch**: `012-theory-alignment` (từ `011-planning-depth`)
**Created**: 2026-12-24
**Status**: Chủ dự án yêu cầu rà soát và cho phép sửa mã theo cơ sở lý thuyết (xem cuối tài liệu). Chờ nghiệm thu
**Input**: Câu hỏi của chủ dự án ngày 2026-12-24 về cơ sở khoa học của các quyết định và phép tính

## Scope and Evidence

**Business problem and decision**: Khóa luận cần cơ sở lý thuyết cho mọi quyết định và phép tính của sản phẩm. Feature này rà soát từng quy tắc
của Feature 010 và 011, so với bài báo PPC-WLS và với các bài trên tạp chí Q1, Q2 hoặc hội nghị A*, A, B. Quy tắc lệch nguồn thì được sửa.
Quy tắc chưa có nguồn thì được ghi là giả định. Kết quả nằm ở `docs/CO_SO_LY_THUYET.md`.

**AS-IS evidence** (mã nguồn ở commit `c7dd6e9` của nhánh `011-planning-depth`):

- BR-008: tồn an toàn = z(α) × RMSE của sai số 14 ngày, đo trên các cửa sổ của giai đoạn kiểm chứng. Cách này giả định sai số có phân phối chuẩn.
  Bài báo (mục 3.5, công thức 5) dùng phân vị thực nghiệm của sai số tại 12 thời điểm hiệu chỉnh, co về phân vị của nhóm cùng kiểu nhu cầu.
- Hai phương pháp được so bằng WAPE theo ngày trên 3 khối 28 ngày. Bài báo (mục 3.6) đo WAPE trên P ngày, ở các lần xem xét hằng tuần.
- BR-013 phân loại kiểu nhu cầu khi có từ 2 ngày có đơn. Bài báo (mục 3.2) cần ít nhất 20.
- BR-009 giới hạn làm sớm 28 ngày là con số tự đặt. Giờ thiếu bị đếm trùng: khi thử giới hạn theo chi phí, Quý 1/2027 báo Driver Assembly Bench 1 thiếu 627 giờ.
- BR-010 mua lên bậc giá khi tiền hàng thấp hơn, không tính chi phí giữ phần mua thêm.
- BR-012 dùng số nhập tay, đến 10 lần nhận hàng thì đổi hẳn sang số đo.
- Tăng ca nhập được đến 12 giờ mỗi ngày. Bộ luật Lao động 2019 (Điều 107) cho tối đa 50% giờ làm việc bình thường của ngày và 40 giờ mỗi tháng.
- Người tạo đơn mua không có quyền permlevel 1 của Purchase Order (ô Ignore Pricing Rule) nhận đơn bị chiết khấu hai lần: đơn mua nháp của Quý 2/2027
  thấp hơn kế hoạch 1.840.155 ₫. Hai bậc giá chip 3030 không có độ ưu tiên, nên ERPNext từ chối đơn từ 10.000 chip với những người này.

**In scope**: tài liệu cơ sở lý thuyết; sửa BR-008, BR-009, BR-010, BR-012, BR-013 và phép đo sai số; thêm BR-016 giới hạn tăng ca; sửa hai lỗi giá
đơn mua; dữ liệu demo và hướng dẫn theo quy tắc mới.

**Out of scope**: phương pháp dự báo thứ ba (SBA, TSB, ADIDA), vì hiến chương chỉ cho hai phương pháp; chính sách chọn lọc của bài báo; lập lịch tối ưu
bằng quy hoạch nguyên; thời gian đệm cho vật tư; tín hiệu theo dõi dự báo; giới hạn tăng ca theo năm.

**Tiêu chí cũ được thay**: SC-006 của Feature 011 (tồn an toàn của Industrial Custom, tính theo số ngày bán, lớn hơn của hai downlight) dựa trên
z × RMSE, cách tính coi sai số đối xứng quanh 0. Công thức (5) lấy phân vị của sai số có dấu: khi dự báo đã cao hơn nhu cầu thì không cần thêm dự phòng.
Ở Quý 2/2027, cả 12 sai số của Industrial Custom đều âm, nên tồn an toàn bằng 0. Kịch bản 3 của User Story 13 thay tiêu chí đó. Chủ dự án đồng ý
ngày 2026-12-24 (xem cuối tài liệu).

## User Scenarios & Testing *(mandatory)*

### User Story 12 - Cơ sở lý thuyết của mọi quyết định (Priority: P1)

**Actor and trigger**: Nhóm khóa luận và giảng viên hướng dẫn, khi viết chương cơ sở lý thuyết hoặc khi bảo vệ.
**Inputs and outputs**: Các quy tắc BR-001 đến BR-016; kết quả là bảng nguồn và trạng thái của từng quy tắc, cùng danh mục tài liệu có DOI và hạng.
**Independent Test**: Chọn một quy tắc bất kỳ trong spec 010 đến 012 và tìm được nó trong `docs/CO_SO_LY_THUYET.md`.
**Acceptance Scenarios**:

1. **Given** một quy tắc, **When** tra tài liệu, **Then** thấy nguồn (tác giả, năm, tạp chí, DOI, hạng) hoặc nhãn "Giả định".
2. **Given** một tài liệu tham khảo có DOI, **When** mở DOI, **Then** đúng tên bài, tạp chí, tập và trang.

### User Story 13 - Tồn an toàn theo công thức (5) (Priority: P1)

**Actor and trigger**: Nhân viên kế hoạch, khi tính sản lượng.
**Inputs and outputs**: Sai số của nhu cầu 14 ngày tại 12 thời điểm hiệu chỉnh, của phương pháp mà kế hoạch dùng; mức phục vụ; kiểu nhu cầu.
Kết quả là tồn an toàn và cách tính hiện trên trang.
**Independent Test**: Trang hiện phân vị của sản phẩm, của nhóm, trọng số và kết quả.
**Acceptance Scenarios**:

1. **Given** 12 sai số −5, −3, 0, 2, 4, 6, 8, 10, 12, 14, 16, 18, mức 95% và không có sản phẩm khác cùng kiểu, **When** tính, **Then** tồn an toàn = 17
   (phân vị 16,9 làm tròn lên).
2. **Given** thêm một sản phẩm cùng kiểu có 12 sai số bằng 30, **When** tính, **Then** tồn an toàn = 26.
3. **Given** mọi sai số đều âm, **When** tính, **Then** tồn an toàn = 0 và trang nói rằng dự báo đã chứa phần dự phòng.

### User Story 14 - Sai số 14 ngày (Priority: P2)

**Actor and trigger**: Nhân viên kế hoạch, ở bước dự báo.
**Inputs and outputs**: 84 ngày kiểm chứng; kết quả là WAPE của nhu cầu 14 ngày của cả hai phương pháp, cùng WAPE theo ngày và theo tuần.
**Acceptance Scenarios**:

1. **Given** 84 ngày kiểm chứng, **When** tính, **Then** có 11 lần xem xét cách nhau 7 ngày, mỗi lần so tổng 14 ngày với dự báo của nó.
2. **Given** hai phương pháp, **When** xem, **Then** nhãn "sát thực tế hơn" dựa trên sai số 14 ngày.

### User Story 15 - San tải theo chi phí (Priority: P1)

**Actor and trigger**: Nhân viên kế hoạch, khi máy quá tải.
**Inputs and outputs**: Phút mỗi đơn vị trên từng máy, đơn giá giờ máy, phụ trội tăng ca, giá thành chuẩn, chi phí giữ hàng mỗi năm.
Kết quả là số ngày tối đa được làm sớm và giờ thiếu.
**Acceptance Scenarios**:

1. **Given** tăng ca tốn thêm 9.500 ₫ mỗi đơn vị và giữ hàng tốn 147,6 ₫ mỗi đơn vị mỗi ngày, **When** tính, **Then** được làm sớm tối đa 64 ngày.
2. **Given** hai máy quá tải cùng ngày và máy xét sau dời được phần việc mà máy xét trước không dời được, **When** tính, **Then** giờ thiếu chỉ gồm phần
   còn vượt sau khi san tải xong.
3. **Given** chi phí giữ hàng bằng 0, **When** tính, **Then** chỉ ngày lập giới hạn việc làm sớm.

### User Story 16 - Mua hàng có chi phí giữ hàng và tỷ lệ đúng hẹn học dần (Priority: P2)

**Actor and trigger**: Nhân viên kế hoạch hoặc mua hàng.
**Acceptance Scenarios**:

1. **Given** cần 9.380 chip, giá 2.400 ₫, bậc 10.000 chip giá 2.250 ₫, giữ hàng 20% mỗi năm, **When** phần dư chờ 7 ngày, **Then** mua 10.000;
   **When** chờ 30 ngày, **Then** mua 9.380.
2. **Given** nhà cung cấp nhập tay 91% và giao đúng hẹn 18 trên 18 lần, **When** so sánh, **Then** tỷ lệ đúng hẹn là 96,8%. Chưa giao lần nào thì bằng số nhập tay.
3. **Given** người tạo đơn không có quyền Ignore Pricing Rule, **When** tạo đơn mua nháp, **Then** giá từng dòng bằng giá của kế hoạch.

### User Story 17 - Tăng ca trong giới hạn luật (Priority: P2)

**Actor and trigger**: Quản lý, ở bước điều hành sản xuất.
**Acceptance Scenarios**:

1. **Given** máy 8 giờ mỗi ngày và yêu cầu 6 giờ tăng ca mỗi ngày, **When** mô phỏng, **Then** mỗi ngày dùng tối đa 4 giờ và mỗi tháng tối đa 40 giờ.
2. **Given** người dùng nhập 4,5 giờ tăng ca mỗi ngày, **When** so sánh phương án, **Then** trang từ chối và nêu Điều 107.

### Edge Cases

- Chưa có sai số (lịch sử quá ngắn cho phương pháp đã chọn): tồn an toàn dùng số ngày bán, như Feature 011.
- Sản phẩm có dưới 20 ngày có đơn có kiểu "Chưa rõ". Các sản phẩm này lập thành một nhóm cho công thức (5).
- Kế hoạch tính trước Feature 012 vẫn hiện cách tính cũ (z × σ) cho đến khi tính lại.
- Chi phí giữ hàng bằng 0: làm sớm không giới hạn theo chi phí, và mua lên bậc chỉ so tiền hàng.
- Sự cố đã lưu từ trước với hơn 4 giờ tăng ca mỗi ngày: mô phỏng vẫn giới hạn ở 4 giờ.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-022**: `docs/CO_SO_LY_THUYET.md` MUST ghi nguồn hoặc nhãn giả định cho mọi quy tắc BR-001 đến BR-016, kèm danh mục tài liệu có DOI và hạng.
- **FR-023**: Tồn an toàn theo mức phục vụ MUST theo công thức (5) của bài báo, với sai số riêng của phương pháp mà kế hoạch dùng.
- **FR-024**: Dự báo MUST cho thấy WAPE của nhu cầu 14 ngày của cả hai phương pháp, đo ở các lần xem xét hằng tuần trong 84 ngày kiểm chứng.
- **FR-025**: Kế hoạch MUST có chi phí giữ hàng mỗi năm (mặc định 20%), dùng cho san tải và cho bậc giá.
- **FR-026**: Mô phỏng và ô nhập MUST giữ tăng ca trong giới hạn của Bộ luật Lao động 2019 theo ngày và theo tháng.
- **FR-027**: Giá trên đơn mua nháp MUST bằng giá của kế hoạch, với mọi người dùng được phép tạo đơn mua.

### Business Rules and Process Impacts

| Rule ID | Trigger and inputs | Decision or calculation | Output and exception | Upstream/downstream impact |
|---|---|---|---|---|
| BR-008 (định nghĩa lại) | Mức phục vụ τ; sai số e = nhu cầu 14 ngày − dự báo 14 ngày tại 12 thời điểm hiệu chỉnh; kiểu nhu cầu g | SS = max(0, λ q_τ(e của sản phẩm) + (1 − λ) q_τ(e của nhóm g)), λ = n/(n + 24) = 1/3; phân vị kiểu 7; làm tròn lên | Không có sai số thì dùng số ngày bán | Sản lượng (BR-001) |
| BR-009 (định nghĩa lại) | Phút mỗi đơn vị m, đơn giá giờ máy r, phụ trội p, giá thành chuẩn c, chi phí giữ hàng h mỗi năm | Được làm sớm tối đa d = m/60 × r × p / (c × h / 365) ngày trên máy đó; quét lùi như cũ | Giờ thiếu = phần vượt giờ thường còn lại từ ngày lập đến ngày làm cuối, đếm một lần | Lô, vật tư, bước 4 |
| BR-010 (định nghĩa lại) | Lượng cần q, bậc giá, chi phí giữ hàng h, số ngày chờ t đến lần cần kế tiếp | Mua lên mốc Q khi Q × giá(Q) + (Q − q) × giá(Q) × h × t/365 < q × giá(q) | Lý do "mua lên bậc"; chi phí giữ hàng hiện trong so sánh | Đơn mua |
| BR-012 (định nghĩa lại) | Số nhập tay a; số lần giao n và số lần đúng hẹn k trong 365 ngày | Đúng hẹn = (10 a + 100 k)/(10 + n) | Không có lần giao thì bằng a | BR-004 |
| BR-013 (định nghĩa lại) | 365 ngày lịch sử | Như cũ, nhưng cần ít nhất 20 ngày có đơn | Dưới 20 thì "Chưa rõ" | Cách hiển thị, nhóm của BR-008 |
| BR-016 (mới) | Giờ thường H của máy trong ngày, giờ tăng ca yêu cầu | Tăng ca ≤ 0,5 H mỗi ngày và ≤ 40 giờ mỗi tháng trên mỗi máy | Nhập quá giới hạn ngày thì bị từ chối | Phương án ở bước 4 |

**Source and document lineage**: Không đổi.
**Authorization and approval**: Không đổi.
**Native ERPNext boundary**: Đơn mua dùng Pricing Rule của ERPNext; dòng đơn ghi giá niêm yết và chiết khấu của bậc. Không sửa lõi.
**Lifecycle and change history**: Không đổi. Kế hoạch đã duyệt giữ số đã lưu.

### Non-functional Requirements

- **NFR-001 Quy mô**: Như Feature 011, đo lại với các quy tắc mới: 200 sản phẩm, 91 ngày, dưới 120 giây.
- **NFR-002 Nâng cấp**: Site có dữ liệu Feature 011 chạy `migrate` lên 012 không lỗi; số đã lưu không đổi; kế hoạch cũ mở được với ba vai trò.
- **NFR-003 Đồng thời**: Như Feature 011.
- **NFR-005 Minh bạch**: Trang hiện công thức (5) với từng số, sai số 14 ngày, chi phí giữ hàng, cách tính tỷ lệ đúng hẹn và giới hạn tăng ca.

## Success Criteria *(mandatory)*

- **SC-009**: Mọi quy tắc BR-001 đến BR-016 có nguồn hoặc nhãn giả định trong `docs/CO_SO_LY_THUYET.md`.
- **SC-010**: Tổng các đơn mua nháp bằng tiền mua của kế hoạch khi người tạo đơn là quản lý hoặc mua hàng.
- **SC-011**: NFR-001 đến NFR-003 có bằng chứng trong `evidence.md`.

## Assumptions and Limitations

- Chi phí giữ hàng 20% mỗi năm và độ mạnh tiên nghiệm 10 lần giao là giả định của nhóm (`docs/DU_LIEU_DEMO.md`).
- Mỗi máy được coi như có tổ vận hành riêng khi giới hạn tăng ca. Giới hạn theo năm chưa được kiểm.
- Trong dữ liệu demo, mỗi kiểu nhu cầu chỉ có một sản phẩm, nên phần nhóm của công thức (5) bằng chính sản phẩm đó.
- Mười hai thời điểm cho ít thông tin về phân vị cao; bài báo cũng ghi giới hạn này.

## Business Approval

**Owner decision**: Ngày 2026-12-24, chủ dự án viết: "vì chúng ta phải có cơ sở lý thuyết để có thể đưa ra các quyết định, tính toán và đưa ra lí do
vì sao lại làm như thế, những gì bạn triển khai có đi theo các nghiên cứu khoa học được đăng trên các tạp chí uy tín Q1, Q2 và ở rank A, B trở lên không,
nếu chưa thì bạn có thể tìm để làm cơ sở lí thuyết cho chúng tôi nhé, nếu cần có thể code lại để làm dựa trên cơ sở lý thuyết này".
**Approval evidence**: Tin nhắn trong phiên làm việc ngày 2026-12-24. Tin nhắn này cho phép rà soát và sửa mã theo nguồn. Giới hạn tăng ca theo luật,
thứ tự đề xuất phương án và các giả định ở mục 6 của `docs/CO_SO_LY_THUYET.md` cần chủ dự án xác nhận khi nghiệm thu.
**Owner decision**: Ngày 2026-12-24, sau khi đọc kết quả, chủ dự án viết: "Đồng ý bỏ SC-006, commit vào nhánh 012 đi". SC-006 của Feature 011 được bỏ.
**Owner decision**: Cùng ngày, chủ dự án viết: "Đồng ý các giả định ở mục 6", và đánh dấu CHK207, CHK208 (giới hạn tăng ca trên từng máy, thứ tự đề xuất phương án).
Các giả định của feature này đã được xác nhận. Hạng tạp chí đã được tra ngày 2026-12-24 (mục 7.3 của `docs/CO_SO_LY_THUYET.md`), chờ chủ dự án
đánh dấu CHK202; còn lại nghiệm thu (T222).
