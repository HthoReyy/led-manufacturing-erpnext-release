# Bằng chứng kiểm tra

**Ngày**: 2026-12-21. **Môi trường**: Frappe 16.56, ERPNext 16.54, Python 3.14.2, site cô lập `led-plan-demo.localhost`, dữ liệu tổng hợp.

## Lệnh và kết quả

| Kiểm tra | Lệnh | Kết quả |
|---|---|---|
| Thuật toán | `python -m unittest led_planning.tests.test_engine` | 27/27 đạt |
| Tích hợp, quyền, giá thành | `python scripts/demo_site.py test` | 17/17 đạt, mỗi test tự hoàn tác |
| Trọn luồng bằng chuột, ba người dùng | `python specs/010-quarterly-production-planning/browser/journey.py THƯ_MỤC` | 12/12 bước, không có lỗi JavaScript |
| Nạp lại dữ liệu | `restore history` rồi `seed` | Đạt |

## Tiêu chí thành công

| Tiêu chí | Kết quả |
|---|---|
| SC-001 dưới 60 giây | Tạo và tính một kế hoạch mới 92 ngày: 1,1 giây |
| SC-002 các tổng khớp | Đạt, có test cho ngày, lô, vật tư theo BOM và nguyên nhân chênh lệch |
| SC-003 dưới 10 giây | Bốn phương án: 0,3 giây. Tìm ngày bảo trì: 0,8 giây |
| SC-004 trọn luồng | Đạt, từ dự báo đến giá thành của 39 lô đã sản xuất |

## Sai số dự báo (WAPE theo ngày, 84 ngày gần nhất đã biết của mỗi kế hoạch)

| Kế hoạch | Sản phẩm | PPC-WLS | Seasonal Naive |
|---|---|---|---|
| Quý 4/2026 | Downlight 9W | **1,1%** | 4,8% |
| | Downlight 12W | **10,0%** | 26,0% |
| | Industrial Custom | **107,5%** | 153,0% |
| Quý 1/2027 | Downlight 9W | **5,2%** | 5,7% |
| | Downlight 12W | **9,5%** | 17,6% |
| | Industrial Custom | 136,3% | **124,2%** |
| Quý 2/2027 | Downlight 9W | 3,9% | **3,5%** |
| | Downlight 12W | **8,5%** | 9,6% |
| | Industrial Custom | **129,6%** | 168,3% |

PPC-WLS tốt hơn ở 7 trong 9 trường hợp. Dữ liệu là tổng hợp và chỉ có ba sản phẩm, nên bảng này không chứng minh hiệu quả ngoài thực tế.
Hàng Industrial Custom được đặt không đều; sai số theo ngày của nó rất cao với cả hai phương pháp.

## Lỗi tìm thấy khi kiểm tra và đã sửa

| Lỗi | Cách sửa |
|---|---|
| Tuần ngay sau Tết chỉ còn 1–2 ngày làm việc nên 17 lô trễ dù không có sự cố | Lô có ít nhất 5 ngày làm việc và không chung ngày với lô sau (BR-002) |
| Kế hoạch không báo thiếu giờ máy trước khi duyệt | Mô phỏng cả bản nháp, cảnh báo ở Tổng quan |
| Không xóa được đơn nháp do kế hoạch tạo | Bỏ liên kết khi xóa, theo đơn mới khi sửa đổi (`services/links.py`) |
| Nhân viên kế hoạch mở trang thì gặp hộp thoại "không có quyền" | Kiểm tra quyền không phát thông báo |
| Dữ liệu demo ghi chứng từ kho lùi ngày làm sai giá kho | Ghi theo thứ tự thời gian, thêm test giá kho độc lập |

## Đối chiếu với spec

FR-001 đến FR-011 và BR-001 đến BR-007 đều đã có trong sản phẩm. FR-009a được thêm trong lúc làm và cần chủ dự án xem khi nghiệm thu.

## Chưa kiểm tra và giới hạn

- Chưa thử nâng cấp trên site đang có dữ liệu của bản cũ, kể cả `lmd.localhost`.
- Chưa thử nhiều người bấm tạo đơn cùng một lúc. Có khóa dòng để tránh trùng, và bấm lần hai liên tiếp không tạo trùng.
- Chưa thử với danh mục hàng trăm sản phẩm.
- δ cố định 0,05; chính sách chọn lọc ở mục 3.6 của bài báo không làm vì chỉ có ba chuỗi.
- ERPNext không cho sửa chi phí tăng ca trên Lệnh sản xuất đã gửi. Áp dụng tăng ca sau khi gửi thì khoản này không tự vào giá thành thực tế.
- Kế hoạch coi các công đoạn đi nối tiếp nhau, kể cả khi hai bán thành phẩm có thể làm song song.
