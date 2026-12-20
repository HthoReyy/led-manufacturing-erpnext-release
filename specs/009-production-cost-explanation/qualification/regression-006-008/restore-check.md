# Phục hồi và đối chiếu site 009

**Chạy**: 2026-12-20, 23:35:23–23:36:19 giờ Việt Nam · **Site**: `led-f009-demo.localhost` · **Database**: `led_f009_demo_20261220`
**Cho phép**: chủ dự án, 2026-12-20, chỉ cho database của site này.

| Bước | Kết quả |
|---|---|
| Danh tính | Site, database, mã nguồn (worktree 009), cấu hình được bảo vệ: khớp. Tài khoản database chỉ thấy một database |
| Sao lưu | `demo-before-regression.sql`, 775 bảng, SHA-256 `6c183806a3ee794d1f2cca4452afd955c8c83ea89732d16ee769aa00f67b67b3`. Lưu ở runtime riêng, ngoài Git |
| Ảnh dùng để thử | `f006-open.sql`, chụp từ chính site này, SHA-256 `1b0d3e4aef97fc5f12654a15399a9aeb94f57b58e6d73d19c3a78d0f7244ac39`. Phục hồi trước mỗi pha |
| Sau khi phục hồi demo | Checksum và số dòng 775 bảng (40.534 dòng), cấu trúc, chỉ mục, 5 đối tượng khác: giống trước |
| Xuất lại database | Giống bản sao lưu từng byte, trừ dòng ghi giờ xuất |
| Tệp | 30 tệp của site và runtime (gồm cấu hình), 341 tệp mã: giống trước |
| Ảnh chụp cũ | 6 ảnh không đổi |
| Khác trước | Bộ nhớ đệm Redis của site (cổng 16509) được xóa khi phục hồi. Nó tự tạo lại; hàng đợi trống cả trước và sau |
| Khóa, kết nối, tiến trình | Khóa ghi được mọi dòng của mọi bảng. Không có kết nối khác. Máy chủ web đã dừng |
| Phát hành Feature 003 | `led_release_enabled = false`, không có hồ sơ phát hành. Cổng phát hành từ chối: `release-gate.txt` |

Bảng `LED Operational Release` có một bản ghi trạng thái `Active`. Bản ghi này có từ hành trình 001–008, trước khi site 009 được tạo, và không đổi. Nó cho biết kế hoạch nào được chọn lần cuối; cổng cấu hình ở trên mới quyết định có phát hành được hay không.
