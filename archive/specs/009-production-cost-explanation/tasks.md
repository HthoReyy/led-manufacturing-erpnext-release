# Công việc Feature 009

`[x]` nghĩa là đã làm và đã kiểm, không có nghĩa là đã nghiệm thu. `P/` = `custom_apps/led_planning/led_planning/`.

| Mã | Việc | Tệp | Quy tắc |
|---|---|---|---|
| [x] T01 | Xác minh worktree, HEAD, site; audit dữ liệu demo | [audit.md](audit.md) | BR-07, BR-13 |
| [x] T02 | Dựng site cô lập riêng, kiểm cấu hình được bảo vệ | `scripts/feature009_isolated/` | BR-14 |
| [x] T03 | Hàm thuần tính định mức | `P/engine/cost_standard.py` | BR-01, 04, 05, 06 |
| [x] T04 | Hàm thuần giải thích chi phí lô | `P/engine/production_cost.py` | BR-04, 06, 08–13 |
| [x] T05 | Đọc native và kiểm quyền từng nguồn | `P/adapters/cost_sources.py` | BR-07, 14, 15 |
| [x] T06 | Bản định mức: lập, duyệt, bảo vệ lịch sử | `P/services/cost_baseline.py`, DocType | BR-01, 02, 03 |
| [x] T07 | Endpoint và quyền | `P/adapters/production_cost.py`, `P/tools/rbac.py`, `P/hooks.py` | BR-15 |
| [x] T08 | Dashboard, nút trên Work Order và Production Control, nhãn tiếng Việt | `production_cost.js`, `work_order.js`, `vi.csv` | BR-12, 13 |
| [x] T09 | Unit số học và giao diện | `P/tests/test_production_cost.py`, `test_production_cost_ui.js` | tất cả |
| [x] T10 | Lô hoàn tất trên site cô lập; đối chiếu, quyền, ca biên, chỉ đọc, thời gian | `P/tests/feature009_site_*.py` | tất cả |
| [x] T11 | Hồi quy 001–008 bị chạm | [evidence.md](evidence.md) mục 4 | – |
| [x] T12 | Trình duyệt và ảnh | `browser/` | AC-10 |
| [x] T13 | Báo cáo hội đồng, kịch bản demo, cập nhật tài liệu | `report-vi.md`, `demo-script.md` | – |
| [x] T15 | Kiểm định: truy 36.000 đồng, đối chiếu lô B và D, hai định mức | [final-qualification.md](final-qualification.md) mục 3–6 | BR-04, 10, 12 |
| [x] T16 | Một cách chia cấp cho hai bảng; công đoạn trong bán thành phẩm; "Chưa kết luận"; cảnh báo kho dùng chung | `P/engine/production_cost.py`, `P/adapters/cost_sources.py`, `P/adapters/production_cost.py`, `production_cost.js`, `vi.csv` | BR-16, 17, 18 |
| [x] T17 | Thêm kiểm thử: đường lộ giá, nhiều vai trò, hao hụt, Disassemble; chạy thử rồi hoàn tác | `P/tests/` | BR-12, 15, 17 |
| [x] T18 | Báo cáo, kịch bản demo, gói bằng chứng có SHA-256 | `report-vi.md`, `demo-script.md`, `qualification/` | – |
| [x] T19 | Chạy lại 100 phép thử site của 006–008 trên mã đã sửa, phục hồi và đối chiếu demo | [đối chiếu](qualification/regression-006-008/restore-check.md) | – |
| [ ] T14 | Chủ dự án đã nghiệm thu ngày 2026-12-20 ([biên bản](acceptance-record.md)). Còn chờ: 10 mục checklist | [checklists/reviewer.md](checklists/reviewer.md) | – |
