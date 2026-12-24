# Tasks: Hoạch định sâu hơn về nghiệp vụ

**Input**: [spec.md](spec.md), [plan.md](plan.md). Duyệt phạm vi và cho phép thực hiện: 2026-12-24.

## Phase 1: Dữ liệu demo (US5)

- [x] T101 [US5] `demo/synthetic_demand.py` v2: mùa vụ, thứ, đầu tháng, Tết, ngày lễ, nhiễu Poisson–Gamma, đơn dự án (FR-012)
- [x] T102 [US5] `demo/master_data.json`: Tết 2024–2028, ngày lễ 2024–2027, tồn an toàn và lượng đặt tối thiểu vật tư, bậc giá
- [x] T103 [US5] `demo/seed.py`: Holiday List, Pricing Rule, trễ giao theo từng dòng, hao hụt, chi phí thêm sau khi gửi lệnh, lô quý sau đã bắt đầu
- [x] T104 [US5] `docs/DU_LIEU_DEMO.md`: lý do của từng giả định

## Phase 2: Động cơ tính (không cần site)

- [x] T105 [US6] `production.safety_stock`, `forecasting.window_error`, kèm test (BR-008)
- [x] T106 [US7] `production.level` san tải lùi, tối đa 28 ngày, giữ tải của kế hoạch khác, kèm test (BR-009)
- [x] T107 [US7] `capacity.simulate` cho công đoạn song song, kèm test (FR-015)
- [x] T108 [US8] `purchasing.requirements` giữ tồn an toàn vật tư, `purchasing.compare` mua lên bậc giá, kèm test (BR-010, BR-011)
- [x] T109 [US9] `forecasting.demand_pattern`, `weeks`, biến ngày lễ của PPC-WLS, kèm test (BR-013, FR-018)
- [x] T110 [US10] `costing.explain` thêm nguyên nhân hao hụt, kèm test (BR-014)

## Phase 3: ERPNext

- [x] T111 Trường mới trên `LED Plan` và ba bảng con; patch cho kế hoạch cũ
- [x] T112 [US6] [US7] `services/plan.py`: tồn an toàn, san tải với tải đã duyệt, lịch từng ngày của lô
- [x] T113 [US8] `services/masters.py`: bậc giá, tỷ lệ đúng hẹn đo được (BR-012), tồn an toàn vật tư, đường đi song song của BOM
- [x] T114 [US10] `services/cost.py`: hao hụt và chi phí thêm từ Stock Entry; `services/control.py`: chi phí tăng ca trên lô
- [x] T115 [US11] `services/tracking.py`, `api.period_tracking` (BR-015)
- [x] T116 FR-021: lý do của thay đổi tay ghi vào dòng thời gian; `api.set_safety_rule`
- [x] T117 Trang `led-planner` và bản dịch tiếng Việt cho mọi phần mới

## Phase 4: Kiểm tra và tài liệu

- [x] T118 Test tích hợp mới trên site demo: tồn an toàn, san tải, vật tư, hao hụt, theo dõi trong kỳ, lý do, quyền
- [x] T119 NFR-001 `checks/scale.py`; NFR-002 `checks/upgrade.py`; NFR-003 `checks/concurrency.py`
- [x] T120 Hành trình trình duyệt `browser/journey.py`, ảnh mới cho hướng dẫn
- [x] T121 README, `docs/HUONG_DAN_SU_DUNG.md`, `evidence.md`
- [x] T122 Đối chiếu lại spec với kết quả (Converge)
- [x] T123 Chủ dự án quyết định cách xử lý hàng thất thường: "Giữ cảnh báo" (2026-12-24)
- [ ] T124 Chủ dự án nghiệm thu
