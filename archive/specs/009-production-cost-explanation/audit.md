# Kiểm tra hiện trạng trước Feature 009

**Ngày**: 2026-12-20 · **Nguồn**: mã ERPNext 16.54.0 trong Bench và dữ liệu của `led-f009-demo.localhost`, bản sao của trạng thái cuối hành trình 001–008.
Mọi số dưới đây đọc trực tiếp từ bảng native. Dữ liệu demo là dữ liệu tổng hợp.

## 1. Vị trí làm việc

| | |
|---|---|
| Nền mã | `229b0f7`, nhánh `006-production-execution-journey`, cây làm việc sạch |
| Worktree 009 | `lmd-bench/feature009-implementation`, nhánh `009-production-cost-explanation` |
| Vì sao tách worktree | Site bằng chứng `led-f006-demo` trỏ thẳng vào worktree 006–008. Sửa mã ở đó làm mất hiệu lực bản chứng nhận đang chờ nghiệm thu |
| Site 009 | `led-f009-demo.localhost`, cơ sở dữ liệu và redis riêng, cổng 18509, phát hành Feature 003 tắt |

## 2. Bốn loại giá trị thường bị gọi chung là "giá vật tư"

| Loại | Nguồn native | Ví dụ tản nhiệt | Dùng để làm gì |
|---|---|---:|---|
| Giá đặt mua | `Purchase Order Item.base_net_rate` | 38.000 | Tham khảo |
| Giá trị nhập kho | `Purchase Receipt Item.valuation_rate`, Stock Ledger | 38.000 | Tham khảo |
| Giá trị xuất dùng | `Stock Ledger Entry.stock_value_difference` của phiếu tiêu hao | **1.000** ở lệnh B | Chi phí vật tư đã ghi nhận |
| Giá trị thành phẩm | Stock Ledger dòng thành phẩm của phiếu Manufacture | 7.271,875 mỗi chiếc 12W | Giá trị đã ghi nhận của lô |

## 3. Phát hiện ảnh hưởng thiết kế

| # | Quan sát | Hệ quả |
|---|---|---|
| A1 | Mỗi Workstation chỉ có một thành phần chi phí "Labor and Utilities" (42.000–72.000 đồng/giờ) | Dữ liệu native **không tách** được nhân công, giờ máy, khấu hao. Phải hiện là một khoản gộp, trừ khi người lập định mức khai cách tách và nguồn |
| A2 | Giờ Job Card nhân đơn giá giờ là cách ERPNext tính chi phí vận hành. Không có bảng lương hay chứng từ khấu hao | Gọi là "chi phí ước tính theo giờ thực", không gọi là nhân công thực tế |
| A3 | Không có chứng từ nào về chi phí sản xuất chung, lưu kho sau sản xuất, bán hàng | Hiện "chưa đủ dữ liệu", không điền 0 |
| A4 | Phần lớn tồn đầu kỳ demo nhập với giá danh nghĩa 1.000 đồng, trong khi giá trong BOM là 5.000–75.360 đồng | Chênh lệch giá vật tư của lệnh B và C rất lớn và **không có ý nghĩa kinh tế**. Phải cảnh báo, và cần một lô khác để minh họa |
| A5 | Lệnh B được chuyển 320 tản nhiệt giá 38.000 nhưng 100 chiếc tiêu hao được ghi 1.000. Kho WIP dùng chung, FIFO lấy lớp hàng còn lại của lệnh C trước | Chênh lệch này không phải do giá mua và không phải do lệnh B. Phải hiện thành một dòng riêng |
| A6 | Khi Job Card ghi 320 chiếc và mới nhập 100, ERPNext chỉ đưa 100/320 chi phí vận hành vào thành phẩm (27.187,5 trên 87.000) | Phần native này đúng. Phần 59.812,5 còn lại thuộc hàng đang làm |
| A7 | Nếu chưa có Job Card nào hoàn thành, ERPNext đưa chi phí vận hành **kế hoạch** vào giá trị thành phẩm. Nếu Job Card đã submit nhưng không ghi giờ, ERPNext **không cộng gì** và giá trị thành phẩm bị thấp (đã thử trên site cô lập) | Phải nhận ra cả hai. Ghi là "kế hoạch" hoặc "chưa đủ dữ liệu", không coi là thực tế |
| A8 | Giờ Job Card demo là 30 phút mỗi công đoạn cho cả 320 chiếc, so với định mức 80–240 phút | Dữ liệu tổng hợp; chênh lệch thời gian của B chỉ để minh họa cách tính |
| A9 | `BOM.rm_cost_as_per = Price List`, bán thành phẩm lấy giá BOM con. Bán thành phẩm mang cả vật tư và công đoạn cấp dưới | Với lệnh dùng BOM một cấp, bán thành phẩm là **một dòng**. Vật tư cấp dưới thuộc lệnh đã làm ra nó, không cộng lại |
| A10 | Có 30 yêu cầu Repost ở trạng thái Queued, đều thuộc kho "Stores", không thuộc kho của các lệnh demo. Bộ lập lịch tắt | Chỉ cảnh báo khi repost đụng vật tư và kho của lệnh đang xem |
| A11 | Định giá FIFO; `material_consumption = 0`; chi phí sửa chữa không đưa vào thành phẩm; sổ cái kế toán kho bật | Dashboard đọc Stock Ledger, không tự tính lại giá trị tồn |

## 4. Nguồn nào được gọi là "đã ghi nhận"

| Khoản | Kết luận |
|---|---|
| Vật tư tiêu hao, thành phẩm nhập | Đã ghi nhận, theo Stock Ledger |
| Chi phí công đoạn trong thành phẩm | Đã ghi nhận, nhưng là **ước tính** (giờ × đơn giá) |
| Tách nhân công / máy / khấu hao | Giả định, khi người lập định mức có khai |
| Chi phí sản xuất chung ngoài đơn giá giờ | Chưa đủ dữ liệu; hoặc phân bổ theo quy tắc khai trong định mức, nằm ngoài giá trị kho |
| Lưu kho sau sản xuất, bán hàng, hao hụt bất thường | Không có nguồn; liệt kê riêng, không cộng |

Vì vậy dashboard dùng tên **"giá trị đã ghi nhận + khoản ước tính"** và không có trạng thái nào tên là "giá thành thực tế đầy đủ".
