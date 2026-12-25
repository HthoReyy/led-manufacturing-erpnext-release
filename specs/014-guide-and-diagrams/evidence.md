# Bằng chứng kiểm tra

**Ngày**: 2026-12-25. Từ `6baa7c9`. Phần hướng dẫn và sơ đồ không đổi mã của app; bốn điều sửa sau đó ở mục cuối. Site `led-plan-demo.localhost`, dữ liệu nạp ngày 24/12/2026.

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

## Tìm thấy khi viết hướng dẫn, đã sửa

Chủ dự án yêu cầu sửa ngày 2026-12-25. Mỗi điều được tái hiện trên trình duyệt trước khi sửa. Quy tắc nghiệp vụ và công thức không đổi.

| Điều tìm thấy | Cách sửa | Kiểm thử trên site |
|---|---|---|
| Loại bỏ hoặc hủy một Đơn mua hàng hay Lệnh sản xuất thì máy chủ cho tạo lại, nhưng trang vẫn báo đã có đơn. Đơn đã hủy cũng được cộng vào ô **Đã đặt mua** | `led_planner.js`: đơn đã hủy không còn được tính là có, giống quy tắc của `services/orders.py` | `test_a_discarded_order_is_created_again` |
| Cột **Nguồn số liệu** ghi "Thực tế đến nay" cho 7 lô đã xong nhưng có hao hụt | `services/cost.py`: lô xong khi lệnh đã hoàn thành, dừng hoặc đóng | `test_a_finished_lot_with_lost_units_is_complete` |
| Bản dịch của Frappe ghi nút Delete là "Đã cập nhật giá trị mặc định" | Ba dòng trong `translations/vi.csv` của app | `test_delete_is_translated` |
| Dữ liệu demo không có nhân viên | 10 nhân viên giả lập trong `demo/master_data.json` | `test_a_planner_starts_a_job_for_an_employee` |

| Kiểm tra sau khi sửa | Kết quả |
|---|---|
| `python specs/014-guide-and-diagrams/browser/fixes.py THƯ_MỤC` | Trước khi sửa 1/9 (dừng ở bước chọn nhân viên), sau khi sửa 13/13. Sau đó trả dữ liệu `demo` |
| Thuật toán, trên site | 52/52, 29/29 |
| Nạp lại từ lịch sử bán, như lệnh `today` | Đủ ba kế hoạch và 10 nhân viên; 29/29 kiểm thử trên site đạt với dữ liệu này |

## Chưa kiểm tra

- Chưa có người ngoài nhóm phát triển đọc và làm theo hướng dẫn.
- `guide.py` chỉ cho biết câu chữ có được nhắc tới, không cho biết lời giải thích có dễ hiểu hay không.
- Hướng dẫn mô tả chứng từ ERPNext theo phiên bản 16.54.0 và ba tài khoản demo.
