# Phương án site cô lập mới cho Features 006–008

**Trạng thái**: duyệt và tạo ngày 2026-12-20. Dữ liệu demo dựng lại được bằng `feature006_site_suite demo` và `forecast`.

| | Đề xuất |
|---|---|
| Site | `led-f006-demo.localhost` |
| Cơ sở dữ liệu và tài khoản | `led_f006_demo_20261221`, chỉ có quyền trên cơ sở dữ liệu này |
| Runtime | `lmd-bench/verification/f006-runtime-20261221`, ngoài Bench dùng chung |
| Cổng | Redis 16506, web 18506. Kiểm tra ngày 20/12: đang trống |
| Mã nguồn | Worktree mới `lmd-bench/feature006-008-implementation`, nhánh `006-production-execution-journey` từ checkpoint 005 |
| Dữ liệu nền | Bản đọc của `led-f005-test.localhost`, để có sẵn đề xuất mua đã lưu |
| Người dùng | Tài khoản riêng cho từng vai trò; mật khẩu sinh ngẫu nhiên trong thư mục riêng, không vào Git |

## Các bước

1. Từ chối chạy nếu tên site, cơ sở dữ liệu, runtime hoặc cổng đã tồn tại.
2. Ghi mã băm của các cấu hình site hiện có. Đọc dữ liệu nền, không ghi vào site nguồn.
3. Tạo cơ sở dữ liệu, nạp dữ liệu, đặt cờ site thử nghiệm riêng.
4. Tắt phát hành Feature 003, không sao chép hồ sơ phát hành. Tắt scheduler và email.
5. Migrate **chỉ site này** cho hai DocType mới và quyền Đọc của chúng.
6. Tạo dữ liệu demo bằng chứng từ native, trong Company và kho riêng.
7. Chụp ảnh "trước demo" của chính site này.
8. So lại mã băm cấu hình. Có khác biệt thì dừng và báo.

## Quyền cần duyệt trên site này

- Tạo, submit chứng từ native và nhập xuất kho để chuẩn bị, kiểm thử và demo.
- Phục hồi ảnh "trước demo" của **chính site này** giữa các lần diễn tập. Không phục hồi site nào khác.

## Giới hạn

- Đề xuất mua Feature 005 được gắn với site gốc. Bản sao có thể bị từ chối khi duyệt tiếp. Demo chỉ **xem** bản ghi đã lưu. Nếu bản sao không mở được, dùng ảnh hoặc mở chính site 005 ở chế độ xem.
- Lệnh tạo site cần tài khoản quản trị cơ sở dữ liệu cục bộ. Giá trị không được in ra hoặc lưu lại.
- Máy chủ cơ sở dữ liệu dùng chung với các site khác, nên chỉ chạy một bộ kiểm thử một lúc.
- Site được giữ lại sau demo. Xóa site là một quyết định riêng.
