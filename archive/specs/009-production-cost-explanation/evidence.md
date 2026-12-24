# Bằng chứng Feature 009

**Lượt mới nhất**: kiểm định cuối, 2026-12-20 23:08. Đọc [final-qualification.md](final-qualification.md) và [gói bằng chứng](qualification/README.md) trước.

**Lượt đầu**: 2026-12-20 (giờ Việt Nam 21:20–21:30) · **Nền**: Frappe 16.56.0, ERPNext 16.54.0, nhánh `009-production-cost-explanation` từ `229b0f7`
**Site**: `led-f009-demo.localhost`, cơ sở dữ liệu riêng `led_f009_demo_20261220`, là bản sao trạng thái cuối hành trình 001–008. **Dữ liệu tổng hợp.**
Kết quả thô của lượt đầu: [results/](results/), [browser/browser-journey.json](browser/browser-journey.json).

## 0. Kiểm định cuối, trên mã đã sửa

| Bộ kiểm | Đạt | Lỗi | Bỏ qua |
|---|---|---|---|
| Unit Python toàn app | 584 | 0 | 0 |
| Unit giao diện toàn app | 72 | 0 | 0 |
| Site 009: `reconcile` 62, `rights` 60, `history` 18, `boundaries` 24, `limits` 15, `reading` 10 | 189 | 0 | 0 |
| Trình duyệt: 19 bước; theo kịch bản demo: 7 cảnh | 26 | 0 | 0 |
| Site 006–008, 23:35 cùng ngày: `journey` 36, `rights` 30, `concurrency` 12, `boundaries` 16, `rules` 6 | 100 | 0 | 0 |

```sh
cd /workspace/development/lmd-bench/verification/f009-runtime-20261220/sites
export PYTHONPATH=/workspace/development/lmd-bench/feature009-implementation/custom_apps/led_planning LED_F009_EVIDENCE=<thư mục mới trong verification>
../../../env/bin/python -W ignore -m led_planning.tests.feature009_site_suite trial reconcile   # cũng vậy: rights, history, boundaries, limits
../../../env/bin/python -W ignore -m led_planning.tests.feature009_site_suite reading
```

`trial` chạy cả pha trong một giao dịch, hoàn tác hết, rồi so checksum của mọi bảng. Không cần phục hồi site. Trình duyệt theo kịch bản: `browser/browser-replay.py --walk --output THƯ_MỤC`.

## 1. Kết quả của lượt đầu

| Bộ kiểm | Đạt | Lỗi | Bỏ qua |
|---|---|---|---|
| Unit Python toàn app (23 test của 009) | 577 | 0 | 0 |
| Unit Node toàn app (8 test trang giá thành, 1 test nút trên Production Control) | 70 | 0 | 0 |
| Site: `install` | 4 | 0 | 0 |
| Site: `baselines`, `batch`, `language` (tạo dữ liệu) | 3 | 0 | 0 |
| Site: `reconcile` | 42 | 0 | 0 |
| Site: `rights` | 48 | 0 | 0 |
| Site: `history` | 18 | 0 | 0 |
| Site: `boundaries` | 24 | 0 | 0 |
| Site: `reading` | 10 | 0 | 0 |
| Hồi quy 006–008 trên site 009 | 100 | 0 | 0 |
| Trình duyệt | 19 bước | 0 | 0 |

Lỗi tìm thấy và đã sửa trong lúc kiểm, trước lượt chạy ghi ở trên:

- Company không tồn tại trả thông báo khác Company bị cấm, nên lộ việc tồn tại.
- Bảng giá của nhà cung cấp không được ghi làm nguồn giá.
- Chuyển từ lệnh 12W sang lệnh 9W làm mất Work Order đang chọn.
- Mục mới không hiện ở thanh bên sau migrate.
- Định mức có giả định hiện trạng thái xanh như đủ dữ liệu.
- Biểu mẫu định mức hiện 0 cho nhân công và khấu hao chưa tách.
- Một kiểm tra khóa được ghi đạt dù tài khoản không đọc được danh sách khóa; đã thay bằng phép thử thật.

## 2. Chứng từ

| | Lô B (nhập một phần) | Lô D (hoàn tất) |
|---|---|---|
| Work Order | `MFG-WO-2026-00003`, 12W, 100/320 | `MFG-WO-2026-00006`, 9W, 50/50 |
| Bản định mức | `LED-SCB-00001` | `LED-SCB-00002`; bản minh họa có giả định `LED-SCB-00003` |
| Mua | `PUR-ORD-2026-00052`; `MAT-PRE-2026-00016`, `00017` | `MAT-MR-2026-00076` → `PUR-ORD-2026-00053` → `MAT-PRE-2026-00018` |
| Xuất cho lệnh | `MAT-STE-2026-00036` | `MAT-STE-2026-00042` |
| Manufacture | `MAT-STE-2026-00037` | `MAT-STE-2026-00043` (30), `MAT-STE-2026-00044` (20) |
| Job Card | `PO-JOB00010`–`00012` | `PO-JOB00015`–`00020` |
| Bán thành phẩm | tồn đầu kỳ | `MFG-WO-2026-00004`, `MFG-WO-2026-00005` |

Lô D tạo bằng thao tác native, mỗi bước bởi vai trò phụ trách. Giá mua, hai vỏ nhôm dùng thêm và giờ công đoạn dài hơn là **tình huống kiểm thử đặt ra**.

## 3. Đối chiếu số liệu

Cột "Native" lấy bằng SQL riêng từ bảng ERPNext, không qua mã của dashboard.

| Số | Nguồn native | Lô B | Lô D | Khớp |
|---|---|---|---|---|
| Giá trị thành phẩm | Stock Ledger và dòng thành phẩm của Manufacture | 727.187,5 | 10.960.950 | Có |
| Vật tư trong thành phẩm | Stock Ledger xuất của Manufacture | 700.000 | 10.874.200 | Có |
| Công đoạn trong thành phẩm | `additional_cost` của Manufacture | 27.187,5 | 86.750 | Có |
| Tổng công đoạn đã ghi | Job Card: phút × đơn giá ÷ 60; `actual_operating_cost` | 87.000 | 86.750 | Có |
| Xuất cho lệnh | Stock Ledger nhập kho WIP | 14.080.000 | 10.874.200 | Có |
| Định mức một sản phẩm | `BOM.total_cost ÷ quantity` | 215.695 | 215.695 | Có |
| Chênh lệch không giải thích | tổng các phần so với tổng | 0 | 0 | Có |

Công thức: mục 4 của [spec.md](spec.md). Tính tay cho lô D:

- Giá: 52 × 1.500 + 50 × (36.384 − 35.760) − 50 × 500 = **84.200**.
- Lượng: 2 × 42.000 = **84.000**.
- Thời gian: 5 phút × 60.000/giờ + 2,5 phút × 72.000/giờ = **8.000**.
- Tổng 176.200 = 10.960.950 − 50 × 215.695.

Ca biên đã thử trên site:

| Ca | Kết quả |
|---|---|
| Lệnh dùng BOM nhiều cấp | So với vật tư và công đoạn mọi cấp; cùng định mức 215.695; không có dòng bán thành phẩm |
| Chưa nhập thành phẩm | Không có giá một sản phẩm, không so sánh |
| Xuất dư 3 vỏ rồi trả | Báo còn 3; sau khi trả hết báo, giá trị thành phẩm không đổi |
| Job Card không ghi giờ | "Chưa đủ dữ liệu". ERPNext không cộng chi phí nào cho công đoạn đó |
| Job Card chưa submit | Báo có giờ nhưng chưa tính |
| Phí vận chuyển 520.000 vào phiếu nhận của lô D | Trong lúc repost chờ: có cảnh báo. Sau repost: giá trị tăng đúng 520.000, chỉ phần giá đổi |
| Hủy phiếu Manufacture thứ hai | Còn 30 sản phẩm, "Tạm tính", 34.700 công đoạn về hàng đang làm |

## 4. Hồi quy 001–008

- Mã tính toán, service và endpoint của 001–008 **không đổi**. Phần bị chạm: `hooks.py`, `rbac.py`, thanh bên, workspace, `led_production_ui.js`, `production_control.js`.
- Toàn bộ unit Python và Node của app chạy lại, đạt.
- Bộ kiểm site đã nghiệm thu của 006–008 chạy lại, không sửa, với mã 009: `journey` 36, `rights` 30, `concurrency` 12, `boundaries` 16, `rules` 6.
- Ma trận quyền của mọi Feature đúng như đã duyệt, thêm 3 hàng Đọc của bản định mức (`rbac.verify`).
- Trình duyệt mở Production Control và dùng nút Materials của lô B.

## 5. Chỉ đọc và thời gian

- Trạng thái trước và sau 100 lần đọc giống nhau: số dòng, tổng các cột số và lần sửa cuối của Work Order, Job Card, Stock Entry, Stock Ledger, Bin, GL, BOM, Item, Company và chứng từ mua bán.
- Khi một giao dịch khác giữ khóa ghi Work Order, Stock Ledger và Bin, dashboard vẫn trả lời trong 0,19 giây.
- Khi giao dịch đọc còn mở, kết nối khác khóa ghi được ngay các dòng đã đọc, nên dashboard không giữ khóa.

| Đo | Lần đầu | Trung vị (20 lần) | Lâu nhất |
|---|---|---|---|
| `get_cost` lô B | 11,5 ms | 8,9 ms | 11,5 ms |
| `get_cost` lô D | 9,4 ms | 9,2 ms | 9,5 ms |
| `get_standard` 12W | 7,5 ms | 1,7 ms | 7,5 ms |
| `get_orders` 12W | 49,7 ms | 0,8 ms | 49,7 ms |

Trên trình duyệt: từ lúc bấm nút ở Production Control đến khi thấy số là **0,17 giây** (một lần đo, request 29 ms).
Đo trên máy phát triển, dữ liệu demo nhỏ, một người dùng. Không phải cam kết cho vận hành.

## 6. Lệnh chạy

```sh
cd /workspace/development/lmd-bench
app=$PWD/feature009-implementation/custom_apps/led_planning; run=$PWD/verification/f009-runtime-20261220
snap="env/bin/python feature009-implementation/scripts/feature009_isolated/snapshot.py"
(cd $run/sites && PYTHONPATH=$app ../../../env/bin/python -W ignore -m unittest discover -s $app/led_planning/tests -t $app -p 'test_*.py')
(cd $app/led_planning && node --test tests/*.js)
$snap restore base     # rồi install, baselines, batch; lưu ảnh "ready"
(cd $run/sites && PYTHONPATH=$app ../../../env/bin/python -W ignore -m led_planning.tests.feature009_site_suite reconcile)
```

- Pha: `reconcile`, `rights`, `history`, `boundaries`, `reading`. Chạy lần lượt. Phục hồi ảnh `ready` và `demo.json` đi kèm sau `rights`, `history` và `boundaries`.
- Hồi quy: ảnh `f006-masters` → `install` → `feature006 demo` → lưu ảnh → `feature006 <pha>`, phục hồi ảnh trước mỗi pha, máy chủ web đang chạy.
- Trình duyệt: ảnh `demo`, `browser/serve-isolated.py`, rồi `browser/browser-replay.py --output THƯ_MỤC`.
- Unit phải chạy từ thư mục có `../logs`. Chạy từ thư mục app thì một test cũ của dashboard báo lỗi ghi log, cả trên nhánh 006.

## 7. Chưa kiểm

- Chưa thử với dữ liệu lớn hoặc nhiều người mở cùng lúc.
- Chưa có người thật diễn tập kịch bản demo.
- Vật tư tiêu hao bằng phiếu riêng, phụ phẩm và vật tư thay thế: chỉ có unit, chưa có chứng từ thật trên site. Hao hụt và Disassemble đã kiểm ở vòng cuối.
- Hành trình đầy đủ 001–005 không chạy lại trên site 009, vì release của Feature 003 phải tắt ở đây.
- Các form ERPNext khác dùng bản dịch mới: chưa rà từng form.
