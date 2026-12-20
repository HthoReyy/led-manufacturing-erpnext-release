# Thiết kế kỹ thuật Feature 006

**Đặc tả**: [spec.md](spec.md) · **Phê duyệt thiết kế**: [duyệt ngày 2026-12-20](../integration-006-008/owner-design-approval.md) · **Nền**: Frappe 16.56.0, ERPNext 16.54.0

Đường dẫn rút gọn: `P/` = `custom_apps/led_planning/led_planning/`, `D/` = `P/led_planning/`.

## Cách làm

Một lần đọc dữ liệu theo tập cho toàn Company, một hàm tính thuần, ba nơi dùng chung kết quả: 006, 007 và 008.

```text
P/adapters/production_sources.py   đọc native theo Company, không ghi
        ↓ snapshot
P/engine/production_readiness.py   phân bổ, trạng thái, tiến độ (không có Frappe)
        ↓
P/adapters/execution.py:production_control   kiểm tra quyền, lọc dòng và trường được xem
        ↓
D/page/production_control/production_control.js
```

| Tệp | Thay đổi |
|---|---|
| `P/adapters/production_sources.py` (mới) | `snapshot(company)`: Work Order còn mở, vật tư, công đoạn, Job Card, Stock Entry, Stock Ledger liên quan, Bin, giữ chỗ, PO mở, dòng Sales Order và Production Plan liên kết, Workstation. Đọc theo tập, không lặp từng lệnh |
| `P/engine/production_readiness.py` (mới) | `movements()`, `allocate()`, `evaluate()`, `bench_day()` |
| `P/adapters/execution.py` | `production_control` dùng phần trên. `capacity_by_day` sửa bộ lọc hai đầu và dùng `bench_day`. `compare_capacity` lấy tồn khả dụng từ cùng hàm, bỏ phép trừ `reserved_qty_for_production` |
| `P/engine/execution.py` | `summarize` được thay thế; chuyển các ca kiểm thử còn đúng sang hàm mới. `reconcile_wo_movements`, `replenishment_obligation` **giữ nguyên** vì Linked Plan và release đang dùng |
| `D/page/production_control/production_control.js` | Cột mới, chi tiết vật tư, liên kết nguồn, nút Plan Again |

Không có DocType mới. Không đổi schema.

## Quy tắc kỹ thuật

1. **Chuyển động vật tư.** Chấp nhận `Material Transfer for Manufacture`, `Material Consumption for Manufacture` và `Manufacture` đã submit. Dòng thành phẩm của Manufacture đối chiếu với `produced_qty`; dòng vật tư đối chiếu với `consumed_qty` và Stock Ledger. `returned_qty`, hao hụt, vật tư thay thế, trùng mã vật tư trong lệnh: Cần kiểm tra.
2. **Phân bổ.** Dùng `Decimal`. Khóa tồn là `(item, warehouse)`. Duyệt lệnh đúng thứ tự BR-002, trừ dần tồn rồi nguồn đang về theo ngày.
3. **Nguồn PO.** Lượng còn lại = `(qty - received_qty) × conversion_factor`. Loại PO Closed, On Hold, Completed, gia công. PO gắn Production Plan (trực tiếp hoặc qua Material Request Item) chỉ phục vụ lệnh của plan đó; PO không gắn plan dùng theo thứ tự chung.
4. **Ngày máy.** Job Card của lệnh đang chạy dùng `expected_start_date`. Lệnh chưa chạy dùng ngày bắt đầu Work Order cộng độ lệch giữa công đoạn máy và công đoạn đầu trong kế hoạch native. Lý do: ERPNext đặt ngày Job Card lúc submit và không cập nhật khi Work Order đổi ngày.
5. **Ưu tiên đã duyệt.** Đọc phương án 007 đang hiệu lực của Company. Trước khi 007 được cài, danh sách là rỗng.
6. **Đọc nội bộ hẹp.** Phép phân bổ đọc đủ lệnh của Company sau khi đã kiểm tra quyền đọc Company. Đầu ra chỉ gồm trường cho phép; từng chứng từ được kiểm tra `has_permission` trước khi hiện tên.
7. **Giới hạn.** Tối đa 500 Work Order còn mở cho một Company. Vượt thì báo thu hẹp, không trả kết quả thiếu.

## Giao diện

- Dòng tóm tắt: Chạy được ngay · Chờ hàng · Thiếu · Trễ · Cần kiểm tra. Bấm vào để lọc.
- Bảng: Work Order, thành phẩm, vật tư, tiến độ, hoàn thành/kế hoạch, làm được ngay, ngày đủ vật tư, ngày kết thúc, đơn hàng.
- Mặc định hiện lệnh cần chú ý trước. 25 dòng mỗi trang. Không hiện mã kỹ thuật.

## Kiểm thử

| Loại | Nội dung |
|---|---|
| Hàm thuần `tests/test_production_readiness.py` | AC-01 đến AC-11, AC-15, biên số lượng bằng 0, thập phân, thiếu ngày |
| Adapter `tests/test_execution_permissions.py`, `test_compare_capacity.py` | AC-05, AC-12, AC-13 |
| UI `tests/test_production_control_ui.js` | Nhãn, lọc, lỗi, ẩn nút theo vai trò |
| Site cô lập | Chuỗi native thật: chuyển vật tư, Job Card, Manufacture một phần; AC-02, AC-09, AC-13, AC-14 |

## Kiểm tra Constitution

| Nguyên tắc | Thiết kế | Trạng thái |
|---|---|---|
| I | Một quyết định rõ, không thêm màn hình | Đạt, chờ duyệt |
| II | Chỉ đọc chứng từ native | Đạt |
| III | Không tính trùng; phân biệt tồn, hàng đang về và phân tích | Đạt; giới hạn ở spec mục 9 |
| IV | Quyền ở backend, đọc nội bộ hẹp có danh sách đầu ra | Cần chủ dự án duyệt phần đọc hẹp |
| V | Có ca cho từng lỗi đã tái hiện | Đạt khi có bằng chứng chạy |

**Phục hồi**: không có dữ liệu mới; quay lại mã cũ là đủ.
