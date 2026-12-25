# Bằng chứng kiểm tra

**Ngày**: 2026-12-25. Từ `6baa7c9`. Mã của app không đổi. Site `led-plan-demo.localhost`, dữ liệu nạp ngày 24/12/2026.

| Kiểm tra | Lệnh | Kết quả |
|---|---|---|
| Câu chữ của trang có trong hướng dẫn (SC-016) | `python specs/014-guide-and-diagrams/checks/guide.py` | 343 câu chữ, 0 thiếu. Lần chạy đầu thiếu 48; đã bổ sung bảng "Câu ghi chú trên từng trang" |
| Số trong ảnh được giải thích (SC-016) | Cùng lệnh | 40 ảnh, 240 số, 0 thiếu |
| Sơ đồ (SC-017) | `python scripts/diagrams.py` với Mermaid 13.0.0 | 36 sơ đồ, 0 lỗi; đã xem từng ảnh |
| Liên kết (SC-018) | Đối chiếu mọi liên kết tương đối và mục được trỏ tới, trừ `archive/` | 43 tệp, 286 liên kết, không có liên kết hỏng |
| Sơ đồ trên GitHub (SC-017) | Mở trang công khai của `b8cd95c` bằng Chromium | 36/36 vẽ được: 31 ở `SO_DO.md`, 5 ở `THIET_KE_HE_THONG.md`. Khi làm bộ xử lý chậm đi 4 lần, 6 sơ đồ của `SO_DO.md` vẽ không kịp; đầu trang đó có ghi cách xử lý |
| Ảnh trong hướng dẫn trên GitHub | Như trên | 43/43 ảnh tải được: 40 ảnh đánh số và 3 hình khác |
| Máy sạch của GitHub, `b8cd95c` | Lượt chạy [51751319254](https://github.com/HthoReyy/led-manufacturing-erpnext-release/actions/runs/51751319254) | Đạt mọi bước, 8 phút 18 giây |
| BPMN | `python scripts/bpmn/build.py --check` | 11 tệp, đạt |
| Thuật toán | `python -m unittest led_planning.tests.test_engine` | 52/52 đạt |
| Trên site | `python scripts/demo_site.py test` | 25/25 đạt, tự hoàn tác |
| Thông tin riêng | Tìm mật khẩu, khóa của site và email trong các tệp mới và tệp đổi | Không có |

Các câu về quyền, hao hụt trên Thẻ công việc, đóng kế hoạch, kho bị từ chối và đơn bị loại bỏ trong hướng dẫn được đối chiếu với mã hoặc chạy thử trên site rồi hoàn tác.

Tám ảnh cũ trong `docs/images/` được thay bằng ảnh có đánh số trong `docs/images/huong-dan/`. Ảnh cũ mà evidence của Feature 012 nhắc tới còn trong lịch sử Git ở `6baa7c9`.

## Tìm thấy khi viết hướng dẫn, chưa sửa

| Điều tìm thấy | Ảnh hưởng | Trong hướng dẫn |
|---|---|---|
| Loại bỏ hoặc hủy một Đơn mua hàng hay Lệnh sản xuất thì máy chủ cho tạo lại, nhưng trang vẫn báo đã có đơn và không hiện nút. Đơn đã hủy cũng được cộng vào ô **Đã đặt mua** | Người dùng tưởng vật tư đã được đặt | Hướng dẫn xóa đơn nháp hoặc sửa đổi đơn đã hủy, thay vì loại bỏ |
| Cột **Nguồn số liệu** ghi "Thực tế đến nay" cho lô đã xong nhưng có hao hụt | Người dùng tưởng lô còn đang làm | Có ghi chú |
| Bản dịch tiếng Việt của Frappe ghi nút xóa trong menu ⋯ là "Đã cập nhật giá trị mặc định" | Khó tìm nút xóa | Có ghi chú |
| Dữ liệu demo không có hồ sơ nhân viên | Không dùng được nút **Bắt đầu công việc** trên Thẻ công việc | Ghi giờ ở thẻ **Nhật ký thời gian** |

## Chưa kiểm tra

- Chưa có người ngoài nhóm phát triển đọc và làm theo hướng dẫn.
- `guide.py` chỉ cho biết câu chữ có được nhắc tới, không cho biết lời giải thích có dễ hiểu hay không.
- Hướng dẫn mô tả chứng từ ERPNext theo phiên bản 16.54.0 và ba tài khoản demo.
