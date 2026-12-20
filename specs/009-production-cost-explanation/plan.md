# Thiết kế kỹ thuật Feature 009

**Đặc tả**: [spec.md](spec.md) · **Hiện trạng**: [audit.md](audit.md) · **Nền**: Frappe 16.56.0, ERPNext 16.54.0
**Ủy quyền triển khai**: [owner-authorization.md](owner-authorization.md)

`P/` = `custom_apps/led_planning/led_planning/`, `D/` = `P/led_planning/`.

## 1. Luồng

```text
BOM, Workstation ──► P/adapters/cost_sources.py:bom_tree ──► P/engine/cost_standard.py ──► LED Standard Cost Baseline
Work Order, Job Card, Stock Entry, Stock Ledger ──► cost_sources.py:open_order ──► P/engine/production_cost.py ──► P/adapters/production_cost.py ──► trang Production Cost
```

| Tệp | Việc |
|---|---|
| `P/engine/cost_standard.py` | Hàm thuần: định mức từ cây BOM |
| `P/engine/production_cost.py` | Hàm thuần: giá trị đã ghi, hàng đang làm, chênh lệch, trạng thái |
| `P/adapters/cost_sources.py` | Đọc native theo tập, kiểm quyền từng chứng từ, truy công đoạn trong bán thành phẩm |
| `P/adapters/production_cost.py` | Endpoint GET của dashboard; endpoint của định mức |
| `P/services/cost_baseline.py` | Lập, duyệt, bỏ bản nháp; bảo vệ lịch sử |
| `D/doctype/led_standard_cost_baseline/` | Bản ghi định mức |
| `D/page/production_cost/` | Dashboard chỉ đọc |
| `P/public/js/work_order.js`, `production_control.js` | Nút mở dashboard |
| `P/translations/vi.csv` | Nhãn tiếng Việt của màn hình này |

## 2. Quyết định thiết kế

| # | Quyết định | Lý do | Phương án bỏ |
|---|---|---|---|
| D1 | DocType riêng, không dùng "Standard Cost" của ERPNext | Yêu cầu: không đổi định giá tồn kho | Đổi `valuation_method` |
| D2 | Lưu cả nội dung định mức dạng JSON có mã băm; khi đọc kiểm tra lại mã băm | Lịch sử không đổi khi BOM hay giá đổi | Chỉ lưu link tới BOM |
| D3 | Lập và duyệt định mức nằm ở DocType, không ở dashboard | Dashboard chỉ đọc | Nút "Lưu định mức" trên dashboard |
| D4 | Người duyệt khác người lập; khi duyệt, tính lại từ nguồn và từ chối nếu nguồn đã đổi | Constitution IV; tránh duyệt số cũ | Tự duyệt |
| D5 | Ngày hiệu lực mới phải sau mọi bản đã duyệt và không ở quá khứ | Không đổi ngầm kết quả so sánh đã xem | Cho phép lùi ngày |
| D6 | Giá trị đã ghi lấy từ `stock_value_difference`, không từ giá trên form | Vẫn đúng sau repost | Đọc `Stock Entry Detail.amount` |
| D7 | Tách riêng "kho WIP dùng chung" khỏi chênh lệch giá | Phát hiện A5 | Gộp vào chênh lệch giá |
| D8 | So với giá trị thành phẩm ERPNext đã ghi; phân bổ thêm nằm ngoài tổng này | Không cộng trùng khoản vận hành native | Tự cộng vật tư + giờ rồi gọi là giá thành |
| D9 | Từ chối toàn bộ khi thiếu quyền ở một nguồn của tổng | Tổng thiếu một phần làm lộ hoặc gây hiểu sai | Ẩn từng số |
| D10 | Bản định mức có giả định không bao giờ cho trạng thái "đủ dữ liệu"; nhãn là "Đã ghi nhận, có giả định" | Giả định không thay được chứng từ | Coi giả định là đã có nguồn |
| D11 | Truy bán thành phẩm về lệnh làm ra bằng Stock Ledger, từ lần kho hết hàng gần nhất. Nhiều nguồn có công đoạn khác nhau thì chỉ kết luận khi tất cả đã đi vào lệnh này | Không đoán theo "lệnh làm gần nhất" (cách cũ nêu nhầm lệnh cho lô B) | Dùng lệnh gần nhất |

## 3. Đọc dữ liệu và khóa

Một request GET là một giao dịch đọc REPEATABLE READ, nên mọi số thuộc cùng một thời điểm. Không `FOR UPDATE`, không khóa tên, không dùng source fencing của Feature 003.
Lập và duyệt định mức dùng một khóa tên theo Company và Item, chỉ bao bản ghi của app.

## 4. Kiểm tra Constitution

| Nguyên tắc | Bằng chứng | Trạng thái |
|---|---|---|
| I | Bốn câu hỏi quản lý rõ, một màn hình, có giới hạn | Phạm vi đã duyệt |
| II | Chỉ đọc native; bản ghi duy nhất được ghi là của app | Kiểm bằng AC-09 |
| III | BR-04, BR-08, BR-12, BR-16 chống tính trùng | Kiểm bằng AC-01, AC-03, AC-04, AC-12 |
| IV | Quyền ở máy chủ, hai người cho định mức | Kiểm bằng AC-07, AC-08 |
| V | Test số học, site cô lập, trình duyệt | Xem [evidence.md](evidence.md) |

## 5. Phục hồi

Gỡ mã là đủ cho phần đọc. DocType mới không có liên kết từ bảng native nào. Trên site cô lập phục hồi bằng `scripts/feature009_isolated/snapshot.py`.
