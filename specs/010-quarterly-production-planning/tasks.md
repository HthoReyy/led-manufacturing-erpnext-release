# Tasks: Hoạch định sản xuất theo quý

**Input**: [spec.md](spec.md), [plan.md](plan.md). Duyệt phạm vi và thiết kế: 2026-12-21.

## Phase 1: Dọn nền

- [x] T001 Hiến pháp 3.0.0, `AGENTS.md`, `CLAUDE.md` theo phạm vi mới
- [x] T002 Chuyển `research_data/` sang `archive/`; gỡ mã, trang, DocType, script cũ

## Phase 2: Động cơ tính (không cần site)

- [x] T003 [US1] `engine/forecasting.py`, `engine/reconciliation.py` theo bài báo, kèm test (FR-002 đến FR-004)
- [x] T004 [US1] `engine/production.py` lô và sản lượng ngày, kèm test (BR-001, BR-002)
- [x] T005 [US2] `engine/purchasing.py` vật tư và chọn nhà cung cấp, kèm test (BR-003, BR-004)
- [x] T006 [US3] `engine/capacity.py` mô phỏng máy, sự cố, phương án, lịch bảo trì, kèm test (BR-006)
- [x] T007 [US4] `engine/costing.py` chênh lệch giá thành, kèm test (BR-007)

## Phase 3: ERPNext

- [x] T008 DocType, quyền, Workspace
- [x] T009 [US1] [US2] `services/demand.py`, `services/plan.py` tính và duyệt kế hoạch (BR-005, FR-008)
- [x] T010 [US2] `services/orders.py` tạo Purchase Order và Work Order nháp
- [x] T011 [US3] `services/control.py` tiến độ, mô phỏng, áp dụng phương án (FR-009, FR-010)
- [x] T012 [US4] `services/cost.py` giá thành lô (FR-011)
- [x] T013 Trang `led-planner` năm bước, bản dịch tiếng Việt

## Phase 4: Demo và bằng chứng

- [x] T014 `demo/seed.py` dữ liệu nền, lịch sử nhu cầu, một quý gần sản xuất xong, một quý đã duyệt, một quý nháp
- [x] T015 Site demo cô lập mới
- [x] T016 Kiểm thử tích hợp và quyền trên site demo
- [x] T017 Kiểm tra bằng trình duyệt, sửa giao diện
- [x] T018 Tài liệu: README, hướng dẫn sử dụng, BPMN, `evidence.md`
- [x] T019 Đối chiếu lại spec với kết quả (Converge)
- [ ] T020 Chủ dự án nghiệm thu
