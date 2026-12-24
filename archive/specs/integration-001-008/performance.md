# Hiệu năng của hành trình tích hợp 001–008

Site cô lập `led-f006-demo.localhost`, ngày 2026-12-20, một máy phát triển (10 nhân, RAM 8 GB), MariaDB 10.11,
REPEATABLE READ. Mỗi số là **một lần chạy**, một người dùng, không có tải song song. Đây không phải kiểm định tải
và không chứng minh hệ thống sẵn sàng vận hành hằng ngày.

Quy mô dữ liệu: khoảng 1 070 Sales Order, 41 kế hoạch MRP mà Planner đọc được, 68 Material Request cũ đã phát hành và
đã nhận đủ hàng, khoảng 27 000 dòng nguồn được khoá trong mỗi lần phát hành.

## 1. Nguyên nhân chậm

Bản lập kế hoạch đầu tiên trên đúng phạm vi kho cần cho phát hành mất 254–269 giây. Profile của lần tính này:

- khoảng 98% thời gian nằm trong kiểm tra quyền đọc, không nằm ở khoá, phép tính MRP hay tài nguyên máy;
- 2,08 triệu truy vấn SQL (khoảng 171 giây) và 1,02 triệu lần nạp chứng từ cho một lần tính;
- mỗi Material Request cũ được truy về kế hoạch gốc của nó. Mỗi lần truy, hệ thống hỏi lại quyền đọc cùng một
  Forecast Version, cùng các kế hoạch và cùng khoảng 1 000 Sales Order.

Số chứng từ cũ làm vấn đề nặng hơn theo tích (số MR cũ × số chứng từ nguồn), nên thời gian tăng nhanh theo lịch sử.

## 2. Thay đổi

`services/planning_reads.py`: trong **một** lần tính, **một** màn hình chỉ đọc hoặc **một** lần xét quyền, câu trả lời
"được đọc" của cùng người dùng, cùng kết nối, cùng chứng từ được dùng lại.

Những điều không đổi:

- Từ chối không bao giờ được lưu; lần hỏi sau luôn hỏi lại.
- Đổi người dùng, đổi kết nối hoặc kết thúc lần tính thì không còn gì để dùng lại. Quyền bị thu hồi có hiệu lực ở lần tính kế tiếp.
- Bên trong ranh giới phát hành của Feature 003, cơ chế này tự tắt; Feature 003 giữ nguyên cơ chế riêng đã nghiệm thu.
- Không bỏ khoá nào, không nới điều kiện nào của Feature 003 và 005. Giới hạn số chứng từ của Planning Dashboard vẫn được kiểm tra trước.

Cách chứng minh: chạy cùng hàm trên cùng dữ liệu, có và không có cơ chế dùng lại, rồi so mã băm của toàn bộ kết quả.
Mọi cặp đều giống nhau cho Planner, Manager, người dùng bị giới hạn kho và thủ kho (hai vai trò sau bị từ chối ở cả hai lần).
Test đơn vị: `tests/test_planning_reads.py`.

| Thao tác | Trước (giây) | Sau (giây) |
|---|---:|---:|
| Tính kế hoạch vật tư (Planner) | 254,2 | 3,8 |
| Danh sách MRP Runs | 143,6 | 1,3 |
| Dashboard: Material Requests của kế hoạch | 119,4 | 1,4 |
| Dashboard: Claims requiring attention | 39,7 | 1,4 |
| Trang mua hàng: danh sách kế hoạch | 35,2 | 1,2 |
| Dashboard: Approved forecasts | 22,7 | 1,4 |
| Đọc lại kế hoạch vừa lưu | 10,2 | 1,5 |
| Mở form MRP Run | 10,1 | 3,8 |
| Mở form Forecast Version | 5,1 | 3,6 |
| Trang mua hàng: nhu cầu của một kế hoạch | 3,5 | 1,2 |

"Trước" ở bảng này là cùng mã nguồn với cơ chế dùng lại bị tắt trong phép đo. Số 174–395 giây của bước duyệt và bàn giao
trong hồ sơ Feature 005 là số lịch sử, đo trên site 005 với dữ liệu khác; không so trực tiếp được.

## 3. Thời gian từng bước sau tối ưu

### Phía máy chủ

Đo qua service, mỗi bước là một request với kết nối riêng (`tests/integrated_journey_site.py`, lớp `Meter`), trên nguồn mã cuối cùng.
Đơn vị: giây.

| Bước | Tổng | Đọc SQL | Tính toán và Python | Chờ khoá tên | Khoá dòng | Kiểm mã băm tệp | Giữ khoá |
|---|---:|---:|---:|---:|---:|---:|---:|
| Tính kế hoạch | 4,04 | 1,97 | 2,07 | 0 | 0 | 0 | 0 |
| Lưu kế hoạch | 6,36 | 3,31 | 3,05 | 0 | 0 | 0 | 0 |
| Bàn giao cho mua hàng | 5,03 | 2,60 | 2,43 | 0 | 0 | 0 | 0 |
| So sánh và lưu nhà cung cấp | 0,12 | 0,02 | 0,10 | 0 | 0 | 0 | 0 |
| Duyệt đề xuất mua | 11,72 | 5,93 | 5,76 | 0 | 0,03 | 0 | 6,48 |
| Chọn kế hoạch để phát hành | 9,73 | 4,12 | 4,18 | 0,002 | 0,02 | 1,41 | 6,81 |
| Duyệt 6 dòng phát hành | 13,69 | 5,97 | 5,72 | 0,004 | 0,03 | 1,97 | 10,24 |
| Tạo 6 Material Request | 11,62 | 4,98 | 4,89 | 0,003 | 0,02 | 1,71 | 7,00 |
| Gửi lại đúng yêu cầu đó | 1,43 | 0,72 | 0,70 | 0 | 0 | 0 | 0 |

"Chờ khoá tên" gần bằng 0 vì chỉ có một người dùng. Cột "Giữ khoá" mới nói lên tác động khi nhiều người dùng.
Lần chứng nhận trên cùng nguồn cho 8,23 giây (chọn), 8,00 (duyệt) và 9,44 (tạo 2 dòng), nên cùng một bước dao động vài giây giữa các lần chạy.

### Người dùng nhìn thấy trên trình duyệt

Từ lúc bấm đến khi màn hình hiện kết quả, Chromium trên cùng máy.

| Màn hình hoặc nút | Giây |
|---|---:|
| Mở Forecast Version đã duyệt | 5,2 |
| Mở trang lập kế hoạch vật tư | 0,8 |
| Calculate Material Plan | 4,1 |
| Lưu kế hoạch và tải lại các dòng | 8,8 |
| Mở nhu cầu mua | 1,9 |
| Bàn giao cho Purchasing | 5,3 |
| So sánh nhà cung cấp | 0,2 |
| Duyệt đề xuất mua | 11,9 |
| Use for operational release | 18,3 |
| Approve Selected (6 dòng) | 11,0 |
| Create Purchase Request (6 dòng) | 15,1 |
| Duyệt phương án 007 | 0,45 |
| Planning Origin | 3,3 |

Nút chọn và nút tạo lâu hơn số của máy chủ vì form tải lại và hỏi lại trạng thái phát hành.

### Bật và tắt phát hành

Máy chủ web giữ cấu hình site trong bộ nhớ khoảng một phút. Sau khi bật, trang nhận ra sau 46 giây; sau khi tắt, sau 62 giây.
Trong khoảng một phút sau khi tắt, máy chủ web đang chạy **vẫn có thể nhận lệnh phát hành**. Cần dừng ngay thì khởi động lại máy chủ web.

## 4. Tác động khi nhiều người dùng và việc còn lại

- Mỗi lần duyệt đề xuất hoặc phát hành giữ khoá 6–10 giây trên các nguồn của Company. Trong lúc đó, người ghi sổ kho,
  Purchase Order hoặc Sales Order liên quan phải chờ. Phép thử đồng thời xác nhận điều này: phiếu kho gửi trong lúc phát hành
  chỉ được ghi sau khi phát hành commit.
- Nếu nhiều người duyệt cùng lúc, họ xếp hàng: người thứ ba có thể chờ khoảng 13–20 giây trước khi tới lượt. Đây là suy luận
  từ thời gian giữ khoá, **chưa đo** với nhiều người dùng thật.
- Bước "Lưu kế hoạch" còn tính lại toàn bộ và đọc lại chứng từ khi lưu. Có thể tối ưu tiếp, chưa làm vì 6–9 giây không chặn demo.
- Việc đề xuất cho sau này: kiểm định tải với 5–10 người dùng đồng thời, dữ liệu lớn gấp 10 lần, đo trên cấu hình máy chủ
  thật, và xem xét lưu trữ các nghĩa vụ mua đã kết thúc để phạm vi khoá không tăng theo lịch sử.
