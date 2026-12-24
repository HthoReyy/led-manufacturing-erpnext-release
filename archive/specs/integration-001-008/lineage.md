# Liên kết thực sự giữa dự báo, kế hoạch, mua hàng và sản xuất

Tài liệu này nói đúng mức liên kết mà hệ thống lưu. Không suy rộng hơn.

## 1. Chuỗi danh tính được lưu

```
LED Forecast Version ──(snapshot của kế hoạch ghi tên phiên bản)── LED MRP Run
LED MRP Run
  └ nhu cầu "Sales Order:<SO>:<dòng>" hoặc "Forecast:<phiên bản>" ── mã nhu cầu
      └ dòng đề xuất mua ── LED Procurement Proposal (005, quyết định mua)
      └ dòng đề xuất mua đã duyệt ── LED Replenishment Claim ── Material Request
           └ dòng Purchase Order (material_request_item) ── dòng Purchase Receipt (purchase_order_item) ── Stock Ledger Entry
Sales Order ── Production Plan ── Work Order (sales_order, production_plan) ── Job Card, Stock Entry ── Stock Ledger Entry
```

Hai nhánh gặp nhau ở **Sales Order**: nhu cầu trong kế hoạch MRP ghi tên Sales Order và dòng, còn Work Order native ghi
Sales Order mà nó phục vụ. Vì vậy có thể đi từ Work Order về kế hoạch, dự báo và chứng từ mua đã được lập *cho đơn hàng đó*.

## 2. Những gì không có

- **Không có liên kết trực tiếp từ Forecast Version sang Work Order.** Phiên bản dự báo được biết qua kế hoạch MRP. Trong kế
  hoạch đó, đơn hàng thay thế một phần dự báo cùng ngày; hệ thống lưu số lượng bị thay thế.
- **Không có liên kết vật lý từ dòng Purchase Receipt sang Work Order.** Tồn kho là chung. Số tản nhiệt đã nhập được dùng theo
  Item, kho và sổ kho. Thứ tự ưu tiên của Feature 006 là kết quả phân tích, không phải giữ chỗ trong ERPNext.
- Lệnh không có Sales Order (lệnh C trong dữ liệu demo) không truy được; giao diện nói rõ điều này.
- Một phần nhu cầu của kế hoạch đến từ dự báo của những ngày chưa có đơn hàng. Phần mua cho nhu cầu đó truy được tới phiên
  bản dự báo, nhưng không thuộc đơn hàng hay lệnh nào.

## 3. Cầu nối đã làm

`adapters/planning_origin.py: get_origin(work_order)`, nút **Planning Origin** trong bảng Materials của Production Control.

- Chỉ đọc. Không tạo, không sửa, không submit chứng từ; không thêm DocType, trường hay bảng; không sửa ERPNext core.
- Dành cho System Manager, Manufacturing Manager, LED Production Planner và LED Production Manager. Người dùng phải đọc được Work Order.
  Chứng từ nào người dùng không được đọc thì tên bị ẩn.
- Trạng thái trả về: `Planned`, `No customer order`, `No released purchase`, `Hidden`.

Phương án đã loại: thêm trường Forecast Version vào Work Order. Cách đó buộc sửa quy trình tạo lệnh native và sẽ ghi một
liên kết mà kế hoạch không thực sự quyết định, vì Work Order được lập từ đơn hàng.

## 4. Ví dụ đã chạy

Lệnh B `MFG-WO-2026-00003` ← Production Plan `MFG-PP-2026-00001` ← Sales Order `SAL-ORD-2026-01071`. Nhu cầu 320 tản nhiệt của đơn này
nằm trong kế hoạch `LED-MRP-00135`, lập từ dự báo `LED-FC-00134`. Đơn đã thay 13 chiếc của dự báo ngày 28/12. Mua qua đề xuất `LED-PP-00096`,
Material Request `MAT-MR-2026-00070`, Purchase Order `PUR-ORD-2026-00052`, Purchase Receipt `MAT-PRE-2026-00016`.
Ảnh: [38-planning-origin](browser/screenshots/38-planning-origin.png).

Trong tổng 776 tản nhiệt của kế hoạch, 720 phục vụ hai đơn hàng và 56 phục vụ dự báo của những ngày chưa có đơn.
