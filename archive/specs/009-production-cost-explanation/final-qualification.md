# Hồ sơ kiểm định cuối – Feature 009

**Ngày**: 2026-12-20 · **Site**: `led-f009-demo.localhost`, dữ liệu tổng hợp · **Đơn vị tiền**: đồng
**Người nghiệm thu**: chủ dự án. Hồ sơ này chỉ đề xuất, chưa phải quyết định nghiệm thu.

## 1. Kết luận

- **Con số tổng của lô D đúng từ đầu**: +176.200 đồng. Cách trình bày cũ sai: bảng tổng hợp đặt hai cách chia chi phí cạnh nhau. Đã sửa.
- **Khoản 36.000 đồng có thật và truy được**. Đó là công đoạn *định mức* của module và bộ nguồn. Số *đã ghi* tương ứng là 37.200, không phải 36.000.
- **Lô B chưa đủ căn cứ để kết luận**. Màn hình giờ nói thẳng điều đó thay vì hiện một số âm dễ hiểu nhầm là tiết kiệm.
- **Hồi quy 006–008 đã chạy lại trên mã đã sửa**: 100/100. Site đã trở lại đúng trạng thái demo. Xem mục 9.

## 2. Trạng thái đầu và cuối

| | Đầu | Cuối |
|---|---|---|
| Nhánh, HEAD | `009-production-cost-explanation`, `8d665b5` | không đổi; thay đổi mới **chưa commit** |
| Unit Python | 577 đạt | 584 đạt |
| Unit giao diện (Node) | 70 đạt | 72 đạt |
| Kiểm tra site của 009 | 142 | 189 |
| Dữ liệu site 009 | trạng thái `demo` | không đổi |
| Release của Feature 003 | tắt | tắt |
| Checklist người duyệt | 10 mục trống | 10 mục trống |

## 3. Truy vết khoản 36.000 đồng

**Giả thuyết ban đầu**: 36.000 = 50 × 720 là công đoạn của module và bộ nguồn, đã nằm trong giá trị bán thành phẩm.
**Kết quả**: đúng với *định mức*. Với *số đã ghi*, khoản tương ứng là 37.200.

| Bán thành phẩm | Định mức cho 50 đèn | Đã ghi | Job Card | Dòng cộng chi phí |
|---|---|---|---|---|
| Module, `MFG-WO-2026-00004` | 50 × 0,45 phút × 48.000/giờ = 18.000 | 24 phút × 48.000/giờ = 19.200 | `PO-JOB00013` | `MAT-STE-2026-00039`, dòng chi phí cho công đoạn `qjcnu96jad` |
| Bộ nguồn, `MFG-WO-2026-00005` | 50 × 0,45 phút × 48.000/giờ = 18.000 | 22,5 phút × 48.000/giờ = 18.000 | `PO-JOB00014` | `MAT-STE-2026-00041`, dòng chi phí cho công đoạn `qjdshcfd8f` |
| **Cộng** | **36.000** | **37.200** | | |

**Vì sao bảng cũ lệch**: cột định mức tính mọi cấp, nên 36.000 nằm ở "công đoạn". Cột đã ghi tính một cấp, nên khoản này nằm ở "vật tư", trong giá trị module và bộ nguồn.

| | So hai cột cũ | Bỏ 36.000 khỏi công đoạn, đưa về vật tư | Đúng |
|---|---|---|---|
| Vật tư | +204.200 | − 36.000 | **+168.200** |
| Công đoạn | −28.000 | + 36.000 | **+8.000** |
| Tổng | +176.200 | 0 | **+176.200** |

## 4. Đối chiếu lô D

Work Order `MFG-WO-2026-00006`, 50 đèn 9W, BOM `BOM-LED-DOWNLIGHT-9W-001`, dùng BOM một cấp.

### 4.1. Hai góc nhìn, cùng một tổng

| Góc nhìn | Khoản | Định mức | Đã ghi | Chênh lệch |
|---|---|---|---|---|
| **1. Tại Work Order thành phẩm** | Vật tư và bán thành phẩm đã dùng | 10.706.000 | 10.874.200 | +168.200 |
| | Công đoạn của lệnh này | 78.750 | 86.750 | +8.000 |
| | **Tổng** | **10.784.750** | **10.960.950** | **+176.200** |
| **2. Qua mọi cấp** | Vật tư mua | 10.670.000 | 10.837.000 | +167.000 |
| | Công đoạn nằm trong bán thành phẩm | 36.000 | 37.200 | +1.200 |
| | Công đoạn của lệnh này | 78.750 | 86.750 | +8.000 |
| | **Tổng** | **10.784.750** | **10.960.950** | **+176.200** |

**Cầu nối**: vật tư mua + công đoạn trong bán thành phẩm = vật tư và bán thành phẩm đã dùng.
Định mức: 10.670.000 + 36.000 = 10.706.000. Đã ghi: 10.837.000 + 37.200 = 10.874.200. Khoản này được chuyển chỗ, không cộng thêm.

### 4.2. Theo từng vật tư

Chứng từ xuất: `MAT-STE-2026-00042`. Chứng từ dùng: `MAT-STE-2026-00043` (30 đèn) và `MAT-STE-2026-00044` (20 đèn).

| Vật tư | Dùng | Giá đã ghi | Giá trị | Định mức | Do giá | Do lượng |
|---|---|---|---|---|---|---|
| Module (dòng `qji7b0f899`) | 50 | 36.384 | 1.819.200 | 50 × 35.760 | +31.200 | 0 |
| Bộ nguồn (dòng `qjim8m2itu`) | 50 | 75.360 | 3.768.000 | 50 × 75.360 | 0 | 0 |
| Vỏ nhôm | 52 | 43.500 | 2.262.000 | 50 × 42.000 | +78.000 | +84.000 |
| Tản nhiệt | 50 | 38.000 | 1.900.000 | 50 × 38.000 | 0 | 0 |
| Tấm tán quang | 50 | 11.500 | 575.000 | 50 × 12.000 | −25.000 | 0 |
| Dây silicone | 50 | 5.000 | 250.000 | 50 × 5.000 | 0 | 0 |
| Thùng | 50 | 6.000 | 300.000 | 50 × 6.000 | 0 | 0 |
| **Tổng** | | | **10.874.200** | **10.706.000** | **+84.200** | **+84.000** |

- **Do giá** = (giá đã ghi − giá định mức) × lượng dùng. **Do lượng** = (lượng dùng − lượng định mức) × giá định mức.
- Hai vỏ dùng thêm cũng mua đắt hơn 1.500. Phần 2 × 1.500 = 3.000 chỉ tính một lần, trong "do giá".
- 31.200 của module gồm 30.000 do chip (300 × 100) và 1.200 do lắp module lâu hơn.

### 4.3. Theo công đoạn

| Công đoạn | Job Card | Phút đã ghi | Phút định mức | Đơn giá giờ | Đã ghi | Định mức | Chênh lệch |
|---|---|---|---|---|---|---|---|
| Lắp ráp | `PO-JOB00015`, `00018` | 30 | 25 | 60.000 | 30.000 | 25.000 | +5.000 |
| Kiểm tra điện | `PO-JOB00016`, `00019` | 40 | 37,5 | 72.000 | 48.000 | 45.000 | +3.000 |
| Đóng gói | `PO-JOB00017`, `00020` | 12,5 | 12,5 | 42.000 | 8.750 | 8.750 | 0 |
| **Tổng** | | **82,5** | **75** | | **86.750** | **78.750** | **+8.000** |

### 4.4. Theo chứng từ nhập thành phẩm

| Chứng từ | Dòng thành phẩm | Đèn | Vật tư | Công đoạn | Giá trị trong sổ kho | Một đèn |
|---|---|---|---|---|---|---|
| `MAT-STE-2026-00043` | `qjk6s7na95` | 30 | 6.472.320 | 52.050 | 6.524.370 | 217.479 |
| `MAT-STE-2026-00044` | `qjmhk1o8sd` | 20 | 4.401.880 | 34.700 | 4.436.580 | 221.829 |
| **Tổng** | | **50** | **10.874.200** | **86.750** | **10.960.950** | **219.219** |

### 4.5. Nguồn của module và bộ nguồn

| | Module | Bộ nguồn |
|---|---|---|
| Work Order | `MFG-WO-2026-00004` | `MFG-WO-2026-00005` |
| Xuất vật tư | `MAT-STE-2026-00038` | `MAT-STE-2026-00040` |
| Nhập bán thành phẩm, dòng | `MAT-STE-2026-00039`, `qjf7o7vu3r` | `MAT-STE-2026-00041`, `qjg8loo75v` |
| Vật tư + công đoạn | 1.800.000 + 19.200 | 3.750.000 + 18.000 |
| Giá trị | 1.819.200 = 50 × 36.384 | 3.768.000 = 50 × 75.360 |
| Dòng xuất dùng cho đèn | `qjkjsqb1vk`, `qjmc6hbag9` | `qjkln85u72`, `qjmje1rsn0` |

Mua vật tư: `MAT-MR-2026-00076` → `PUR-ORD-2026-00053` → `MAT-PRE-2026-00018`.
**Chưa giải thích được: 0.** Số này là kết quả của phép trừ, không bị ép. Một unit test đưa vào khoản lạ và khoản đó hiện ra.

## 5. Vì sao đèn 9W và 12W cùng định mức 215.695

**Kết luận**: do dữ liệu demo. Không phải lỗi chọn BOM hay bản định mức. Dữ liệu được giữ nguyên.

| | LED Downlight 9W | LED Downlight 12W |
|---|---|---|
| Item | `LED-DOWNLIGHT-9W` | `LED-DOWNLIGHT-12W` |
| BOM | `BOM-LED-DOWNLIGHT-9W-001` | `BOM-LED-DOWNLIGHT-12W-001` |
| Work Order dùng đúng BOM đó | `MFG-WO-2026-00006`: có | `MFG-WO-2026-00003`: có |
| Số lượng BOM, đơn vị kho | 1 Nos | 1 Nos |
| Bản định mức | `LED-SCB-00002`, v1, lô 50 | `LED-SCB-00001`, v1, lô 320 |
| Lập, duyệt | Master Data lập, Production Manager duyệt, 2026-12-20 21:20 | như bên trái |
| Nguồn giá | BOM native, bảng giá Standard Buying | như bên trái |
| Module LED, 1 cái | 35.760 | 35.760 |
| Bộ nguồn, 1 cái | 75.360 | 75.360 |
| Vỏ, tản nhiệt, tấm tán quang, dây, thùng | 42.000 + 38.000 + 12.000 + 5.000 + 6.000 | như bên trái |
| Lắp ráp, kiểm tra điện, đóng gói | 0,5 / 0,75 / 0,25 phút | như bên trái |
| Đơn giá giờ | 60.000 / 72.000 / 42.000 | như bên trái |
| **Định mức một đèn** | **214.120 + 1.575 = 215.695** | **215.695** |

- Hai BOM có cùng 7 dòng vật tư, gồm cùng loại module 6 chip. Đèn 12W thật thường cần module hoặc bộ nguồn khác.
- Không chọn nhầm được: dùng bản định mức 9W cho lệnh 12W bị từ chối (kiểm tra site).
- Khi BOM khác nhau thì định mức khác nhau: thêm 2 chip làm định mức tăng 4.800 (unit test).

## 6. Lô B: 100 trên 320 đèn 12W

| Câu hỏi | Kết quả | Nguồn | Độ tin cậy |
|---|---|---|---|
| 7.271,88 là gì? | 727.187,5 ÷ **100 đèn đạt đã nhập** | `MAT-STE-2026-00037` | Đã ghi trong sổ kho, nhưng không phản ánh giá thật |
| Gồm gì? | Vật tư 7 loại × 100 × 1.000 = 700.000. Công đoạn 87.000 × 100/320 = 27.187,5 | Sổ kho; `PO-JOB00010`–`00012` | Đã ghi; công đoạn là ước tính theo giờ |
| Đã xuất cho lệnh? | 14.080.000: 6 loại × 320 × 1.000 và tản nhiệt 320 × 38.000 | `MAT-STE-2026-00036` | Đã ghi |
| Còn lại? | Mỗi loại 320 − 100 = 220 | Sổ kho | Đã ghi về số lượng |
| 9.739.812,5 là gì? | Vật tư 220 × (38.000 + 6 × 1.000) = 9.680.000, cộng công đoạn 59.812,5 | Lượng còn lại × giá đã xuất | **Ước tính** |
| Theo sổ kho: đã xuất − đã dùng? | 13.380.000 | Sổ kho | Đã ghi, chưa phải giá thành cuối |
| Vì sao hai số lệch 3.700.000? | 100 tản nhiệt × (38.000 − 1.000). ERPNext lấy hàng cũ giá 1.000 trước | FIFO của kho dùng chung | Truy được |

- **Kho dùng chung**: "Demo WIP - LMD" đang có 14.220.000, gồm cả hàng của `MFG-WO-2026-00001`. ERPNext không cho biết cái nào thuộc lệnh nào. Màn hình không gán toàn bộ cho lô B và ghi rõ điều này.
- **Giá tượng trưng**: tồn đầu kỳ ghi 1.000 đồng mỗi đơn vị. Vì vậy 7.271,88 thấp. Đây không phải tiết kiệm.
- **Bán thành phẩm của lô B** lấy từ tồn đầu kỳ. Không chứng từ nào cho biết lệnh làm ra, nên công đoạn bên trong hiện "Chưa đủ dữ liệu", không hiện 0.
- **Bản định mức** của lô B có hiệu lực sau ngày bắt đầu lệnh một ngày. Màn hình có ghi chú.

## 7. Lỗi đã phát hiện và sửa

| # | Lỗi | Nguyên nhân gốc | Sửa | Test |
|---|---|---|---|---|
| 1 | Bảng tổng hợp (+204.200 / −28.000) mâu thuẫn bảng nguyên nhân (+168.200 / +8.000) | Định mức tính mọi cấp, số đã ghi tính một cấp | Bảng tổng hợp tính cùng cấp với bảng nguyên nhân | `test_the_summary_and_the_reasons_use_one_basis` |
| 2 | Không thấy công đoạn nằm trong bán thành phẩm | Chưa truy ngược bán thành phẩm về lệnh làm ra | Bảng thứ hai "nhìn qua mọi cấp". Không truy được thì báo thiếu | `test_work_inside_…`, `test_untraced_work_…`; site `limits` |
| 3 | Lô B được gợi ý là dùng bán thành phẩm của `MFG-WO-2026-00004` và `00005`, hai lệnh chạy **sau** lô B | Lấy lệnh làm gần nhất, không theo sổ kho | Chỉ nêu lệnh khi sổ kho chứng minh | site `reconcile` |
| 4 | Ô chênh lệch của lô B hiện −208.423,13, dễ đọc là tiết kiệm | Không có điều kiện "đủ để kết luận" | Hiện "Chưa kết luận" kèm cảnh báo | `test_only_a_finished_batch_…` |
| 5 | Giá trị dở dang của lô B không nói rõ kho dùng chung | Chỉ báo khi giá đã bị ảnh hưởng | Cảnh báo kho chung; hiện cả 9.739.812,5 và 13.380.000 | `test_stock_in_a_shared_store_…` |

Trước khi sửa, 6 test mới báo lỗi và mâu thuẫn trên dashboard được tái hiện (`before-fix-*` trong [gói bằng chứng](qualification/README.md)).
Không chứng từ nào bị sửa hay tạo thêm để khớp số. Không có DocType, workflow hay quyền mới.

**Tệp đã đổi** (tiền tố `custom_apps/led_planning/led_planning/`):

| Nhóm | Tệp |
|---|---|
| Mã | `engine/production_cost.py`, `adapters/cost_sources.py`, `adapters/production_cost.py`, `led_planning/page/production_cost/production_cost.js`, `translations/vi.csv` |
| Kiểm thử | `tests/test_production_cost.py`, `tests/test_production_cost_ui.js`, `tests/feature009_site_suite.py`, `tests/feature009_site_phases.py`, và `browser/browser-replay.py` trong thư mục này |
| Tài liệu | `spec.md`, `plan.md`, `tasks.md`, `traceability.md`, `evidence.md`, `report-vi.md`, `demo-script.md`, hồ sơ này, `qualification/`; `docs/ROLE_PERMISSIONS.md`; `SESSION_HANDOFF.md` và `CURRENT_STATE.md` trong `docs/project-context/` |

BPMN không đổi: không thấy sai lệch trực tiếp với Feature 009.

## 8. Kết quả kiểm thử

| Bộ kiểm | Đạt | Lỗi | Bỏ qua | Loại bằng chứng |
|---|---|---|---|---|
| Unit Python toàn app (30 test trong tệp của 009) | 584 | 0 | 0 | **Mới** |
| Unit giao diện toàn app | 72 | 0 | 0 | **Mới** |
| Site `reconcile`: đối chiếu chứng từ | 62 | 0 | 0 | **Mới** |
| Site `rights`: phân quyền | 60 | 0 | 0 | **Mới** |
| Site `history`: lịch sử định mức | 18 | 0 | 0 | **Mới** |
| Site `boundaries`: ca biên | 24 | 0 | 0 | **Mới** |
| Site `limits`: hao hụt, Disassemble, hàng trộn nguồn | 15 | 0 | 0 | **Mới** |
| Site `reading`: chỉ đọc và thời gian | 10 | 0 | 0 | **Mới** |
| Trình duyệt | 19 bước | 0 | 0 | **Mới** |
| Trình duyệt theo kịch bản demo | 7 cảnh | 0 | 0 | **Mới** |
| Site 006–008 | 100 | 0 | 0 | **Mới** |
| Cài đặt và tạo dữ liệu 009 | 7 | 0 | 0 | **Dùng lại**; không đổi cấu trúc dữ liệu |
| Hành trình 001–005 trên site 009 | – | – | – | **Loại trừ**: cần bật release của Feature 003 |

Các pha có ghi chứng từ (năm pha đầu trên site) chạy trong một giao dịch rồi hoàn tác hết. Checksum của 775 bảng giống nhau trước và sau mỗi pha. Riêng bộ 006–008 cần phục hồi site, theo cho phép ở mục 9.

**Ca biên mới xác minh bằng chứng từ native rồi hoàn tác**:

- **Hao hụt**: lệnh 10 đèn, đạt 9, mất 1. Vật tư của đèn mất tách khỏi lượng dùng thông thường.
- **Disassemble**: sau khi tháo rời, màn hình nêu tên và không đưa ra chênh lệch.
- **Module từ hai lệnh có công đoạn khác nhau trong một kho**: không đoán lệnh làm ra; tổng vẫn giải thích đủ.

## 9. Hồi quy 006–008 trên mã đã sửa

Chủ dự án cho phép phục hồi database của riêng site 009 ngày 2026-12-20. Kết quả trên đúng mã hiện tại:

| Pha | Đạt | Lỗi |
|---|---|---|
| `journey` | 36 | 0 |
| `rights` | 30 | 0 |
| `concurrency` | 12 | 0 |
| `boundaries` | 16 | 0 |
| `rules` | 6 | 0 |
| **Tổng** | **100** | **0** |

Danh sách phép thử giống hệt lượt đầu. Trạng thái demo đã phục hồi và giống bản sao lưu từng byte. Chi tiết: [đối chiếu phục hồi](qualification/regression-006-008/restore-check.md).

## 10. Phân quyền

| | Kết quả |
|---|---|
| Xem được | Production Manager, Auditor, Manufacturing Manager, System Manager |
| Bị từ chối ở máy chủ | Planner, Purchasing, Warehouse, Shop Floor, Sales, Demand Planner, Master Data Manager, khách |
| Sai Company, Warehouse hoặc Work Order theo User Permission | Từ chối toàn bộ, không trả số nào |
| Thông báo lỗi | Giống nhau cho lệnh có thật, không có thật và tên sai; không lộ số hay tên |
| Tám đường khác: API bản định mức, API đọc chung, danh sách, form, báo cáo, trang | Không lộ giá của Feature 009 |
| Người có hai vai trò | Xem được nhờ vai trò được phép. Thu hồi vai trò đó thì bị từ chối ngay ở yêu cầu sau |
| Lệnh làm bán thành phẩm không được đọc | Ẩn tên lệnh và phần công đoạn bên trong |
| Biểu đồ | Trang không có biểu đồ |

**Planner vẫn thấy được một số giá trong ERPNext.** Đây là quyền native có từ trước và không bị đổi:

- Planner, Warehouse và Shop Floor đọc được BOM (có tổng 215.695) và Stock Entry (có giá trị 6.524.370 của 30 đèn).
- Purchasing đọc được BOM, bảng giá, đơn mua và phiếu nhận.

Feature 009 chỉ bảo vệ phần giải thích của nó. Phạm vi vai trò này là đề xuất cho buổi trình diễn, chưa phải phê duyệt quyền vận hành.

## 11. Chỉ đọc và thời gian

- Xem dashboard không đổi dòng nào ở chứng từ, Bin, Stock Ledger, General Ledger hay bản định mức. Mọi endpoint của trang chỉ nhận GET.
- Khi trang đang đọc, kết nối khác khóa ghi được mọi dòng. Khi kết nối khác đang ghi, trang trả lời trong 0,19 giây.
- Thời gian máy chủ, trung vị: lô B 12,1 ms, lô D 13,5 ms; lâu nhất 19,7 ms. Mở từ Production Control: 0,18 giây.
- Trình duyệt theo kịch bản demo: 7 cảnh, hệ thống mất **4,71 giây** tổng cộng. Đây là lượt do agent chạy, không có lời thoại. **Chưa có người diễn tập.**

**Sau khi kiểm**: máy chủ web đã dừng (cổng 18509 không trả lời). Không còn kết nối nào khác vào cơ sở dữ liệu của site. Khóa ghi lấy được ngay trên mọi dòng của Work Order, Stock Entry, Job Card, Stock Ledger, Bin, BOM và bản định mức. Cấu hình được bảo vệ không đổi. Redis thử nghiệm ở cổng 16509 chạy từ phiên trước và được để lại cho buổi trình diễn.

## 12. Giới hạn còn lại

- Chưa phải giá thành thực tế đầy đủ. Thiếu: tách nhân công và khấu hao, chi phí sản xuất chung, bảng lương.
- Chi phí lưu kho sau sản xuất và bán hàng không thuộc giá thành sản xuất. Màn hình liệt kê riêng, không cộng.
- Kho sản xuất dùng chung: giá trị dở dang theo lệnh chỉ là ước tính.
- Công đoạn trong bán thành phẩm chỉ hiện khi sổ kho chứng minh được, với tối đa 50 lần nhập trong một kho.
- Phụ phẩm và vật tư thay thế: mới có unit test, chưa có chứng từ native trên site.
- Dữ liệu tổng hợp, quy mô nhỏ, một người dùng. Chưa thử tải.
- Khi Production Manager mở Stock Entry, ERPNext hiện thông báo "Không được phép đối với Cài đặt tồn kho". Đây là hành vi native. Bấm đóng rồi xem tiếp; không cấp thêm quyền.

## 13. Đề xuất cho 10 mục checklist

Agent không đánh dấu [checklist của người duyệt](checklists/reviewer.md).

| Mã | Nội dung cần nghiệm thu | Bằng chứng | Kết quả kiểm chứng | Hạn chế | Đề xuất |
|---|---|---|---|---|---|
| CHK001 | Bốn câu hỏi quản lý trả lời trên một màn hình | [Ảnh tổng quan](qualification/browser/screenshots/demo-02.png), [chênh lệch](qualification/browser/screenshots/demo-04.png) | Định mức, số đã ghi, lý do lệch, phần chưa chắc đều có | Chi tiết nằm trong bốn tab | Đạt |
| CHK002 | Chọn bản định mức theo ngày bắt đầu lệnh | Site `history` 18, `reconcile` | Đúng quy tắc; sai BOM bị từ chối; lô B được ghi chú | Có đúng ý nhà máy không là quyết định nghiệp vụ | Đạt có điều kiện: chủ dự án xác nhận quy tắc |
| CHK003 | So với giá trị ERPNext đã ghi, phân bổ nằm ngoài tổng | Mục 4; unit `overhead_stays_outside…` | Hai góc nhìn cùng tổng; không cộng trùng | Chưa có chi phí sản xuất chung | Đạt |
| CHK004 | Ảnh hưởng của kho dùng chung dễ hiểu | Mục 6; [ảnh lô B](qualification/browser/screenshots/demo-07.png) | Tách riêng −3.700.000, có cảnh báo và hai số để so | Chưa hỏi người không chuyên | Đạt có điều kiện: một người không chuyên đọc thử |
| CHK005 | Danh sách "chưa đủ dữ liệu" đủ và đúng | [Ảnh lô B](qualification/browser/screenshots/demo-07.png); unit `missing_data_is_never_zero` | 7 dòng cho lô B, 2 dòng cho lô D; không dùng 0 thay số thiếu | Chỉ phát hiện loại thiếu đã lường trước | Đạt |
| CHK006 | Danh sách vai trò được xem | Mục 10; site `rights` 60 | Máy chủ chặn đúng | Planner vẫn thấy giá native | Đạt có điều kiện: chỉ cho trình diễn |
| CHK007 | Hai người cho một bản định mức | Site `rights`, `history` | Người lập không duyệt được | Nhà máy nhỏ có thể thấy nặng | Đạt |
| CHK008 | Thuật ngữ tiếng Việt | Ảnh trong `qualification/` | Nhãn mới phân biệt các khoản; nhất quán với báo cáo | Chưa có kế toán xem | Đạt có điều kiện: kế toán xem nhãn |
| CHK009 | Báo cáo tách phần native, phân tích, giả định | [report-vi.md](report-vi.md) mục 6 và 7 | Có bảng riêng cho từng phần | – | Đạt |
| CHK010 | Demo chạy trong thời gian cho phép | [demo-script.md](demo-script.md) | Hệ thống mất 4,71 giây; lời thoại được ước tính | Chưa có người diễn tập | Đạt có điều kiện: diễn tập và ghi thời gian |

## 14. Khuyến nghị nghiệm thu

| Điều kiện của yêu cầu | Kết quả |
|---|---|
| Chênh lệch giải thích đúng theo chứng từ | Đạt |
| Bảng tổng hợp và bảng nguyên nhân không mâu thuẫn | Đạt |
| Định mức hai sản phẩm đã xác minh | Đạt |
| Hàng đang làm không bị gán sai | Đạt |
| Không có lỗi phân quyền nghiêm trọng | Đạt |
| Xem dashboard không đổi dữ liệu native | Đạt |
| Hồi quy liên quan đạt | Đạt: unit, site 009 và site 006–008 |
| Báo cáo và demo đúng với hành vi đã kiểm chứng | Đạt |

**Khuyến nghị**: đủ điều kiện để chủ dự án xem xét nghiệm thu cho **trình diễn và nghiên cứu**, kèm các điều kiện ở mục 13. Không khuyến nghị dùng cho vận hành.
