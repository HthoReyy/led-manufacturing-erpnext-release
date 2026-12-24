# Bằng chứng tích hợp Features 001–009

**Ngày**: 2026-12-21 giờ Việt Nam (2026-12-20 UTC) · **Site**: `led-int009-demo.localhost`, cô lập, dữ liệu tổng hợp
**Trạng thái**: chờ chủ dự án nghiệm thu. Không phải chấp thuận vận hành.
**Mã sản phẩm**: đúng `a7052da`. Lượt này chỉ thêm script dựng site, bộ chạy kiểm thử và tài liệu; không sửa mã sản phẩm.

## 1. Kết quả

Đơn vị là số kiểm tra. Không có kiểm tra nào hỏng trong lượt cuối và không có kiểm tra nào bị bỏ qua.

| Chạy lại trên mã này | Đạt | Hỏng |
|---|---:|---:|
| Test Python không cần site | 584 | 0 |
| Test giao diện (Node) | 72 | 0 |
| Cài đặt bằng `migrate` trên site có dữ liệu cũ; không bản ghi nghiệp vụ nào đổi | 4 | 0 |
| Chứng nhận phát hành Feature 003 / bật / tắt | 24 / 5 / 1 | 0 |
| Dữ liệu đổi giữa lúc duyệt mua | 3 | 0 |
| Hành trình 001–008 qua service và API native, có thử từ chối | 72 | 0 |
| **Hành trình 001–008 liền mạch trên trình duyệt**, một site | 45 bước | 0 |
| Đối chiếu ngay sau hành trình trình duyệt | 6 | 0 |
| Chuỗi danh tính từ dự báo đến giá thành (`chain`) | 8 | 0 |
| Bin, sổ kho, sổ cái của cả hành trình (`native`), trước và sau 009 | 6 | 0 |
| Hoàn tất lệnh B rồi tính giá (`finish`) | 9 | 0 |
| 009: đối chiếu / quyền / lịch sử / biên / giới hạn / đọc | 62 / 60 / 18 / 24 / 15 / 10 | 0 |
| 009 trên trình duyệt: kiểm tra / kịch bản | 19 bước / 7 cảnh | 0 |
| Hồi quy 006–008: hành trình / quyền / đồng thời / biên / loại vấn đề | 36 / 30 / 12 / 16 / 6 | 0 |

Kết quả gốc: [results](results/), [trình duyệt](browser/integrated-browser-journey.json), [giá thành trên trình duyệt](browser/cost-journey.json).

**Kế thừa, không chạy lại**

| Phần | Vì sao | Bằng chứng cũ |
|---|---|---|
| Bộ kiểm thử gắn với site của 003, 004, 005 | Các site đó được bảo vệ. Hành trình trên chạy qua mã 003–005 hiện tại | Hồ sơ của từng Feature |
| So 140 yêu cầu đọc của 003–005 giữa hai bản mã | Ngoài phần thêm cho 009, mã không đổi từ `229b0f7` | [001–008](../integration-001-008/evidence.md) |
| EXP-01, 02, 03 | Dữ liệu nghiên cứu đóng băng; `research_data` không đổi so với `main` | Báo cáo gốc |
| Đo tải của 006–008 (`measure`) | Mã tính không đổi | [006–008](../integration-006-008/evidence.md) |

## 2. Chuỗi chứng từ

| Chặng | Chứng từ | Vai trò |
|---|---|---|
| Dự báo → kế hoạch | `LED-FC-00134` → `LED-MRP-00135`: 770 tản nhiệt, 6 dòng | Planner |
| Đề xuất, duyệt | `LED-PP-00096` | Purchasing lập, Manager duyệt |
| Phát hành 003 → yêu cầu mua | `MAT-MR-2026-00070` đến `00075` | Manager chọn và duyệt, Planner tạo |
| Đơn mua → nhận | `PUR-ORD-2026-00052` → `MAT-PRE-2026-00016` (500), `00017` (270) | Purchasing, Warehouse |
| Sales Order → kế hoạch sản xuất → lệnh | `SAL-ORD-2026-01070`, `01071` → `MFG-PP-2026-00001` → A `MFG-WO-2026-00002` (400), B `00003` (320) | Planner, Manager |
| Chuyển vật tư, nhập thành phẩm B | `MAT-STE-2026-00036`, `00037` (100/320) | Warehouse |
| Theo dõi | 006 trạng thái vật tư; 007 `LED-RP-00001`; 008 ba vấn đề mở rồi tự đóng | Planner, Manager |
| Giá thành | 009 của lệnh B; lô so sánh D `MFG-WO-2026-00006` | Manager |

**Liên kết thật và liên kết suy ra**

- Thật, lưu trong chứng từ: dự báo → kế hoạch → yêu cầu mua → đơn mua → phiếu nhận; Sales Order → Production Plan → Work Order → Job Card, Stock Entry → sổ kho.
- Suy ra: lệnh B và kế hoạch mua gặp nhau ở **Sales Order**. Nút Planning Origin đi theo danh tính đã lưu này.
- **Không có**: liên kết trực tiếp từ dự báo sang Work Order, và từ phiếu nhận sang Work Order. `chain` kiểm tra rằng lệnh B và các phiếu kho của nó không ghi tên dự báo, kế hoạch hay phiếu nhận nào. Tồn kho là chung.

## 3. Đối chiếu số liệu

| Phép đối chiếu | Kết quả |
|---|---|
| Yêu cầu = đặt = nhận | 770 = 770 = 770 |
| Tiền đơn mua = tiền phiếu nhận = giá trị sổ kho = sổ cái | 29.260.000 (770 × 38.000, chưa VAT) |
| Tồn tản nhiệt: Bin = sổ kho = nhận − chuyển cho B | 450 = 450 = 770 − 320 |
| 43 Bin của sáu kho demo so với tổng dòng sổ kho | Khớp cả lượng và giá trị; không kho nào âm |
| Phiếu sản xuất: sổ cái so với sổ kho | Khớp; bút toán cân |
| Dashboard 009, lệnh B so với sổ kho | 727.187,5 cho 100 đèn; còn 13.380.000 trong kho sản xuất |
| Dashboard 009, lô D so với sổ kho | 10.960.950; định mức 10.784.750; chênh +176.200; chưa giải thích 0 |

**Lệnh B khi hoàn tất** (chạy thử rồi hoàn tác, 775 bảng không đổi): 320/320, trạng thái Completed, dùng đúng 320 tản nhiệt. Giá trị ghi sổ 9.727.000 khớp sổ kho,
chưa giải thích 0, nhưng dashboard vẫn báo **chưa kết luận**: bán thành phẩm lấy từ tồn đầu kỳ giá tượng trưng 1.000 và kho sản xuất dùng chung. Đó là câu trả lời đúng.

## 4. Nhánh từ chối đã thử trên mã này

| Tình huống | Kết quả |
|---|---|
| Nhập kho sau khi gửi duyệt đề xuất mua; duyệt từ màn hình cũ | Từ chối; đề xuất vẫn chờ, không có MR hay PO |
| Nhập kho giữa lúc duyệt dòng và phát hành | Từ chối, không tạo gì |
| Gửi lại đúng yêu cầu tạo MR; duyệt 007 hai lần | Trả về cùng chứng từ; một quyết định |
| Thiếu quyền ở 003, 005, 007, 008, 009; sai Company; bị giới hạn kho | Từ chối ở máy chủ |
| Lỗi ở lần ghi cuối của phát hành | Không còn chứng từ sót |
| Phiếu kho gửi trong lúc phát hành | Chờ tới khi phát hành commit |
| Job Card chưa submit hoặc thiếu giờ; chưa có thành phẩm; phiếu bị huỷ; đang chờ tính lại giá | 009 nêu tên phần thiếu, không hiện số 0 |
| WIP chưa kết luận (lệnh B) | 009 không đưa ra kết luận rẻ hay đắt |
| Phát hành: sai mã băm nguồn, runtime, danh mục; hồ sơ của site khác | Vẫn tắt |
| Sau hành trình | Phát hành tắt: cấu hình `false`, không còn hồ sơ; chính máy chủ web trả lời là tắt |

## 5. Thời gian

Một người dùng, một lần chạy, máy phát triển 10 nhân. Không phải kiểm định tải.

| Thao tác | Service (giây) | Giữ khoá (giây) | Trình duyệt (giây) |
|---|---:|---:|---:|
| Tính kế hoạch vật tư | 4,1 | 0 | 4,1 |
| Lưu kế hoạch | 6,5 | 0 | 8,8 |
| Bàn giao cho mua hàng | 5,2 | 0 | 5,3 |
| Duyệt đề xuất mua | 11,7 | 6,4 | 12,1 |
| Chọn kế hoạch phát hành | 10,0 | 7,0 | 18,8 |
| Duyệt 6 dòng | 9,4 | 6,6 | 11,6 |
| Tạo 6 yêu cầu mua | 11,1 | 6,9 | 13,6 |
| Duyệt phương án 007 | – | 0,4 | 0,5 |
| Mở giá thành một lệnh (009), trung vị 20 lần | 0,015 | 0 | 0,2 |

**Giới hạn nghiên cứu**: khi duyệt mua hoặc phát hành, hệ thống khoá khoảng 27.000 dòng nguồn trong 6–7 giây, và người lưu chứng từ liên quan ở **mọi Company** phải chờ.
Không khoá nào bị bỏ. Máy chủ web đang chạy nhận ra việc tắt phát hành sau khoảng 63 giây; khởi động lại để tắt ngay. Chưa sẵn sàng vận hành thật.

## 6. Việc tìm thấy khi ghép

| Việc | Xử lý |
|---|---|
| CSS đã build không nằm trong Git, bảng tài nguyên của Bench còn trỏ bản cũ. Các trang mới vẫn chạy nhưng mất bố cục | Không phải lỗi mã. Script dựng site tự dùng CSS của đúng mã nguồn; [runbook](../../docs/project-context/DEVELOPMENT_RUNBOOK.md) ghi bước `bench build`. Đã chạy lại toàn bộ phần trình duyệt |
| Bước con của bộ chạy cũ còn trỏ về site 006 | Chốt an toàn của bộ chạy từ chối, không ghi gì. Đã nối lại và chạy lại từ đầu |
| Phép thử "dữ liệu đổi" không chạy được trong giao dịch thử, vì bước duyệt đọc qua kết nối riêng | Lượt đầu để lại dữ liệu; đã phục hồi ảnh lưu, chứng nhận lại từ đầu, rồi chạy phép thử bằng cách ghi thật và phục hồi |

Không tìm thấy lỗi tích hợp nào trong mã sản phẩm cần sửa.

## 7. Site và khả năng phục hồi

- Dựng mới bằng [script](../../scripts/integrated_isolated/provision.py) từ ảnh lưu danh mục của site 006, chỉ đọc. Tài khoản CSDL riêng: 31/31 cơ sở dữ liệu khác từ chối nó.
- Trước khi ghi chứng từ: sao lưu, phục hồi, so mã kiểm của 772 bảng, giống hệt. Sau lượt cuối: ảnh lưu `demo` phục hồi giống hệt từng byte.
- 28/28 tệp cấu hình được bảo vệ không đổi, gồm `lmd.localhost`, site 006 và site 009. App của Bench chính vẫn trỏ về worktree `main`.
- Sau khi xong: web đã tắt, 0 kết nối còn lại, không bảng nào bị khoá.

## 8. Trạng thái từng Feature

| Feature | Trên `main` | Nghiệm thu | Ô reviewer còn trống |
|---|---|---|---:|
| 001 Đánh giá dự báo | Có | Đã nghiệm thu 2026-12-05 | 36 |
| 002 Dashboard kế hoạch | Có | Đã nghiệm thu, theo [nhật ký quyết định](../../docs/project-context/DECISION_LOG.md) | 28 |
| 003 Toàn vẹn kế hoạch, phát hành | Chưa | Kỹ thuật; hạn chế triển khai và bật phát hành | 32 |
| 004 Dự báo thông minh | Chưa | Trình diễn và nghiên cứu | 0 |
| 005 Mua hàng và thanh toán | Chưa | Trình diễn và nghiên cứu | 32 |
| 006–008 Theo dõi sản xuất | Chưa | Trình diễn và nghiên cứu | 13 |
| 009 Giá thành | Chưa | Trình diễn và nghiên cứu; quyền xem giá chỉ cho site demo | 10 |
| Hành trình 001–008 và 001–009 | Chưa | **Chưa nghiệm thu** | – |

Tất cả nằm trong cùng một app `led_planning` và nay đã chạy cùng nhau trên một site.

## 9. Chưa kiểm tra

- Người thật thao tác. Mọi cú bấm do Chromium tự động thực hiện; vài trường được điền qua mô hình của form, như đã nêu ở [001–008](../integration-001-008/evidence.md).
- Tải nhiều người dùng, dữ liệu lớn, nhiều Company, trình duyệt khác. Hóa đơn và thanh toán không nằm trong hành trình.
- `migrate` trên `lmd.localhost` hoặc bản sao của nó.
- Một lệnh vừa xuất phát từ dự báo vừa có giá thành kết luận được: dữ liệu mẫu hiện không có.

Console có hai thông báo đã biết, đến từ Frappe khi rời trang nhanh và từ form Purchase Order native. Chúng không chặn thao tác.
