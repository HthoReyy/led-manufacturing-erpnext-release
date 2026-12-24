# Bằng chứng kiểm thử Features 006–008

**Ngày**: 2026-12-20 · **Trạng thái**: đã triển khai và kiểm thử; [nghiệm thu](acceptance-record.md) cho trình diễn và nghiên cứu, chưa cho vận hành hằng ngày
**Mã nguồn**: nhánh `006-production-execution-journey`, tạo từ commit `b9fa3e2`
**Site**: `led-f006-demo.localhost`, dữ liệu tổng hợp, phát hành Feature 003 tắt

## Kết quả

| Kiểm tra | Kết quả |
|---|---|
| Test viết trước khi sửa, chạy trên mã cũ | 4/4 hỏng đúng lý do: hai lỗi đọc thấy trong mã đều có thật |
| Toàn bộ test Python không cần site | 526/526 đạt. Ba nhóm EXP-01/02/03 nằm ngoài bộ này và không chạy |
| Test giao diện (Node) | 50/50 đạt, trong đó 14 test mới |
| Hành trình 006 → 007 → 008 ở lớp dịch vụ | 36/36 |
| Quyền, 12 tài khoản và khách chưa đăng nhập, qua HTTP | 30/30 |
| Đồng thời | 12/12 |
| Trường hợp biên, giữ chỗ native, nguồn lỗi | 16/16 |
| Hành trình trên trình duyệt | 26/26 bước, không lỗi console. Đạt cả 2 lần diễn tập và lần cuối sau khi sửa Change Plan |
| Ba loại vấn đề còn lại, tạo bằng chứng từ native | 6/6 |
| Các nút phụ trên trình duyệt | 10/10 bước |
| So câu trả lời của Features 003–005 giữa mã cũ và mã mới | 152 yêu cầu đọc, không khác biệt |
| `rbac.verify()` | đạt; 9 hàng quyền Đọc mới |

Trước các lần cuối có nhiều lượt hỏng do lỗi trong chính mã kiểm thử; bằng chứng các lượt trình duyệt hỏng được giữ lại ngoài Git. Các lỗi sản phẩm tìm ra nằm ở mục dưới. Các pha ở lớp dịch vụ và HTTP chạy trước khi sửa Change Plan; lỗi đó chỉ nằm trong JavaScript, mã máy chủ không đổi sau các pha này.

## Thời gian đo được

Máy chủ loopback, dữ liệu demo có **3 Work Order đang mở**. Số liệu không chứng minh tốc độ với nhà máy nhiều lệnh.

| Việc | Lần | Trung vị | Chậm nhất | Mục tiêu đặc tả |
|---|---:|---:|---:|---|
| 006 mở Production Control | 10 | 0,009 s | 0,083 s | 5 s |
| 007 mở Plan Again | 10 | 0,010 s | 0,014 s | – |
| 007 tính phương án | 10 | 0,007 s | 0,007 s | 5 s |
| **007 duyệt, máy chủ rảnh** | 6 | **0,395 s** | 0,430 s | 30 s |
| 007 duyệt, khi một ô dashboard cũ đang tải | 3 | 0,746 s | 0,759 s | 30 s |
| 007 duyệt, trong hành trình trình duyệt | 4 | 2,92 s | 2,97 s | 30 s |
| 008 mở danh sách | 10 | 0,006 s | 0,011 s | 5 s |
| 008 Check Now | 10 | 0,006 s | 0,007 s | – |

- Đây là thời gian trả lời của máy chủ, chưa tính thời gian vẽ trang.
- Lúc duyệt, 27.081 dòng nguồn được giữ khoảng 0,37 s. Người khác lưu chứng từ trong lúc đó phải chờ.
- Trong hành trình, các trang dashboard mở trước đó vẫn còn yêu cầu cũ chạy nền. Một yêu cầu làm việc duyệt chậm gấp đôi. Nhiều yêu cầu cùng lúc có thể giải thích mức 2,9 s, nhưng tôi chưa đo riêng trường hợp này.
- Ô "Claims requiring attention" có từ trước mất 33–44 s với dữ liệu tải lớn của Feature 005. Phần 008 không chờ ô này.

## Lỗi sản phẩm tìm ra và đã sửa

| Lỗi | Cách phát hiện |
|---|---|
| Cùng một tồn kho làm hai lệnh cùng Ready; nhập một phần bằng Manufacture bị báo cần kiểm tra | Đọc mã, test tái hiện trước khi sửa |
| Cột "trước" của 007 bỏ qua thứ tự hiện tại của lệnh nháp | Test đơn vị |
| Change Plan hiện số của thứ tự hiện tại trong khi dòng xếp theo bản nháp | Rà nút phụ, test tái hiện trước khi sửa |

## Truy vết tiêu chí

"Đơn vị" là `test_production_readiness`, `test_production_control_defects`, `test_production_replan`, `test_production_exceptions`. Các cột khác là pha trên site.

| Tiêu chí | Đơn vị | Site |
|---|---|---|
| 006-AC-01, 02, 06, 08, 09, 16, 17 | có | hành trình, biên |
| 006-AC-03, 04, 05, 07, 10, 12, 15 | có | chưa chạy trên site; 15 có thêm test giao diện |
| 006-AC-11, 13, 14 | – | biên, quyền |
| 007-AC-01, 02, 03 | có | hành trình |
| 007-AC-04, 06, 15 | có | chưa chạy trên site |
| 007-AC-05, 12 | có | biên, hành trình |
| 007-AC-07 đến 11, 13 | – | đồng thời, quyền, hành trình |
| 007-AC-14 | giao diện | biên, trình duyệt |
| 008-AC-01 | có | đủ bảy loại với chứng từ native: hành trình và pha `rules` |
| 008-AC-02, 03, 13 | có | hành trình, biên |
| 008-AC-04 đến 12 | – | hành trình, quyền, đồng thời, biên |

## Chưa kiểm tra

- Dữ liệu lớn: nhiều lệnh mở, nhiều Company.
- Bước 4, 11 và 12 của kịch bản chạy qua API native bằng đúng người dùng của vai trò, không bấm trên form. Bước 10 đổi ngày trên form Work Order thật.
- Trình duyệt khác Chromium.

## Chạy lại

Máy chủ: `browser/serve-isolated.py`. Pha site: `python -m led_planning.tests.feature006_site_suite <journey|rights|concurrency|boundaries|rules|measure|measure_loaded>`. Trình duyệt: `browser/browser-replay.py --output THƯ_MỤC [--other-buttons]`. Trước mỗi lượt phục hồi ảnh `opening-forecast` của chính site demo. Không chạy hai lượt cùng lúc.

Bằng chứng gốc nằm ngoài Git: `lmd-bench/verification/f006-evidence-20261221/`. Ảnh của lần cuối: [browser/screenshots](browser/screenshots/).
