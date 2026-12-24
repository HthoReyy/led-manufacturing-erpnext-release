# Implementation Plan: Căn chỉnh theo cơ sở lý thuyết

**Branch**: `012-theory-alignment` (từ `011-planning-depth`) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)
**Design approval**: Chủ dự án yêu cầu rà soát và cho phép sửa mã trong cùng tin nhắn ngày 2026-12-24 (xem cuối spec)

## Summary

Năm bước, chứng từ và quyền giữ nguyên. Mỗi quy tắc lệch nguồn được sửa trong `engine/`, có unit test. Các số mới (sai số 14 ngày, chi phí giữ hàng)
là trường mới trên `LED Plan` và `LED Plan Item`. Tài liệu `docs/CO_SO_LY_THUYET.md` đối chiếu từng quyết định với nguồn.
Không thêm DocType, phương pháp dự báo hay thư viện.

## Technical Context

**Language/Version**: Python 3.14, Frappe 16, ERPNext 16. NumPy đã có sẵn (phân vị).
**Storage**: `LED Plan.holding_rate` (Percent, mặc định 20); `LED Plan Item.wape_ppc_p`, `wape_naive_p` (sai số 14 ngày). `safety_basis` (JSON có sẵn)
lưu τ, phân vị của sản phẩm, của nhóm, trọng số, số thời điểm. Patch `v012_holding_rate` đặt 20% cho kế hoạch có sẵn.
**Testing**: unit test `engine/`; test tích hợp trên site demo, tự hoàn tác; script quy mô, đồng thời, nâng cấp; hành trình trình duyệt.
**Constraints**: chỉ tạo chứng từ nháp; không sửa lõi; kế hoạch đã duyệt giữ số đã lưu; chỉ site `led-plan-demo.localhost`.

## Constitution Check

| Principle | Evidence and design decision | Status |
|---|---|---|
| I. Câu hỏi của chủ dự án | Mỗi thay đổi làm đúng hơn câu trả lời của một bước sẵn có; tài liệu trả lời câu hỏi về cơ sở lý thuyết | Pass |
| II. ERPNext giữ chứng từ | Bậc giá vẫn là Pricing Rule; dòng đơn mua ghi giá niêm yết và chiết khấu để ERPNext tự áp đúng bậc | Pass |
| III. Số đúng, truy vết được | Quy tắc mới có unit test; dự báo vẫn chỉ dùng dữ liệu trước ngày lập; sai số tại 12 thời điểm hiệu chỉnh nằm trước giai đoạn kiểm chứng | Pass |
| IV. Người quyết định | Chi phí giữ hàng, mức phục vụ và các giả định hiện trên trang và đổi được; nghiệm thu thuộc chủ dự án | Pass |
| V. Bằng chứng | `evidence.md` ghi lệnh, kết quả và điều chưa kiểm | Pass |

Hai phương pháp dự báo vẫn là PPC-WLS và Seasonal Naive.

## Design

| Quy tắc | `engine/` | `services/`, `api.py` | Trang |
|---|---|---|---|
| BR-008 | `forecasting._calibrate` trả thêm sai số 14 ngày tại 12 thời điểm; `forecasting.naive_residuals`; `production.safety_stock(errors, group)` | `plan._production` gom sai số theo kiểu nhu cầu | `safety_text`: công thức (5) với từng số |
| Sai số 14 ngày | `forecasting.run`: 11 lần xem xét hằng tuần, `wape_protection`; `evaluate=False` cho theo dõi trong kỳ | `plan._forecast` | `error_tile` |
| BR-009 | `production.reach`; `production.level(days=...)`, giờ thiếu đếm sau khi san tải | `plan._production` | Chú thích của mục Lô sản xuất |
| BR-010 | `purchasing.compare(holding, hold_days)` | `plan.hold_days`, `plan.supplier_options` | Hộp thoại so sánh nhà cung cấp |
| BR-012 | – | `masters.on_time_estimate`, `masters.supplier_offers` | Cột Đúng hẹn: "nhập tay a%, k/n lần giao đúng hạn" |
| BR-013 | `forecasting.demand_pattern` (`MIN_POSITIVE = 20`) | – | Giải thích "Chưa rõ" |
| BR-016 | `capacity.simulate` (`OVERTIME_SHARE`, `OVERTIME_MONTH`) | `control.overtime_limit`, `_event`, `_overtime`; `api` bỏ giới hạn 12 giờ | Mô tả của hai ô giờ tăng ca |
| FR-027 | – | `orders.create_purchase_orders`: giá niêm yết và chiết khấu; `demo/seed.py`: độ ưu tiên của bậc giá | – |

`demo/seed.py` còn ghi sổ lô của hai quý theo một thứ tự ngày chung, và tăng giá nhôm trên giá niêm yết, giữ chiết khấu của bậc.

## Upgrade

`patches/v012_holding_rate.py` (post model sync) đặt `holding_rate = 20` cho mọi kế hoạch có sẵn. Kế hoạch tính trước 012 giữ `safety_basis` cũ;
trang nhận ra (không có τ) và hiện cách tính z × σ cho đến khi tính lại. Sai số 14 ngày của chúng để trống; trang dùng sai số theo ngày và tuần.

## Complexity Tracking

Không có. Công thức (5) là hai phân vị và một trung bình có trọng số. San tải vẫn là quy tắc dời về trước, chỉ đổi giới hạn. Tỷ lệ đúng hẹn là một phân số.
