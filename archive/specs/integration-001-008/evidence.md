# Bằng chứng hành trình tích hợp Features 001–008

**Ngày**: 2026-12-20 · **Site**: `led-f006-demo.localhost` (cô lập, dữ liệu tổng hợp) · **Trạng thái**: chờ chủ dự án nghiệm thu
**Mã nguồn**: nhánh `006-production-execution-journey`, từ `25961ba` cộng các thay đổi của checkpoint này

## 1. Kết quả

| Kiểm tra | Đạt | Hỏng | Bỏ qua |
|---|---:|---:|---:|
| Test Python không cần site | 554 | 0 | 0 |
| Test giao diện (Node) | 61 | 0 | 0 |
| Chứng nhận phát hành Feature 003 trên nguồn cuối | 24 | 0 | 0 |
| **Hành trình liền mạch trên trình duyệt**, một site, từ dự báo đến đối chiếu | 45 bước | 0 | 0 |
| Cùng hành trình qua service và API native, có thử từ chối | 72 | 0 | 0 |
| Hồi quy 006–008 ở lớp dịch vụ: hành trình / quyền / đồng thời / biên / loại vấn đề | 36 / 30 / 12 / 16 / 6 | 0 | 0 |
| Hồi quy 006–008 trên trình duyệt: hành trình đã nghiệm thu / nút phụ | 26 / 10 bước | 0 | 0 |
| So câu trả lời đọc của Features 003–005 giữa mã Feature 005 và mã này, cùng dữ liệu | 140 yêu cầu, 0 khác biệt | 0 | 0 |
| So phép tính kế hoạch vật tư và MTS mới giữa hai bản mã, trên trạng thái cuối hành trình | 12 yêu cầu, 0 khác biệt | 0 | 0 |
| Diễn tập đúng các lệnh chuẩn bị trong kịch bản, rồi chạy hành trình theo ba đoạn (14 / 5 / 26 bước); `pickup` tìm đúng mọi chứng từ ở hai lần bàn giao | 45 bước | 0 | 0 |

Chứng nhận, hành trình trình duyệt và hành trình API chạy trên **cùng một nguồn**; `enable` từ chối nếu mã băm nguồn khác bản đã chứng nhận.
Sau mỗi lần dùng, phát hành được tắt và kiểm tra lại: cấu hình site có `led_release_enabled = false` và không còn hồ sơ phát hành.

Trong 140 yêu cầu đọc có 14 yêu cầu bị từ chối vì quyền và 3 yêu cầu lập kế hoạch bị từ chối vì dự báo cũ được chép từ site khác; hai bản mã từ chối giống nhau.
Vì vậy phép tính kế hoạch được so riêng ở dòng kế tiếp, bằng dự báo của chính site này: 6 yêu cầu có kết quả, 6 bị từ chối vì quyền.

## 2. Chuỗi chứng từ của lượt chạy cuối

| Chặng | Chứng từ | Vai trò |
|---|---|---|
| Dự báo đã duyệt | `LED-FC-00134` | Planner mở |
| Kế hoạch vật tư | `LED-MRP-00135`, 776 tản nhiệt trong 6 dòng | Planner |
| Đề xuất mua, quyết định | `LED-PP-00096` | Purchasing lập, Manager duyệt |
| Phát hành 003 | Chọn kế hoạch và duyệt 6 dòng | Manager |
| Material Request | `MAT-MR-2026-00070` đến `00075` | Planner |
| Purchase Order | `PUR-ORD-2026-00052`, 32.436.800 gồm VAT | Purchasing |
| Purchase Receipt | `MAT-PRE-2026-00016` (500), `MAT-PRE-2026-00017` (276) | Warehouse |
| Production Plan | `MFG-PP-2026-00001`, từ `SAL-ORD-2026-01070` và `01071` | Planner |
| Work Order | A `MFG-WO-2026-00002` (400), B `MFG-WO-2026-00003` (320) | Manager |
| Chuyển vật tư, nhập thành phẩm B | `MAT-STE-2026-00036`, `MAT-STE-2026-00037` (100/320) | Warehouse |
| Job Card của B | `PO-JOB00010` đến `00012` | Shop Floor ghi, Manager submit |
| Phương án 007 | `LED-RP-00001` | Planner lập, Manager duyệt |

## 3. Đối chiếu số lượng

| Phép đối chiếu | Kết quả |
|---|---|
| Yêu cầu = đặt = nhận | 776 = 776 = 776 |
| Bin = số dư sổ kho = nhận − chuyển cho B | 456 = 456 = 776 − 320 |
| Tồn tản nhiệt trước phiếu nhận đầu tiên | 0 |
| Thành phẩm B | 100 trên 320 |
| Production Plan tạo thêm yêu cầu mua | 0 |

Hóa đơn và thanh toán **không** nằm trong hành trình này nên không đối chiếu tiền ngoài tổng Purchase Order.

## 4. Trường hợp xấu đã thử

| Yêu cầu | Đã thử | Kết quả |
|---|---|---|
| Quyền âm tính | Planner chọn hoặc duyệt phát hành; Planner duyệt mua; Planner duyệt 007; người giới hạn kho, người ngoài, Purchasing, Auditor | Đều bị từ chối ở máy chủ |
| Gửi lại | Gửi lại đúng yêu cầu tạo MR; duyệt 007 hai lần | Trả về cùng chứng từ; một quyết định |
| Dữ liệu đổi giữa lúc duyệt | Nhập kho giữa lúc duyệt dòng và phát hành | Bị từ chối, không tạo gì |
| Ghi đồng thời | Phiếu kho gửi trong lúc phát hành | Chờ tới khi phát hành commit |
| Hỏng ở lần ghi cuối | Lỗi chèn vào bước cuối | Không còn chứng từ nào sót lại |
| Trùng | Dòng chưa duyệt, revision cũ, nghĩa vụ cũ còn mở | Bị từ chối |
| Hồ sơ phát hành sai | Sai mã băm nguồn, runtime, danh mục; hồ sơ của site khác | Phát hành vẫn tắt |
| Nhận một phần, hoàn thành một phần | 500 trên 776; 100 trên 320 | Trạng thái 006 đúng với sổ kho |

## 5. Lỗi sản phẩm tìm ra khi ghép, đã sửa

| Lỗi | Sửa | Test |
|---|---|---|
| Trang MM Planning không gửi revision phát hành: tạo yêu cầu mua luôn bị từ chối, và duyệt ở đó làm mất gắn kết phát hành | Trang đọc trạng thái phát hành, gửi revision, giải thích khi nút bị tắt | `test_forecast_navigation_ui.js` |
| Form MRP Run mất các dòng đã tích khi trạng thái phát hành về sau; hai dòng cùng tên không phân biệt được | Chỉ cho chọn khi đã biết trạng thái; nhãn có số lượng | `test_mrp_run_ui.js` (2 test hỏng trên mã cũ), trình duyệt |
| Manager không tạo được Work Order từ Production Plan bằng nút | Gọi cùng hàm native trên bản đã lưu; **không đổi quyền** | `test_production_plan_ui.js` |
| Tính kế hoạch mất 254 giây | Dùng lại câu trả lời quyền đọc trong một lần tính | `test_planning_reads.py` |
| Không truy được từ lệnh về kế hoạch | Planning Origin, chỉ đọc | `test_planning_origin.py`, `test_production_ui.js` |

## 6. Chưa kiểm tra

- Chủ dự án hoặc người thật thao tác. Mọi cú bấm do bộ tự động thực hiện bằng Chromium.
- Trên form, vài trường được điền qua mô hình của form, không gõ từng ô: giá và ngày của 6 dòng Purchase Order, số nhận, đơn hàng và ngày của Production Plan, kho và ngày của Work Order. Các nút là bấm thật.
- Tải nhiều người dùng, dữ liệu lớn, nhiều Company, trình duyệt khác.
- EXP-01, EXP-02, EXP-03 không chạy lại. Các bộ kiểm thử gắn với site của Features 003, 004 và 005 không chạy vì các site đó được bảo vệ; phần đọc của 003–005 được so giữa hai bản mã trên site demo.
- Pha `measure` của 006–008 không chạy lại; mã tính của 006–008 không đổi.

Ghi nhận trên console: thông báo `Cannot read properties of undefined (reading 'config')` đến từ `workspace.js` của Frappe khi rời trang nhanh, và
`Unhandled: undefined` hai lần trên form Purchase Order. Cả hai không thuộc mã của app và không chặn thao tác.

## 7. Chạy lại

Lệnh chuẩn bị, bật, tắt: [kịch bản](demo-script.md). Các lệnh đã chạy, từ gốc worktree:

```bash
python -m unittest <các module led_planning.tests.test_*>     # trong custom_apps/led_planning
node --test custom_apps/led_planning/led_planning/tests/*.js
python -m led_planning.tests.integrated_journey_site certify|enable|journey|reconcile|disable|pickup
python specs/integration-006-008/browser/integrated-journey.py --output THƯ_MỤC
python -m led_planning.tests.feature006_site_suite journey|rights|concurrency|boundaries|rules
python specs/integration-006-008/browser/browser-replay.py --output THƯ_MỤC [--other-buttons]
python specs/integration-006-008/regression/compare-reads.py --output TỆP
```

Bằng chứng gốc ngoài Git: `lmd-bench/verification/f008-integrated-20261220/`. Trong Git: [báo cáo trình duyệt](browser/integrated-browser-journey.json)
và [45 ảnh](browser/screenshots/). Ảnh có tiền tố `form-` là ảnh trên form native.
