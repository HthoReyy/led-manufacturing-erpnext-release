# LED Manufacturing — ERPNext v16

Repository mã nguồn phục vụ khóa luận tốt nghiệp về quản lý và lập kế hoạch sản xuất đèn LED trên ERPNext v16.

Dự án kết hợp các chức năng sản xuất tiêu chuẩn của ERPNext với ứng dụng tùy chỉnh `led_planning`.

Đề cương khóa luận là tài liệu tham chiếu và cam kết học thuật lịch sử, không phải giới hạn cố định
cho phát triển sản phẩm. Mỗi tính năng mở rộng phải có giá trị đo lường được, phạm vi khả thi và
phê duyệt riêng của chủ dự án; định hướng này không tự cấp quyền triển khai hay thay đổi quy trình.

## Phạm vi chức năng

- Quản lý master data: Item, Warehouse, Workstation, Routing và BOM nhiều cấp.
- Lập kế hoạch nguyên vật liệu (MRP).
- Dự báo nhu cầu và đối chiếu dự báo theo nhiều khoảng thời gian.
- Lập kế hoạch bổ sung tồn kho Make-to-Stock (MTS).
- Production Control và các chức năng phân tích, mô phỏng.
- Kiểm thử và đánh giá thuật toán bằng dữ liệu tổng hợp.

`led_planning` là custom app duy nhất trong dự án.


## Cấu trúc repository

- `custom_apps/led_planning/`: Mã nguồn Frappe custom app.
- `led_planning/engine/`: Các thuật toán lập kế hoạch và mô phỏng.
- `led_planning/adapters/`: Tích hợp với ERPNext.
- `led_planning/tools/`: Công cụ nghiên cứu, kiểm tra và phân tích.
- `led_planning/tests/`: Automated tests.
- `led_planning/research_data/`: Research fixtures, frozen manifests và historical source snapshots.
- `scripts/`: Bootstrap master data P01, P02 và P03. P01 cũng triển khai RBAC cho cả hai quy trình.
- [`docs/ROLE_PERMISSIONS.md`](docs/ROLE_PERMISSIONS.md): Ma trận quyền, phân tách nhiệm vụ và hướng dẫn kiểm tra.

DocType, Workspace, Sidebar và các metadata liên quan nằm trong custom app.

## Yêu cầu môi trường

Ứng dụng được phát triển trên Frappe Framework v16 và ERPNext v16.

Repository này là source overlay cho một môi trường Bench có sẵn. Clone repository không tự động cài đặt Frappe, ERPNext, MariaDB, Redis hoặc tạo ERPNext site.

Python environment phải có các dependencies của Frappe/ERPNext và custom app.

## Master-data bootstrap

Thư mục `scripts/` chứa các script khởi tạo dữ liệu phục vụ quy trình sản xuất LED:

- P01: Company, UOM, cấu hình nền tảng và RBAC P0-01 đến P0-06.
- P02: Warehouse, Item và dữ liệu kinh doanh liên quan.
- P03: Workstation, Operation, Routing và BOM.

Xem [quy trình phối hợp MM và PP](docs/MM_PP_PLANNING.md) để sử dụng Demand & Material Planning và MTS Inventory Planning sau triển khai.

Trên Bench đích, đăng ký và cài app từ `custom_apps/led_planning` của release này. Vào thư mục Bench và thay `SITE` và `LED_RELEASE` bằng site và đường dẫn checkout thực tế. Với site đã cài app nhưng đang nâng phiên bản, cập nhật checkout app và chạy migrate trước P01.

```sh
bench --site "$SITE" install-app led_planning  # chỉ lần cài đầu, sau khi ERPNext đã cài
bench --site "$SITE" migrate
./env/bin/python "$LED_RELEASE/scripts/led_manufacturing_p01.py" --bench "$PWD" --site "$SITE"
./env/bin/python "$LED_RELEASE/scripts/led_manufacturing_p01.py" --bench "$PWD" --site "$SITE" --verify
```

P01 mặc định chạy cả foundation và RBAC. Dùng `--rbac-only` nếu chỉ đồng bộ quyền trên site đang có master data. `--verify` chỉ đọc và phải trả về **10 Role, 120 hàng Custom DocPerm, 3 Page/Workspace**. P01 giữ quyền của Role khác, không tạo hoặc gán user. Với site đang sử dụng, kiểm tra site đích và sao lưu trước khi migrate hoặc áp quyền. Xem [hướng dẫn deploy và verify](docs/ROLE_PERMISSIONS.md#8-triển-khai-và-verify) cho thứ tự đầy đủ.

## Kiểm thử

Các bài kiểm thử nghiên cứu không posting có thể chạy từ repository root bằng Python environment của Bench.

Thiết lập `PYTHONPATH` trỏ đến `custom_apps/led_planning`.

Các module kiểm thử nghiên cứu chính:

- `led_planning.tests.test_exp01_integrated`
- `led_planning.tests.test_exp02_confirmation`
- `led_planning.tests.test_exp03_stock_flow`
- `led_planning.tests.test_mts_simulation`

Các integration tests có thể cần ERPNext site và phải được đánh giá riêng trước khi thực thi.

Release có test RBAC, MTS, Integrated và Native Baseline. Các test E2E có fixture hiện tại nhắm đến bench/site thử nghiệm chuyên dụng. Tái tạo quyền trên site sạch chỉ cần P01 và `--verify`, không cần chạy seed giao dịch E2E.

## Dữ liệu và kết quả nghiên cứu

`research_data/` chứa dữ liệu tổng hợp, kết quả thực nghiệm EXP-01/02/03 và source snapshots lịch sử.

Frozen manifests và historical source snapshots được bảo toàn nhằm xác minh tính toàn vẹn của kết quả nghiên cứu.

Source hiện hành có thể khác với source tại thời điểm thực nghiệm.

Các kết quả mô phỏng không phải bằng chứng về hiệu quả kinh tế đã được xác nhận tại doanh nghiệp thực tế.

## Giới hạn

Hệ thống phục vụ phát triển, học tập, nghiên cứu và demo khóa luận.

Repository chưa được xác nhận sẵn sàng cho môi trường production.

Các tính năng mô phỏng không thay thế giao dịch tồn kho thực tế. Việc triển khai vận hành cần đánh giá riêng về bảo mật, phân quyền, hạ tầng và quy trình nghiệp vụ.

## Coding-agent handover

See [the handover index](docs/project-context/HANDOVER.md) for the verified local
Feature 004 state, architecture, source navigation, preservation and Claude Code
setup. Read [CLAUDE.md](CLAUDE.md) with shared [AGENTS.md](AGENTS.md) before work.
Feature 004 was accepted on 2026-12-19 for demonstration and research and is committed
locally; it is not deployed or released.
