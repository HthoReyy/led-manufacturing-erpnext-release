# Tasks: Căn chỉnh theo cơ sở lý thuyết

**Input**: [spec.md](spec.md), [plan.md](plan.md). Yêu cầu và cho phép sửa mã: 2026-12-24.

## Phase 1: Rà soát và tài liệu (US12)

- [x] T201 [US12] Đối chiếu BR-001 đến BR-015 với bài báo PPC-WLS và các nguồn Q1, Q2, A*, A, B; kiểm tra tên bài, tạp chí, tập, trang, DOI
- [x] T202 [US12] `docs/CO_SO_LY_THUYET.md`: tiêu chí nguồn, bảng đối chiếu theo bước, công thức và ví dụ, giả định, tài liệu tham khảo

## Phase 2: Động cơ tính (không cần site)

- [x] T203 [US13] `forecasting._calibrate` và `naive_residuals`: sai số 14 ngày tại 12 thời điểm hiệu chỉnh; `production.safety_stock` theo công thức (5), kèm test (BR-008)
- [x] T204 [US14] `forecasting.run`: WAPE của nhu cầu 14 ngày tại 11 lần xem xét hằng tuần, kèm test
- [x] T205 [US13] `forecasting.demand_pattern`: ít nhất 20 ngày có đơn, kèm test (BR-013)
- [x] T206 [US15] `production.reach` và `production.level` theo chi phí; giờ thiếu đếm một lần, kèm test (BR-009)
- [x] T207 [US16] `purchasing.compare` có chi phí giữ phần mua thêm, kèm test (BR-010)
- [x] T208 [US17] `capacity.simulate` giới hạn tăng ca theo ngày và theo tháng, kèm test (BR-016)

## Phase 3: ERPNext

- [x] T209 Trường `holding_rate`, `wape_ppc_p`, `wape_naive_p`; patch `v012_holding_rate`
- [x] T210 [US13] [US15] [US16] `services/plan.py`: nhóm sai số theo kiểu nhu cầu, giới hạn làm sớm, số ngày chờ của phần mua thêm
- [x] T211 [US16] `services/masters.py`: tỷ lệ đúng hẹn Beta (BR-012)
- [x] T212 [US16] `services/orders.py`: giá đơn mua bằng giá kế hoạch với mọi người tạo đơn (FR-027)
- [x] T213 [US17] `services/control.py`, `api.py`: từ chối tăng ca quá giới hạn và nêu lý do
- [x] T214 Trang `led-planner` và bản dịch tiếng Việt cho mọi chuỗi mới
- [x] T215 `demo/seed.py`: độ ưu tiên của bậc giá; ghi sổ theo một thứ tự ngày; tăng giá trên giá niêm yết

## Phase 4: Kiểm tra và tài liệu

- [x] T216 Test tích hợp trên site demo: công thức (5) theo kế hoạch, giá đơn mua với quản lý, giới hạn tăng ca, tỷ lệ đúng hẹn
- [x] T217 NFR-001 `checks/scale.py`; NFR-002 `checks/upgrade.py` trên dữ liệu Feature 011; NFR-003 `checks/concurrency.py`
- [x] T218 Hành trình trình duyệt `browser/journey.py`, ảnh mới cho hướng dẫn
- [x] T219 `docs/HUONG_DAN_SU_DUNG.md`, `docs/DU_LIEU_DEMO.md`, README, AGENTS, `evidence.md`
- [x] T220 Đối chiếu lại spec với kết quả (Converge)
- [x] T221 Chủ dự án xác nhận các giả định ở mục 6 của `docs/CO_SO_LY_THUYET.md` và giới hạn tăng ca ("Đồng ý các giả định ở mục 6", CHK207, ngày 2026-12-24). Việc bỏ SC-006 của Feature 011 đã được
  chủ dự án đồng ý ngày 2026-12-24
- [ ] T222 Chủ dự án nghiệm thu
