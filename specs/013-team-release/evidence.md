# Bằng chứng kiểm tra

**Ngày**: 2026-12-24. **Nhánh**: `013-team-release`, từ `012-theory-alignment` (`a795433`). Phép tính không đổi so với Feature 012. Phần đổi: dữ liệu demo dài hơn,
script của bản demo, Docker, sơ đồ, tài liệu, và một lỗi tạo trùng đơn được sửa.

## Trên máy phát triển

Môi trường: Frappe 16.56.0, ERPNext 16.54.0, Python 3.14.2, MariaDB 10.11.19, arm64, site `led-plan-demo.localhost`, dữ liệu nạp ngày 24/12/2026.

| Kiểm tra | Lệnh | Kết quả |
|---|---|---|
| Thuật toán | `python scripts/demo_site.py test engine` | 52/52 đạt (Feature 012: 51; thêm một test: lịch sử dài hơn bắt đầu bằng đúng các ngày cũ) |
| Trên site | `python scripts/demo_site.py test` | 25/25 đạt, tự hoàn tác |
| Trọn luồng trên trình duyệt | `python specs/012-theory-alignment/browser/journey.py THƯ_MỤC` | 16/16 bước, không có lỗi JavaScript, 34 giây; sau đó trả dữ liệu `demo` |
| Hai người cùng tạo đơn, qua HTTP (NFR-003) | `python specs/013-team-release/checks/two_people.py` | Đạt: 17 Đơn mua hàng và 39 Lệnh sản xuất, người thứ hai tạo 0 |
| Người thứ hai có dữ liệu cũ (NFR-003) | `python specs/013-team-release/checks/late_reader.py`, và thêm `strict` để dùng quy tắc của MariaDB 11.6 trở lên | Trước khi sửa: tạo trùng 17 và 39. Sau khi sửa: 0 và 0, ở cả hai chế độ |
| Lịch sử 48 tháng so với 42 tháng (FR-031) | So từng dòng | 3.831 dòng đầu giống hệt |
| Nạp dữ liệu vào ngày khác (SC-013) | `python specs/013-team-release/checks/other_day.py NGÀY` | Đạt với 20/01, 10/03, 15/06 và 10/11/2027: đủ ba kế hoạch, không tồn kho âm, không lô trễ, không còn chứng từ định giá lại chờ xử lý |
| BPMN (SC-014) | `python scripts/bpmn/build.py --check`; `bpmn-moddle`, `bpmnlint` (bộ quy tắc recommended), `bpmn-js` trong Chromium | 11 tệp: 0 cảnh báo khi đọc, 0 lỗi lint, hiện đúng |
| Sơ đồ Mermaid trong bản thiết kế | Vẽ bằng Mermaid trong Chromium | 5/5 vẽ được |
| Liên kết trong tài liệu (SC-015) | Đối chiếu mọi liên kết tương đối và mục được trỏ tới, trừ `archive/` | 40 tệp, 156 liên kết, không có liên kết hỏng |
| Danh mục tham khảo | Đọc `docs/THAM_KHAO.bib` bằng `bibtexparser`; so năm, tập, trang, tên bài với mục 7 của `CO_SO_LY_THUYET.md` | 49 mục đọc được; 42 bài có DOI khớp với danh mục |
| Mật khẩu và thông tin riêng (FR-033) | Tìm 11 giá trị riêng trong mọi đối tượng Git sắp đẩy lên | Không có |

Khi nạp dữ liệu từ tháng 6/2027 trở đi, quý đã duyệt có nhiều vật tư về trễ và thiếu giờ máy hơn, vì nhu cầu giả lập năm 2027 cao hơn. Đây là tình huống hợp lệ
để trình bày, nhưng khác với ảnh trong tài liệu.

## Trên một máy sạch của GitHub (SC-012)

Lượt chạy [51646820157](https://github.com/HthoReyy/led-manufacturing-erpnext-release/actions/runs/51646820157), commit `b41764a`, Ubuntu amd64, chỉ có Docker và mã của repo.
Môi trường trong container: Frappe 16.55.2, ERPNext 16.54.0, Python 3.14.10, MariaDB 11.8.10, LightGBM 4.7.0.

| Bước | Kết quả |
|---|---|
| Từ `docker compose up -d --build` đến khi trang trả lời | 5 phút 27 giây, gồm tải image, tạo site và nạp dữ liệu. Mạng của thành viên nhóm chậm hơn thì lâu hơn |
| Đăng nhập, mở danh sách kế hoạch và trang | Đạt, đủ ba kế hoạch |
| Thuật toán | 52/52 |
| Trên site | 25/25 |
| Hai người cùng tạo đơn (`late_reader.py`, `two_people.py`) | Đạt: 16 Đơn mua hàng và 39 Lệnh sản xuất, người thứ hai tạo 0 |
| Trả dữ liệu `demo`, khởi động lại | Đạt, 23 giây |
| Nạp lại cho hôm nay (`demo today`) | Đạt, 84 giây |

Dữ liệu dựng ra so với máy phát triển (arm64). Hai kế hoạch đã duyệt giống hệt. Kế hoạch nháp khác một chút vì ngày lập là 25/12/2026 theo giờ Việt Nam, thay vì 24/12:

| Kế hoạch | Dự kiến bán | Sản lượng | Tiền mua |
|---|---|---|---|
| Quý 4/2026 | 2.772, giống | 2.787, giống | 646.139.000 ₫, giống |
| Quý 1/2027 | 2.660, giống | 2.647, giống | 585.558.000 ₫, giống |
| Quý 2/2027, nháp | 2.431 (máy phát triển: 2.423) | 2.369 (2.370) | 532.794.000 ₫ (531.333.000 ₫) |

## Lỗi tìm thấy và đã sửa

| Lỗi | Cách sửa |
|---|---|
| Image ERPNext không có nhóm `frappe`, nên bước tạo thư mục dữ liệu thất bại | `chown frappe:` dùng nhóm chính của người dùng |
| Image ERPNext để tệp giao diện đã dựng ở `frappe-bench/assets`, không ở `sites/assets` | `demo_site.py` tìm ở cả hai nơi |
| **Hai người cùng tạo đơn vẫn có thể ra đơn trùng.** Cơ sở dữ liệu cho mỗi yêu cầu thấy dữ liệu của lần đọc đầu tiên, nên yêu cầu đến sau không thấy đơn vừa tạo, dù đã chờ khóa | `services/orders.py` đọc kế hoạch, dòng con và trạng thái đơn bằng truy vấn có khóa; nếu cơ sở dữ liệu báo dữ liệu đã đổi thì đọc lại từ đầu. Hai phép thử ở trên |
| Nạp lịch sử bán bằng ba tiến trình song song thất bại trên MariaDB 11.8: các tiến trình tranh nhau bộ đếm số chứng từ (lỗi 1020) | Nạp bằng một tiến trình. Một đơn mất khoảng 0,03 giây, nên song song không cần thiết |
| README trỏ đến sơ đồ BPMN cũ đã bị thay | README viết lại, trỏ đến `docs/bpmn/` |
| Bốn tài liệu tham khảo ghi "chưa xác nhận được DOI" | Tìm được DOI trên doi.org và ghi vào danh mục |

## Chưa kiểm tra và giới hạn

- **Chưa chạy trên Windows và macOS thật.** Máy phát triển không có Docker, nên bản Docker chỉ được kiểm trên Linux amd64 của GitHub. Image có cả bản arm64 cho máy Mac dùng chip Apple,
  nhưng chưa được chạy thử.
- Trình duyệt chưa được điều khiển trên bản Docker; ở đó chỉ kiểm đăng nhập, API và kiểm thử trên site. Hành trình 16 bước chạy trên máy phát triển.
- Trên MariaDB 11.8, **một người** đăng nhập hai lần cùng một lúc có thể bị Frappe trả lỗi 500 ở lần thứ hai; đăng nhập lại là được. Đây là phần của Frappe, app không sửa.
- Máy phát triển dùng MariaDB 10.11.19, bản Docker dùng 11.8. Từ Feature 013, cả hai đều được kiểm thử.
- Dữ liệu demo hết vào 31/12/2027.
- Bản Docker là để trình bày trên máy cá nhân, không phải cấu hình vận hành thật.
- Chủ dự án chưa nghiệm thu.

## Dọn `archive/` ngày 25/12/2026

Chủ dự án yêu cầu chỉ giữ phần quan trọng. `archive/` giảm từ 522 còn 34 tệp, từ 32 MB còn 1,5 MB: giữ BPMN của ERPNext gốc và kết quả tóm tắt của ba thí nghiệm cũ.
Mã của sản phẩm không đổi. Phần đã gỡ vẫn ở commit `6727e61`. Kiểm tra lại liên kết: 40 tệp, 156 liên kết, không có liên kết hỏng.
