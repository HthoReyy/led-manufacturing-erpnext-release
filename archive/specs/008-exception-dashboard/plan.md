# Thiết kế kỹ thuật Feature 008

**Đặc tả**: [spec.md](spec.md) · **Phê duyệt thiết kế**: [duyệt ngày 2026-12-20](../integration-006-008/owner-design-approval.md) · Đường dẫn rút gọn như [006](../006-production-readiness-progress/plan.md)

## Thành phần

| Tệp | Trách nhiệm |
|---|---|
| `P/engine/production_exceptions.py` (mới) | Bảy quy tắc thuần: nhận kết quả 006 và phương án 007, trả danh sách ngoại lệ có khóa ổn định |
| `P/services/production_exceptions.py` (mới) | Quyền, lọc trường, nhận việc, ghi chú, đồng bộ trạng thái |
| `P/adapters/production_exceptions.py` (mới) | Endpoint |
| `D/doctype/led_production_exception/` (mới) | Người nhận, trạng thái, lịch sử |
| `P/public/js/led_production_exceptions.js` (mới) | Phần đầu của Planning Dashboard |
| `D/page/planning_dashboard/planning_dashboard.js` | Gắn phần mới lên đầu trang; các phần cũ giữ nguyên |
| `P/tools/rbac.py`, `P/hooks.py` | Quyền đọc DocType mới |

`P/services/planning_dashboard.py` không đổi.

## DocType LED Production Exception

`exception_key` (duy nhất), `rule`, `company`, `source_doctype`, `source_name`, `state`, `assigned_to`, `first_seen`, `last_checked`, `closed_at`, `times_opened`, `history_json`.

- Tên `LED-EX-.#####`. Khóa = quy tắc, Company và chứng từ gốc; E3 dùng dòng PO, E4 dùng máy và ngày, E5 dùng dòng Sales Order.
- Không lưu số lượng, giá hoặc mô tả ảnh hưởng. Chúng luôn được tính từ nguồn khi hiển thị, nên không có số cũ.
- Không cho xóa, đổi tên hoặc ghi trực tiếp.

## Endpoint

| Phương thức | Vai trò | Ghi dữ liệu |
|---|---|---|
| `get_view(company, rule, state, page)` GET | Vai trò ở spec mục 6 | Không |
| `check_now(company)` POST | Planner, Production Manager | LED Production Exception |
| `take(company, key)` POST | Vai trò phụ trách của quy tắc, Production Manager | LED Production Exception |
| `add_note(name, note, modified)` POST | Người nhận, Production Manager | LED Production Exception |

`take` tạo bản ghi nếu lần kiểm tra chưa tạo, sau khi server tự xác nhận ngoại lệ đang tồn tại.

## Đồng bộ trạng thái

1. Lấy khóa theo Company. Đọc nguồn một lần và tính đủ bảy quy tắc.
2. Có lỗi ở bất kỳ quy tắc nào: không đóng gì, trả thông báo.
3. Ngoại lệ đang có: tạo mới, cập nhật giờ, hoặc mở lại nếu đã đóng.
4. Bản ghi đang mở nhưng nguồn không còn: đóng, ghi "Nguồn xác nhận đã hết".

Khi mở trang, `get_view` ghép kết quả sống với bản ghi. Vấn đề nguồn đã hết không còn nằm trong danh sách cần làm, kể cả khi chưa ai bấm kiểm tra; việc đóng được ghi ở lần Check Now kế tiếp. Trang tự gọi `check_now` một lần khi Planner hoặc Production Manager mở.

## Đọc nội bộ hẹp

Purchasing không đọc được Work Order, nhưng E3 cần biết lệnh nào đang chờ. Server tính trên đủ dữ liệu rồi chỉ trả cho Purchasing: PO, vật tư, lượng chưa nhận, ngày trên PO và ngày cần. Không trả mã hoặc số lượng lệnh. Cách này giống phép đọc hẹp đã duyệt có điều kiện ở Feature 005 (T4).

## Kiểm thử

| Loại | Nội dung |
|---|---|
| Hàm thuần `tests/test_production_exceptions.py` | Từng quy tắc có ca xuất hiện, không xuất hiện và biên ngày; AC-01 đến AC-03 |
| Service `tests/test_production_exceptions_service.py` | Đóng, mở lại, nguồn lỗi, quyền theo quy tắc; AC-04 đến AC-08 |
| UI `tests/test_production_exceptions_ui.js` | Con số, danh sách, trạng thái lỗi, ẩn nút |
| Site cô lập và trình duyệt | AC-05, AC-06, AC-09 đến AC-13 với người dùng thật của từng vai trò |

## Kiểm tra Constitution

| Nguyên tắc | Thiết kế | Trạng thái |
|---|---|---|
| I | Mỗi dòng gắn một quyết định và một người | Đạt, chờ duyệt |
| II | Chỉ đọc native | Đạt |
| III | Trạng thái suy ra từ nguồn, có lịch sử, mở lại được | Đạt; không quét nền |
| IV | Lọc ở backend; không cấp thêm quyền native | Cần chủ dự án duyệt phần đọc hẹp |
| V | Danh sách dự kiến cài sẵn để đo đúng và thừa | Đạt khi có bằng chứng chạy |

**Phục hồi**: gỡ phần đầu trang; dashboard cũ vẫn chạy. Bản ghi ngoại lệ không ảnh hưởng chứng từ khác.
