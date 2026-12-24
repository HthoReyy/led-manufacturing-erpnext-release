> **Báo cáo khảo sát đã được chủ dự án duyệt hướng ngày 19/12/2026, kèm các chỉnh sửa bắt buộc.**
> Nội dung bên dưới giữ nguyên như lúc trình duyệt. Khi có khác biệt, [spec.md](spec.md) có hiệu lực.
>
> Các điểm **không còn hiệu lực**:
> - Quyết định 3 và bước 6 mục 3 (tạo PO không gắn Material Request): **bị bác**. Xem [native-integration.md](native-integration.md).
> - Quyết định 4 (lượng dư do làm tròn): chỉ còn giá trị tư vấn, chưa có đường phát hành an toàn.
> - Mục 6 và bước 4 mục 7 (bốn trạng thái tiền luôn cộng bằng giá trị ban đầu): chỉ đúng khi giá và thuế không đổi.
>   Phân bổ tạm ứng phải đọc từ chứng từ, không suy ra theo tỷ lệ.
> - Mục 7 (số liệu chưa thuế, điều khoản tạm ứng): thay bằng [scenarios.md](scenarios.md).
> - Kịch bản 7 mục 10 (PO tạo từ đề xuất): thay bằng các tiêu chí trong [acceptance.md](acceptance.md).

# Feature 005 – Hoạch định mua hàng và dòng tiền thanh toán
## Báo cáo khảo sát nghiệp vụ, trình duyệt phạm vi

Ngày 19/12/2026 · Mốc xuất phát `486ae41c…1144ba43` (đã kiểm tra: đúng HEAD, cây làm việc sạch) · Chưa thay đổi mã nguồn, dữ liệu hay cấu hình nào.

## 1. Context – vì sao cần tính năng này

Feature 004 chọn được dự báo. MRP hiện tại đã biến dự báo thành nhu cầu vật tư theo ngày. Sau đó hệ thống dừng lại: người mua phải tự gộp đơn, tự chọn nhà cung cấp (NCC), tự ước tính chi phí và tự đoán ngày phải trả tiền.

Feature 005 nối phần còn thiếu: **nhu cầu vật tư → đề xuất mua → chọn NCC → chi phí dự kiến → lịch tiền cần chuẩn bị**. Con người vẫn là người quyết định. Chứng từ mua hàng và kế toán vẫn là chứng từ native của ERPNext.

**Đề nghị phê duyệt:** Ưu tiên 1 và Ưu tiên 2 ở mục 4, cùng 8 quyết định ở mục 9.

Quan hệ với đề cương: mua hàng, thời gian cung ứng và tình huống giao trễ nằm trong phạm vi gốc; kế toán chuyên sâu nằm ngoài. Lịch thanh toán dự kiến là **phần mở rộng**, cần chủ dự án duyệt. Nó chỉ dự báo và đọc chứng từ, không hạch toán.

## 2. Hiện trạng đã kiểm chứng

Ký hiệu: `APP` = `custom_apps/led_planning/led_planning`; `ERP` = `/workspace/development/lmd-bench/apps/erpnext/erpnext`. Kết luận dựa trên đọc mã nguồn; số liệu dựa trên đọc site kiểm thử cô lập ở chế độ chỉ đọc.

| Câu hỏi nghiệp vụ | led_planning đã có | ERPNext đã có | Còn thiếu |
|---|---|---|---|
| 1. Mua gì? | Có: MRP nhiều cấp, truy vết về nhu cầu (`APP/engine/timed.py`) | Production Plan, báo cáo MRP | – |
| 2. Mua bao nhiêu? | Lượng thiếu theo từng ngày, đã trừ tồn kho, PO và yêu cầu mua hợp lệ (`APP/engine/material_planning.py:purchase_rows`) | Chặn PO dưới lượng tối thiểu của mặt hàng (`purchase_order.py:331`) | Gộp đơn; lượng tối thiểu và bội số đóng gói theo NCC |
| 3. Khi nào đặt, khi nào nhận? | Ngày đặt = ngày cần − lead time của **mặt hàng** | Item Price và báo giá có lead time theo NCC | Ngày đặt theo **từng NCC** |
| 4. Chọn NCC nào? | Không có | Báo cáo so sánh báo giá, đánh dấu đơn giá thấp nhất | So sánh gắn với ngày cần, lượng tối thiểu, hiệu lực giá và điều khoản trả tiền |
| 5. Chi phí bao nhiêu? | Không có giá trị tiền | Item Price, Supplier Quotation, PO | Giá trị dự kiến của cả kế hoạch |
| 6. Khi nào trả, bao nhiêu? | Không có | Công nợ phải trả, tính **từ hóa đơn** | Lịch tiền từ lúc lập kế hoạch đến lúc đã trả |

**Những phát hiện ảnh hưởng trực tiếp đến thiết kế**

1. **Dòng mua bị chia quá nhỏ.** Lần chạy thật LED-MRP-00017 tạo 34 dòng theo ngày cho mỗi mặt hàng (dây điện 68 dòng).
2. **Lượng tối thiểu mới chỉ được cảnh báo.** MRP ghi rõ là không áp dụng (`APP/adapters/erpnext.py:61`), còn ERPNext chặn PO nếu không đạt. ERPNext chỉ lưu một mức cho mỗi mặt hàng, không theo NCC.
3. **Làm tròn lên có thể phá vỡ truy vết.** Nếu PO lớn hơn yêu cầu mua đã liên kết, bước đối chiếu trả về "Needs Review" (`APP/adapters/purchase_lineage.py:122`).
4. **Cách tạo PO quyết định MRP lần sau có đúng không** (`APP/adapters/erpnext.py:99-116`):
   - PO không gắn Material Request: được tính là hàng sắp về.
   - PO gắn Material Request tạo tay: bị loại kèm cảnh báo, nên MRP có thể đề xuất mua lại.
   - PO gắn yêu cầu do led_planning phát hành: được tính sau khi đối chiếu. Đường này đang **bị khóa** vì Feature 003 chưa bật vận hành.
5. **Lịch thanh toán trên PO tính từ ngày đặt hàng**, không phải ngày nhận hàng hay hóa đơn (`ERP/controllers/accounts_controller.py:2903`). Nếu dùng nguyên trạng, ngày cần tiền sẽ sớm hơn thực tế.
6. **Quyền hiện tại chưa khớp.** Purchasing Officer không đọc được kết quả MRP. Không vai trò LED nào đọc được hóa đơn mua hay phiếu chi.
7. **Dữ liệu demo chưa đủ.** Mỗi vật tư chỉ có một NCC; chưa có điều khoản trả tiền, lượng tối thiểu, báo giá, PO hay hóa đơn.

## 3. Quy trình đề xuất (TO-BE)

| Bước | Người thực hiện | Việc làm | Kết quả |
|---|---|---|---|
| 1 | Production Planner | Chọn một lần chạy MRP vật tư đã lưu và khoảng thời gian gộp đơn | Nhu cầu ròng theo vật tư |
| 2 | Hệ thống | Với từng NCC: tính lượng đặt, hạn đặt, ngày nhận, chi phí, lịch trả tiền | Bảng phương án kèm giải thích |
| 3 | Purchasing Officer | Thiếu giá thì gửi RFQ và nhập Supplier Quotation trên ERPNext | Báo giá native |
| 4 | Purchasing Officer | Chọn phương án; nêu lý do nếu khác gợi ý | Đề xuất mua chờ duyệt |
| 5 | Production Manager | Xem ảnh hưởng đến thiếu hàng, chi phí, tiền; duyệt hoặc trả lại | Đề xuất đã duyệt, **chưa phải đơn hàng** |
| 6 | Purchasing Officer | Tạo và submit PO trên ERPNext, rồi liên kết PO vào đề xuất | Chi phí đã cam kết |
| 7 | Kho, Kế toán | Purchase Receipt, Purchase Invoice, Payment Entry như hiện nay | Tồn kho, công nợ, tiền đã trả |
| 8 | Hệ thống | Đọc trạng thái chứng từ, cập nhật lịch tiền; lần MRP sau thấy PO mới | Vòng kế hoạch khép kín |

Hệ thống không tự tạo, submit hay hủy chứng từ nào ở bước 3, 6 và 7.

## 4. Ranh giới và thứ tự ưu tiên

**Ưu tiên 1 – Đề xuất mua và so sánh NCC** (câu hỏi 1–5)
- Gộp dòng mua; áp dụng lượng tối thiểu và bội số đóng gói; hiển thị lượng dư.
- So sánh NCC có giải thích; cho phép chia một nhu cầu thành nhiều đợt.
- Cho biết phương án chịu được NCC giao trễ bao nhiêu ngày trước khi thiếu hàng.
- Lưu quyết định, lý do và người duyệt.

**Ưu tiên 2 – Lịch tiền theo tuần** (câu hỏi 5–6)
- Bốn trạng thái tiền tách biệt (mục 6), truy ngược được về đề xuất hoặc chứng từ.

**Để sau** – Điểm tin cậy NCC từ lịch sử giao hàng (chưa có dữ liệu nhận hàng), so sánh với hạn mức tiền, chiết khấu trả sớm, đa tiền tệ.

**Không làm** – Tự động đặt hàng, tối ưu toán học, dự báo số dư ngân hàng, hạch toán, thay đổi công thức MRP, bật Feature 003, sửa lõi ERPNext.

## 5. Màn hình, đầu vào, đầu ra và vai trò

Đề xuất **một trang mới** "Procurement & Payment Planning", mở từ Planning Dashboard, gồm ba tab:

| Tab | Người dùng thấy | Thao tác chính |
|---|---|---|
| Nhu cầu cần mua | Vật tư, lượng thiếu, ngày cần đầu tiên, tồn kho, hàng sắp về | Chọn vật tư và khoảng gộp |
| So sánh NCC | Lượng đặt, lượng dư, ngày nhận, tổng tiền, điều khoản, lý do gợi ý | Chọn, ghi lý do, gửi duyệt |
| Lịch thanh toán | Số tiền theo tuần và trạng thái | Mở chứng từ gốc |

**Đầu vào:** MRP Run đã lưu; Item Price; Supplier Quotation; Supplier và Payment Terms; PO, Purchase Receipt, Purchase Invoice, Payment Entry.
**Đầu ra:** đề xuất mua có lịch sử duyệt; bảng so sánh; lịch tiền theo tuần; danh sách cảnh báo.

| Vai trò | Quyền đề xuất |
|---|---|
| LED Production Planner | Lập đề xuất, xem so sánh; không duyệt |
| LED Purchasing Officer | Chọn NCC, gửi duyệt, liên kết PO; chỉ đọc phần nhu cầu cần mua, không mở toàn bộ MRP Run |
| LED Production Manager | Duyệt hoặc trả lại; không duyệt đề xuất do chính mình lập |
| Accounts User / Accounts Manager (native) | Xem tab Lịch thanh toán |
| LED Auditor | Chỉ đọc |

Số tiền từ hóa đơn và phiếu chi chỉ hiện với người có quyền đọc chứng từ đó; backend kiểm tra quyền, công ty và kho.

## 6. Quy tắc nghiệp vụ chính

**Số lượng và thời gian**
- Lượng đặt = lượng thiếu trong khoảng gộp, nâng lên lượng tối thiểu, rồi làm tròn theo bội số đóng gói. Lượng dư luôn hiển thị riêng.
- Hạn đặt = ngày thiếu đầu tiên − lead time của NCC. Nếu hạn đã qua, hệ thống báo "không kịp" và nêu lượng thiếu.
- Kết quả MRP đã cũ hoặc nguồn đã thay đổi thì phải chạy lại trước khi gửi duyệt.

**Gợi ý NCC, theo thứ tự**
1. Loại NCC đang bị giữ, bị chặn PO, báo giá hết hạn hoặc thiếu giá.
2. Ưu tiên phương án không gây thiếu hàng.
3. Trong số đó, chọn **tổng tiền phải chi** thấp nhất, không phải đơn giá thấp nhất.
4. Nếu bằng nhau, chọn phương án nhận hàng sớm hơn.

Không dùng điểm trọng số vì khó giải thích. Nếu không phương án nào kịp, hệ thống nói rõ và không gợi ý.

**Bốn trạng thái tiền**

| Trạng thái | Nguồn | Ý nghĩa |
|---|---|---|
| Dự kiến | Đề xuất chưa có PO | Có thể thay đổi, chưa có nghĩa vụ |
| Đã cam kết | PO đã submit, phần chưa có hóa đơn và chưa tạm ứng | Đã đặt hàng, chưa là công nợ |
| Phải trả | Phần chưa trả của Purchase Invoice đã submit | Công nợ thực tế |
| Đã trả | Payment Entry đã submit | Tiền đã chi |

- Mỗi đồng chỉ nằm ở **một** trạng thái: có PO thì rời "Dự kiến", có hóa đơn thì rời "Đã cam kết".
- Ngày trả của hai trạng thái đầu là **dự phóng**, tính từ ngày nhận hàng dự kiến; tạm ứng tính từ ngày đặt. Khi có hóa đơn, dùng ngày đến hạn trên hóa đơn.
- Khoản chưa có điều khoản trả tiền được đưa vào nhóm "Chưa xác định ngày", không tự đoán.

## 7. Ví dụ số: chip LED 3030 cho đèn Downlight 12W

**Nguồn số liệu.** Nhu cầu 2.730 chip, phân bổ tuần, giá 2.400 đ, lead time 9 ngày và giá vỏ nhôm 42.000 đ lấy từ dữ liệu site. Các mục sau là **giả định minh họa**: lịch dời sang 04/01/2027, tồn kho, PO-1, NCC B và C, lượng tối thiểu, điều khoản trả tiền, hóa đơn thùng carton. Chưa gồm thuế.

**Bước 1 – Lượng thiếu.** Ngày lập 21/12/2026. Tồn kho 300; PO-1 đang mở 500, về ngày 11/01.

| Tuần | 04/01 | 11/01 | 18/01 | 25/01 | 01/02 | 08/02 | Tổng |
|---|---|---|---|---|---|---|---|
| Nhu cầu | 402 | 564 | 558 | 564 | 558 | 84 | 2.730 |
| Thiếu lũy kế | 102 | 166 | 724 | 1.288 | 1.846 | 1.930 | **1.930** |

**Bước 2 – So sánh NCC** (nếu đặt ngày 21/12)

| | NCC A (Viet LED) | NCC B | NCC C |
|---|---|---|---|
| Đơn giá | 2.400 đ | **2.150 đ** | 2.550 đ |
| Lead time | 9 ngày | 24 ngày | 4 ngày |
| Tối thiểu / bội số | 500 / 500 | 5.000 / 1.000 | 200 / 200 |
| Lượng đặt (lượng dư) | 2.000 (70) | 5.000 (3.070) | 2.000 (70) |
| Ngày nhận | 30/12 | 14/01 | 25/12 |
| Thiếu hàng | Không | 102 từ 04/01, 166 từ 11/01 | Không |
| Tổng tiền | **4.800.000 đ** | 10.750.000 đ | 5.100.000 đ |
| Hạn đặt để kịp | 26/12 | 11/12 (đã qua) | 31/12 |

**Gợi ý: NCC A.** So theo đơn giá thì B thắng, nhưng B giao trễ và buộc chi thêm 5.950.000 đ so với A. C là phương án dự phòng, đắt hơn 300.000 đ.

**Rủi ro giao trễ.** Đơn của A chịu được trễ tối đa 5 ngày. Nếu A giao đúng hẹn, PO-1 chịu được trễ 21 ngày.

**Chia đợt.** Có thể mua từ A 1.000 chip nhận 30/12 và 1.000 chip nhận 25/01 (đặt trước 16/01). Vẫn không thiếu hàng; một nửa số tiền lùi hạn từ 29/01 sang 24/02.

**Bước 3 – Lịch tiền** (A trả sau 30 ngày; vỏ nhôm 455 cái = 19.110.000 đ, tạm ứng 30%, còn lại sau 30 ngày)

| Tuần bắt đầu | Khoản | Trạng thái | Số tiền |
|---|---|---|---|
| 28/12 | Tạm ứng vỏ nhôm (30/12) | Dự kiến | 5.733.000 đ |
| 04/01 | Hóa đơn thùng carton | Phải trả | 2.730.000 đ |
| 25/01 | Chip NCC A (29/01) | Dự kiến | 4.800.000 đ |
| 01/02 | Phần còn lại vỏ nhôm (03/02) | Dự kiến | 13.377.000 đ |
| 08/02 | Chip PO-1 (10/02) | Đã cam kết | 1.200.000 đ |
| | **Tổng** | | **27.840.000 đ** |

Trong đó: dự kiến 23.910.000 đ, đã cam kết 1.200.000 đ, phải trả 2.730.000 đ. Tuần cần chuẩn bị nhiều tiền nhất là tuần 01/02.

**Bước 4 – Không tính trùng** (theo dõi đơn vỏ nhôm 19.110.000 đ)

| Sự kiện | Dự kiến | Đã cam kết | Phải trả | Đã trả |
|---|---|---|---|---|
| Đề xuất được duyệt | 19.110.000 | 0 | 0 | 0 |
| Submit PO | 0 | 19.110.000 | 0 | 0 |
| Trả tạm ứng 30% | 0 | 13.377.000 | 0 | 5.733.000 |
| Hóa đơn 200 cái, đã trừ tạm ứng tương ứng | 0 | 7.497.000 | 5.880.000 | 5.733.000 |
| Hóa đơn phần còn lại | 0 | 0 | 13.377.000 | 5.733.000 |
| Trả hết | 0 | 0 | 0 | 19.110.000 |

Mỗi dòng luôn cộng đủ 19.110.000 đ. Ở quy mô cả kế hoạch, LED-MRP-00017 (455 đèn) cần khoảng **97.097.000 đ** vật tư theo giá hiện có, con số mà hệ thống hiện chưa hiển thị.

## 8. Các hướng tiếp cận

| Hướng | Ưu điểm | Nhược điểm |
|---|---|---|
| A. Chỉ cấu hình ERPNext | Ít việc nhất | Không nối MRP với NCC và tiền; so sánh vẫn theo đơn giá |
| **B. Một lớp hỗ trợ quyết định trên chứng từ native (đề xuất)** | Trả lời đủ 6 câu hỏi, ít đối tượng mới, giải thích được | Người mua vẫn tự tạo PO; cần thêm dữ liệu NCC |
| C. Phân hệ mua hàng riêng có bộ tối ưu | Tự động hóa cao | Trùng ERPNext, khó kiểm chứng, vượt phạm vi luận văn |

Hướng B dự kiến cần một trang, một loại bản ghi "Đề xuất mua" và trường lượng tối thiểu theo NCC. Thiết kế cụ thể chỉ chốt ở cổng duyệt thiết kế.

## 9. Quyết định cần chủ dự án phê duyệt

| # | Vấn đề | Đề xuất | Đánh đổi |
|---|---|---|---|
| 1 | Phạm vi | Ưu tiên 1 và 2 | Chỉ làm Ưu tiên 1 thì nhỏ hơn nhưng không trả lời được câu hỏi 6 |
| 2 | Mở rộng so với đề cương | Duyệt lịch thanh toán dự kiến, không làm kế toán | Luận văn cần ghi rõ đây là phần mở rộng |
| 3 | **Đường tạo PO khi Feature 003 còn khóa** | Đề xuất đã duyệt → báo giá → PO **không gắn Material Request**, chỉ trong phạm vi demo | MRP lần sau tính đúng hàng sắp về, nhưng quy trình hiện hành bắt đầu từ Material Request nên đây là thay đổi quy trình. Giữ Material Request tạo tay thì MRP sẽ loại PO đó |
| 4 | Lượng dư do làm tròn | Cho phép, hiển thị và yêu cầu người duyệt xác nhận | Tăng tồn kho và tiền chi |
| 5 | Quy tắc chọn NCC | Kịp ngày cần trước, rồi tổng tiền thấp nhất | Chưa xét chất lượng và lịch sử giao hàng |
| 6 | Ngày hóa đơn dự phóng và thuế | Ngày hóa đơn = ngày nhận hàng; chỉ tính thuế khi báo giá có thuế, nếu không thì ghi "chưa gồm thuế" | Ngày trả thực tế có thể lệch |
| 7 | Quyền | Purchasing Officer đọc phần nhu cầu cần mua; dùng vai trò Accounts native | Không tạo vai trò tài chính LED mới |
| 8 | Dữ liệu demo | Cho phép chuẩn bị NCC thứ hai, báo giá, điều khoản trên site cô lập **ở giai đoạn kiểm thử, cấp phép riêng** | Phải ghi rõ là dữ liệu giả lập |

## 10. Kịch bản nghiệm thu và giá trị đo được

1. Ví dụ mục 7 cho đúng lượng, ngày, tiền và gợi ý NCC A.
2. NCC đơn giá thấp nhưng giao trễ không được gợi ý, và có lý do.
3. Không NCC nào kịp: hiển thị lượng thiếu, không gợi ý.
4. Báo giá hết hạn, NCC bị giữ hoặc thiếu giá: bị loại, có thông báo.
5. Lượng tối thiểu và bội số tạo đúng lượng dư; người duyệt thấy lượng dư.
6. Chuỗi đề xuất → PO → tạm ứng → hóa đơn từng phần → trả hết luôn cộng đủ, không trùng.
7. PO tạo từ đề xuất được MRP lần sau tính đúng một lần.
8. Người không có quyền không xem được giá, hóa đơn và không duyệt được; người lập không tự duyệt.
9. Dùng trang không làm phát sinh bút toán kho hay sổ cái.
10. Feature 001–004 và luồng native vẫn chạy như cũ.

| Chỉ số | Hiện tại | Mục tiêu |
|---|---|---|
| Dòng chip 3030 phải xử lý (LED-MRP-00017) | 34 | 1–2 đợt đặt |
| Vật tư có giá trị mua dự kiến | 0/11 | 11/11, hoặc nêu rõ lý do thiếu giá |
| Đề xuất dưới lượng tối thiểu của NCC | Không kiểm soát theo NCC | 0 |
| Sai lệch tổng tiền giữa các trạng thái | Chưa đo được | 0 đ |
| Quyết định khác gợi ý có ghi lý do | Không có | 100% |

Các chỉ số này chứng minh hiệu quả trong môi trường mô phỏng, không chứng minh tiết kiệm thực tế tại doanh nghiệp.

## 11. Sau khi duyệt phạm vi

Phê duyệt báo cáo này **chỉ là duyệt phạm vi nghiệp vụ**, không phải cho phép lập trình. Việc tiếp theo chỉ gồm tài liệu:

1. Ghi nhận phê duyệt và lưu báo cáo vào `specs/005-procurement-cash-flow-planning/`, giữ nguyên hồ sơ Feature 001–004.
2. Viết đặc tả và làm rõ yêu cầu bằng Spec Kit, rồi **dừng ở cổng duyệt nghiệp vụ**.

Không tạo nhánh, commit, migrate hay đổi dữ liệu nếu chưa có cho phép riêng.

**Tệp dự kiến liên quan ở giai đoạn thiết kế**
- Tái sử dụng: `APP/adapters/material_planning.py:saved_rows`, `APP/engine/material_planning.py:purchase_rows`, `APP/services/mts_access.py:authorize_material_plan`, `ERP/controllers/accounts_controller.py:get_payment_term_details`.
- Thêm mới theo lớp hiện có: phép tính trong `APP/engine/`, đọc dữ liệu native trong `APP/adapters/`, phân quyền và duyệt trong `APP/services/`, trang và bản ghi trong `APP/led_planning/`.
- Cập nhật khi được duyệt: `docs/MM_PP_PLANNING.md`, `docs/ROLE_PERMISSIONS.md` và BPMN tích hợp.

## 12. Cách kiểm chứng

- **Đã làm:** đối chiếu mã nguồn tại mốc `486ae41c`; tính lại bằng script lượng thiếu, phương án NCC, số ngày chịu trễ và ngày đến hạn ở mục 7.
- **Chưa làm:** chưa chạy thử luồng mua hàng trên site; kết quả MR → RFQ → báo giá → PO → nhận hàng thành công là bằng chứng lịch sử trong `custom_apps/led_planning/docs/P0-06-native-baseline.md`.
- **Khi triển khai (cần cho phép riêng):** kiểm thử đơn vị cho lượng, ngày, gợi ý và trạng thái tiền; kiểm thử tích hợp và phân quyền trên site cô lập; chạy trọn ví dụ mục 7 qua giao diện; hồi quy Feature 001–004.
