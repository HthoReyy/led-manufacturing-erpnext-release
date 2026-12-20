# Truy vết yêu cầu Feature 009

Cập nhật ở vòng kiểm định 2026-12-20. Unit = `test_production_cost.py`. UI = `test_production_cost_ui.js`. Site = pha của `feature009_site_suite`. Kết quả nằm trong [evidence.md](evidence.md).

## Quy tắc → mã → kiểm thử

| Quy tắc | Mã | Kiểm thử |
|---|---|---|
| BR-01 định mức có nguồn | `cost_standard.build`, `cost_sources.bom_tree`, `cost_baseline.prepare` | Unit `multi_level_bom…`, `unsupported_bom…`; Site `baselines` |
| BR-02 không sửa lịch sử | `cost_baseline.validate_record`, `approve`, DocType `on_trash` | Site `history` (18) |
| BR-03 chọn bản định mức | `cost_baseline.choose` | Site `history`, `reconcile` |
| BR-04 bán thành phẩm không tính hai lần | `compare` (`direct` hoặc `exploded`) | Unit `sub_assembly_is_one_line…`, `order_with_all_levels…`, `work_inside…`; Site `reconcile`, `boundaries` |
| BR-05 tách đơn giá giờ | `cost_standard.shares`, `check_split` | Unit `rate_is_divided_only…`; Site `reconcile` |
| BR-06 phân bổ nằm ngoài tổng | `_allocation` | Unit `overhead_stays_outside…`; Site `reconcile` |
| BR-07 lấy từ Stock Ledger chưa hủy | `open_order`, `movements` | Site `reconcile`, `boundaries` (hủy phiếu) |
| BR-08, BR-09 phần của lượng đạt | `work`, `compare` | Unit `partial_receipt…`, `several_receipts…`; Site `reconcile` lô B |
| BR-10 chênh lệch vật tư | `_materials` | Unit `finished_batch…`, `shared_store…`; Site `reconcile` lô D |
| BR-11 chênh lệch công đoạn | `_operations` | Unit `hour_rate_change…`, `time_that_erpnext_added…` |
| BR-12 cộng đúng bằng tổng | `compare` | Unit `balanced()` trong mọi ca; Site: lô B, D, lệnh nhiều cấp, sau repost, sau hủy |
| BR-13 thiếu thì nói thiếu | `_issues`, `_standard_issues`, `missing()` trên trang | Unit `missing_data_is_never_zero`, `an_assumption_never…`; UI `missing figures…` |
| BR-14 chỉ đọc, không khóa | `cost_sources` | Site `reading` (10); UI `no action that writes` |
| BR-15 quyền | `VIEWERS`, `open_order` | Site `rights` (60); trình duyệt: Planner, Warehouse |
| BR-16 | `compare` (`groups`), `_levels` | Unit `the_summary_and_the_reasons…`, `work_inside…`, `an_order_without_sub_assemblies…`; UI `one basis…`; Site `reconcile` lô D |
| BR-17 | `work_inside`, `_unit_work`, `_receipt_work` | Unit `untraced_work…`; UI `without a proven origin…`; Site `reconcile` lô B, `limits` (hàng trộn nguồn), `rights` (lệnh bị ẩn) |
| BR-18 | `OPEN_QUESTIONS`, `conclusive` | Unit `only_a_finished_batch…`; Site `reconcile`; trình duyệt, cảnh 7 |

## Tiêu chí → bằng chứng

| Tiêu chí | Bằng chứng |
|---|---|
| AC-01, AC-02, AC-03 | Unit; Site `boundaries` (lệnh nhiều cấp) và `reconcile` |
| AC-04 | Site `reconcile`, lô B: 59.812,5 công đoạn nằm ngoài 100 sản phẩm đầu |
| AC-05 | Site `reconcile`, 62 kiểm tra bằng SQL riêng trên bảng native |
| AC-06 | Site `boundaries`, 24 kiểm tra; `limits`, 15 kiểm tra |
| AC-07 | Site `history`, 18 kiểm tra |
| AC-08 | Site `rights`, 60 kiểm tra; trình duyệt trả 403 |
| AC-09 | Site `reading`: so trạng thái trước và sau của chứng từ, Bin, Stock Ledger, GL |
| AC-10 | Trình duyệt, ảnh 01, 02, 06 |
| AC-11 | [evidence.md](evidence.md) mục 5 |
| AC-12 | Unit; Site `reconcile`, "one basis" và "both views" |
| AC-13 | Unit; Site `reconcile`; ảnh [demo-07](qualification/browser/screenshots/demo-07.png) |
