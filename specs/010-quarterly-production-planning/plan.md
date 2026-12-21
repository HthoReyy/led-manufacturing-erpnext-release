# Implementation Plan: Hoạch định sản xuất theo quý

**Branch**: `010-quarterly-production-planning` | **Date**: 2026-12-21 | **Spec**: [spec.md](spec.md)
**Design approval**: Được giao trong cùng yêu cầu ngày 2026-12-21 (toàn quyền thực thi)

## Summary

Thay app hiện tại bằng một chứng từ `LED Plan` và một trang năm bước. Giữ lại phần còn dùng được: tối ưu WLS/PPC,
bung BOM, bộ sinh dữ liệu nhu cầu. Phần còn lại viết mới, gọn. Mã cũ nằm trong lịch sử Git; kết quả thí nghiệm chuyển sang `archive/`.

## Technical Context

**Language/Version**: Python 3.14, Frappe 16.56, ERPNext 16.54
**Primary Dependencies**: thêm `lightgbm`, `numpy`, `scipy`
**Storage**: `LED Plan` (4 bảng con), `LED Production Event`, một trường thêm trên Supplier (tỷ lệ giao đúng hạn)
**Testing**: unit test cho `engine/` không cần site; kiểm thử tích hợp và trình duyệt trên site demo cô lập mới
**Constraints**: chỉ tạo chứng từ nháp; không sửa lõi ERPNext; không đụng site khác
**RBAC**: quyền DocType chuẩn; duyệt = quyền Submit
**Research impact**: `research_data/` chuyển nguyên trạng sang `archive/`, không sửa nội dung

## Constitution Check

| Principle | Evidence and design decision | Status |
|---|---|---|
| I. Đúng mục tiêu, gọn | Một luồng, mỗi bước trả lời một câu hỏi của chủ dự án | Pass |
| II. ERPNext giữ chứng từ | Chỉ tạo nháp Purchase Order, Work Order | Pass |
| III. Tính đúng, truy vết được | Quy tắc BR-001 đến BR-007 có unit test | Pass |
| IV. Người duyệt | Submit thuộc quản lý | Pass |
| V. Bằng chứng | Kết quả ghi trong `evidence.md` | Pass |

## Project Structure

```text
custom_apps/led_planning/led_planning/
├── engine/       forecasting.py, reconciliation.py, production.py, purchasing.py, capacity.py, costing.py
├── services/     demand.py, plan.py, orders.py, control.py, cost.py
├── api.py        các hàm trang gọi vào
├── led_planning/ doctype/ (LED Plan, 4 bảng con, LED Production Event), page/led_planner, workspace
├── demo/         master_data.json, dữ liệu nhu cầu, seed.py
└── tests/
archive/          research_data cũ
```

`engine/` tính thuần, không gọi Frappe. `services/` đọc và ghi ERPNext.

## Design decisions

- **Dự báo**: một lần huấn luyện, dừng trước 12 mốc hiệu chỉnh và 84 ngày kiểm chứng. Thứ tự thời gian: huấn luyện → hiệu chỉnh → kiểm chứng → ngày lập.
  Vì chỉ có ba chuỗi, mốc huấn luyện cách nhau 1 ngày thay vì 7. Các siêu tham số khác giữ như bài báo.
- **Lời giải PPC**: bài toán lồi; giải NNLS, nếu vi phạm biên thì tìm nhân tử của biên đó bằng chia đôi. Chính xác hơn phép chiếu gradient cũ, vốn có lần không hội tụ.
- **Lô = tuần × sản phẩm = một Work Order** dùng BOM nhiều cấp, nên lô chứa đủ công đoạn của bán thành phẩm và giá thành tính trên một chứng từ.
- **Báo giá** dùng Item Price gốc (có nhà cung cấp, thời gian giao, quy cách đóng gói, hiệu lực), không thêm DocType.
- **Máy thay thế** là máy khác cùng Workstation Type.
- **Tồn đầu kỳ** lấy từ kế hoạch liền trước vì hệ thống không theo dõi giao hàng.

## Complexity Tracking

Không có lớp mới ngoài các thư mục đã có.
