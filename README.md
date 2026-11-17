# LED Manufacturing — ERPNext v16

Repository mã nguồn phục vụ khóa luận tốt nghiệp về quản lý và lập kế hoạch sản xuất đèn LED trên ERPNext v16.

Dự án kết hợp các chức năng sản xuất tiêu chuẩn của ERPNext với ứng dụng tùy chỉnh `led_planning`.

## Phạm vi chức năng

- Quản lý master data: Item, Warehouse, Workstation, Routing và BOM nhiều cấp.
- Lập kế hoạch nguyên vật liệu (MRP).
- Dự báo nhu cầu và đối chiếu dự báo theo nhiều khoảng thời gian.
- Lập kế hoạch bổ sung tồn kho Make-to-Stock (MTS).
- Production Control và các chức năng phân tích, mô phỏng.
- Kiểm thử và đánh giá thuật toán bằng dữ liệu tổng hợp.

`led_planning` là custom app duy nhất trong dự án.

Stock Reservation tùy chỉnh và `led_receipt_guard` không thuộc phạm vi triển khai.

## Cấu trúc repository

- `custom_apps/led_planning/`: Mã nguồn Frappe custom app.
- `led_planning/engine/`: Các thuật toán lập kế hoạch và mô phỏng.
- `led_planning/adapters/`: Tích hợp với ERPNext.
- `led_planning/tools/`: Công cụ nghiên cứu, kiểm tra và phân tích.
- `led_planning/tests/`: Automated tests.
- `led_planning/research_data/`: Research fixtures, frozen manifests và historical source snapshots.
- `scripts/`: Bootstrap master data P01, P02 và P03.

DocType, Workspace, Sidebar và các metadata liên quan nằm trong custom app.

## Yêu cầu môi trường

Ứng dụng được phát triển trên Frappe Framework v16 và ERPNext v16.

Repository này là source overlay cho một môi trường Bench có sẵn. Clone repository không tự động cài đặt Frappe, ERPNext, MariaDB, Redis hoặc tạo ERPNext site.

Python environment phải có các dependencies của Frappe/ERPNext và custom app.

## Master-data bootstrap

Thư mục `scripts/` chứa các script khởi tạo dữ liệu phục vụ quy trình sản xuất LED:

- P01: Company, UOM và các cấu hình nền tảng.
- P02: Warehouse, Item và dữ liệu kinh doanh liên quan.
- P03: Workstation, Operation, Routing và BOM.

Các script phải được kiểm tra trước khi thực thi trên site thử nghiệm phù hợp.

Không chạy bootstrap, migration hoặc restore trên site chứa dữ liệu cần bảo toàn.

## Kiểm thử

Các bài kiểm thử nghiên cứu không posting có thể chạy từ repository root bằng Python environment của Bench.

Thiết lập `PYTHONPATH` trỏ đến `custom_apps/led_planning`.

Các module kiểm thử nghiên cứu chính:

- `led_planning.tests.test_exp01_integrated`
- `led_planning.tests.test_exp02_confirmation`
- `led_planning.tests.test_exp03_stock_flow`
- `led_planning.tests.test_mts_simulation`

Các integration tests có thể cần ERPNext site và phải được đánh giá riêng trước khi thực thi.

## Dữ liệu và kết quả nghiên cứu

`research_data/` chứa dữ liệu tổng hợp, kết quả thực nghiệm EXP-01/02/03 và source snapshots lịch sử.

Frozen manifests và historical source snapshots được bảo toàn nhằm xác minh tính toàn vẹn của kết quả nghiên cứu.

Source hiện hành có thể khác với source tại thời điểm thực nghiệm.

Các kết quả mô phỏng không phải bằng chứng về hiệu quả kinh tế đã được xác nhận tại doanh nghiệp thực tế.

## Giới hạn

Hệ thống phục vụ phát triển, học tập, nghiên cứu và demo khóa luận.

Repository chưa được xác nhận sẵn sàng cho môi trường production.

Các tính năng mô phỏng không thay thế giao dịch tồn kho thực tế. Việc triển khai vận hành cần đánh giá riêng về bảo mật, phân quyền, hạ tầng và quy trình nghiệp vụ.
