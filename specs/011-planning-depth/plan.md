# Implementation Plan: Hoạch định sâu hơn về nghiệp vụ

**Branch**: `011-planning-depth` (từ `010-quarterly-production-planning`) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)
**Design approval**: Chủ dự án duyệt phạm vi và cho phép thực hiện trong cùng tin nhắn ngày 2026-12-24 (xem cuối spec)

## Summary

Giữ nguyên năm bước và chứng từ `LED Plan` của Feature 010. Mỗi cải tiến là một quy tắc mới trong `engine/` (có unit test), một lần đọc thêm
chứng từ gốc của ERPNext trong `services/`, và vài trường mới trên bảng con của kế hoạch. Không thêm DocType, không thêm phương pháp dự báo,
không chạy nền.

## Technical Context

**Language/Version**: Python 3.14, Frappe 16.56, ERPNext 16.54. Không thêm thư viện.
**Storage**: Trường mới trên `LED Plan` (cách tính tồn an toàn, mức phục vụ, số đơn vị làm sớm, giờ thiếu), `LED Plan Item` (cách tính tồn an toàn,
kiểu nhu cầu, ADI, CV², sai số tuần, sai số 14 ngày), `LED Plan Lot` (làm sớm, lịch từng ngày, chi phí tăng ca), `LED Plan Material` (tồn an toàn bù,
giá niêm yết, bậc giá, tỷ lệ đúng hẹn và nguồn). Một patch đặt kế hoạch cũ về cách tính cũ.
**ERPNext đọc thêm**: Pricing Rule (mua, theo nhà cung cấp), Purchase Receipt so với Purchase Order (ngày hẹn), Item (`safety_stock`,
`min_order_qty`), Stock Entry (`process_loss_qty`, Additional Costs), Holiday List (ngày lễ không phải ngày nghỉ tuần), Comment (lý do).
**Testing**: unit test `engine/` không cần site; test tích hợp trên site demo, tự hoàn tác; script quy mô, đồng thời, nâng cấp; hành trình trình duyệt.
**Constraints**: chỉ tạo chứng từ nháp; không sửa lõi; kế hoạch đã duyệt không đổi số; chỉ site `led-plan-demo.localhost`.

## Constitution Check

| Principle | Evidence and design decision | Status |
|---|---|---|
| I. Câu hỏi của chủ dự án | Mỗi câu chuyện gắn với một trong năm bước; US11 chỉ đọc Sales Order như lịch sử, không làm bán hàng | Pass |
| II. ERPNext giữ chứng từ | Bậc giá, tồn an toàn vật tư, hao hụt, chi phí thêm dùng trường gốc; vẫn chỉ tạo bản nháp | Pass |
| III. Số đúng, truy vết được | BR-008 đến BR-015 có unit test; năm nguyên nhân cộng đúng; dự báo chỉ dùng ngày lễ đã biết trước | Pass |
| IV. Người quyết định | Đề xuất trong kỳ không sửa kế hoạch; quyền kiểm tra ở server cho hai hàm mới | Pass |
| V. Bằng chứng | `evidence.md` ghi lệnh, kết quả và điều chưa kiểm | Pass |

Hai phương pháp dự báo vẫn là PPC-WLS và Seasonal Naive. Ngày lễ chỉ là biến lịch mới của PPC-WLS (FR-018), không phải phương pháp mới.

## Design

| Câu chuyện | `engine/` | `services/`, `api.py` | Trang |
|---|---|---|---|
| US5 Dữ liệu | `demo/synthetic_demand.py` v2 | `demo/seed.py`: lịch, bậc giá, hao hụt, trễ giao | – |
| US6 Tồn an toàn | `production.safety_stock`, `forecasting.window_error` | `plan._production`, `api.set_safety_rule` | Công thức, nút đổi cách tính |
| US7 Giờ máy | `production.level` (quét lùi, tối đa 28 ngày), `capacity.simulate` theo danh sách công đoạn trước | `plan.approved_load`, `masters.product_structure` | Làm sớm, giờ thiếu |
| US8 Mua hàng | `purchasing.requirements(safety)`, `purchasing.compare(breaks)` | `masters.price_breaks`, `masters.on_time_rates`, `masters.safety_stock` | Cột tồn an toàn, bậc giá, nguồn tỷ lệ đúng hẹn |
| US9 Không đều | `forecasting.demand_pattern`, `weeks`, biến ngày lễ | `masters.public_holidays` | Kiểu nhu cầu, dự báo tuần |
| US10 Giá thành | `costing.explain(lost)` | `cost._entries` | Nguyên nhân hao hụt, tăng ca chưa ghi |
| US11 Trong kỳ | `forecasting.run` cho phần còn lại | `services/tracking.py`, `api.period_tracking` | Mục "Kỳ này đến nay" |
| FR-021 | – | `api._note` (Comment loại Info) | Ô lý do |

## Upgrade

`patches/v011_existing_plans.py` (post model sync) đặt mọi kế hoạch có sẵn về `safety_method = Days of sales`, mức phục vụ 95%. Kế hoạch cũ không
có lịch từng ngày của lô; `plan.lot_days` chia đều số lượng trên các ngày làm việc như Feature 010.

## Complexity Tracking

Không có. San tải là quy tắc dời về trước, không phải bộ tối ưu. Không có hàng đợi nền: 200 sản phẩm tính xong trong 37 giây.
