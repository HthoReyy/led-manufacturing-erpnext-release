# Thiết kế kỹ thuật Feature 007

**Đặc tả**: [spec.md](spec.md) · **Phê duyệt thiết kế**: [duyệt ngày 2026-12-20](../integration-006-008/owner-design-approval.md) · Đường dẫn rút gọn như [006](../006-production-readiness-progress/plan.md)

## Thành phần

| Tệp | Trách nhiệm |
|---|---|
| `P/engine/production_replan.py` (mới) | Chọn lệnh hợp lệ, trải tải cố định sang ngày sau, lập lịch theo thứ tự, so sánh, dấu vân dữ liệu. Không có Frappe |
| `P/engine/capacity_schedule.py` | `compare()` nhận thêm tham số tùy chọn `sequence`. Không truyền thì kết quả như cũ |
| `P/services/production_replan.py` (mới) | Quyền, trạng thái, khóa, tính lại, lịch sử, theo dõi thực hiện |
| `P/adapters/production_replan.py` (mới) | Endpoint |
| `D/doctype/led_production_replan/` (mới) | Bản ghi quyết định |
| `P/public/js/led_production_replan.js` (mới) | Màn hình, mở trong trang Production Control |
| `P/tools/rbac.py`, `P/hooks.py` | Quyền đọc DocType mới, `has_permission`, `permission_query_conditions` |

Không thêm Page. Planner và Manager tới màn này từ Production Control trong hai lần bấm.

## DocType LED Production Replan

| Nhóm | Trường |
|---|---|
| Nhận diện | `company`, `workstation`, `state`, `planning_date` |
| Quyết định | `reason_type`, `reason`, `submitted_by`, `submitted_at`, `decided_by`, `decided_at`, `decision_reason`, `closed_at` |
| Tóm tắt | `orders_moved`, `late_orders_before/after`, `late_days_before/after`, `short_lines_before/after`, `unscheduled_after` |
| Bằng chứng | `source_digest`, `sequence_json`, `before_json`, `after_json`, `history_json` (không hiện ở giao diện thường) |

Tên `LED-RP-.#####`. Không cho đổi tên hoặc xóa. Controller chỉ nhận ghi từ service, theo mẫu `LED Procurement Proposal`.

## Endpoint

| Phương thức | Vai trò | Ghi dữ liệu |
|---|---|---|
| `get_plan(company, workstation)` GET | Planner, Manager, Auditor | Không |
| `preview(company, workstation, sequence)` GET | Planner | Không |
| `save_draft(...)`, `submit(name, modified)`, `withdraw(name, modified)` POST | Planner | LED Production Replan |
| `decide(name, decision, modified, reason)` POST | Production Manager | LED Production Replan |
| `cancel(name, modified, reason)` POST | Production Manager | LED Production Replan |
| `progress(name)` GET | Người đọc được phương án | Không |

Client chỉ gửi thứ tự lệnh và lý do. Server không nhận số lượng, ngày hoặc kết quả từ trình duyệt.

## Tính toán

1. Lấy snapshot của 006. Chia lệnh thành cố định, hợp lệ và không hỗ trợ.
2. "Trước": chạy với thứ tự mặc định. "Sau": chạy với thứ tự của Planner. Cùng một snapshot, cùng một hàm.
3. Vật tư: gọi `allocate()` của 006 để có ngày đủ cho từng lệnh.
4. Công suất: trải tải cố định vượt giờ sang ngày sau, rồi gọi `compare(sequence=…)`.
5. Đổi ngày ở máy thành ngày bắt đầu và kết thúc Work Order bằng độ lệch công đoạn native.

`source_digest` gồm: lệnh còn mở (số lượng, trạng thái, ngày, vật tư đã chuyển), tồn khả dụng, nguồn đang về, ngày giao, Job Card, giờ máy và ưu tiên đang hiệu lực. Thay đổi ở vật tư không liên quan không làm phương án hết hạn.

## Phê duyệt an toàn

Giữ nguyên nguyên tắc chủ dự án đã chọn ở AC-52: không duyệt trên dữ liệu cũ.

1. Tính lại ngoài khóa; từ chối sớm nếu đã đổi.
2. Dùng `services/decision_guard.py:protect` để giữ dữ liệu nguồn, **không sửa tệp này**. Các bảng sản xuất chưa có trong danh sách của Feature 003 được khóa thêm qua hàm `rows` sẵn có: Work Order Item, Work Order Operation, Job Card, Production Plan Item, Workstation, LED Production Replan.
3. Tính lại trong `reading(proof)`, so dấu vân, ghi quyết định, commit.

**Cái giá**: người dùng ở mọi Company phải chờ khi lưu chứng từ trong vài giây cuối. Ở Feature 005, khoảng này đo được 7–9 giây trên 26.400 dòng. 007 không chạy lại MRP nên tôi kỳ vọng phần tính ngắn hơn nhiều so với 174–291 giây của 005, nhưng **chưa đo**.

## Theo dõi thực hiện

So ngày bắt đầu và ngày kết thúc trên Work Order với phương án, theo ngày dương lịch. Cả hai trường này cho phép sửa sau khi submit trong ERPNext 16.54.0. Production Manager đã có quyền Write trên Work Order.

## Kiểm thử

| Loại | Nội dung |
|---|---|
| Hàm thuần `tests/test_production_replan.py` | AC-01 đến AC-06, AC-15; bộ số demo được tính tay độc lập |
| Service `tests/test_production_replan_service.py` | Trạng thái, tự duyệt, lặp lại, qua ngày, AC-13, AC-14 |
| Hồi quy `tests/test_capacity_schedule.py` | `compare()` không đổi khi không có `sequence` |
| Site cô lập | AC-07 đến AC-12; hai phiên duyệt đồng thời; chênh lệch chứng từ native bằng 0 |

## Kiểm tra Constitution

| Nguyên tắc | Thiết kế | Trạng thái |
|---|---|---|
| I | Đóng vòng từ phát hiện tới quyết định | Đạt, chờ duyệt |
| II | Không sửa Work Order; Manager thao tác trên ERPNext | Đạt |
| III | Cùng snapshot cho trước và sau; từ chối dữ liệu cũ; lịch sử đầy đủ | Đạt; một máy chính |
| IV | Tách người lập và người duyệt ở backend | Đạt |
| V | Báo cả kết quả xấu | Đạt khi có bằng chứng chạy |

**Phục hồi**: DocType mới độc lập. Tắt giao diện và hủy phương án hiệu lực thì 006 quay về thứ tự theo ngày.
