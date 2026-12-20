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
| [ ] T14 | Chủ dự án xem checklist và nghiệm thu | [checklists/reviewer.md](checklists/reviewer.md) | – |
