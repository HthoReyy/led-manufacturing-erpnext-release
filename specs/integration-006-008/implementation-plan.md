# Kế hoạch triển khai chung Features 006–008

**Ngày**: 2026-12-20 · **Trạng thái**: thiết kế đã duyệt ngày 2026-12-20; T001–T045 đã làm, xem [bằng chứng](evidence.md). [Đã nghiệm thu](acceptance-record.md) cho demo và nghiên cứu; còn bản nháp BPMN 05
**Đặc tả và thiết kế**: [006](../006-production-readiness-progress/spec.md) ([thiết kế](../006-production-readiness-progress/plan.md)) · [007](../007-bounded-replanning/spec.md) ([thiết kế](../007-bounded-replanning/plan.md)) · [008](../008-exception-dashboard/spec.md) ([thiết kế](../008-exception-dashboard/plan.md))

## Lịch

| Ngày | Việc | Phải đạt trước khi đi tiếp |
|---|---|---|
| CN 20/12 | Đặc tả, thiết kế, hồ sơ duyệt | Hồ sơ này |
| T2 21/12 | Sáng: duyệt thiết kế, checkpoint 005, worktree, site mới. Sau đó: 006 | 17 tiêu chí của 006 đạt ở mức hàm; trang chạy trên site mới |
| T3 22/12 | 007, rồi 008. Tối: chạy hết hành trình demo lần đầu | **Mốc quyết định thu hẹp**, 20:00 |
| T4 23/12 | Tích hợp native, quyền, đồng thời, hồi quy; bắt đầu kiểm thử trình duyệt; sửa lỗi | Không còn lỗi làm sai số lượng, quyền hoặc trạng thái |
| T5 24/12 | Xong trình duyệt. **12:00 đóng băng mã**. Chiều: diễn tập 1, sửa lỗi chặn demo | Hành trình chạy liền mạch |
| T6 25/12 | Diễn tập 2, hoàn tất nội dung báo cáo, chủ dự án nghiệm thu | Hồ sơ nghiệm thu |
| T7 26/12 | Dự phòng, không xếp việc | – |

**Ước lượng thời gian của tôi**: viết mã khoảng 3 giờ; kiểm thử, trình duyệt và sửa lỗi 8–11 giờ. Cơ sở: Feature 005 mất khoảng 1 giờ 40 phút từ lúc duyệt tới bản đầu được kiểm tra, nhưng khoảng 11 giờ kiểm định và 7 giờ sửa một lỗi phê duyệt. Rủi ro nằm ở kiểm thử và thời gian chờ duyệt, không ở viết mã.

## Nếu chậm

Duyệt thiết kế sau 12:00 ngày 21/12 thì 008 sẽ dồn sang ngày 23, ăn vào thời gian kiểm thử. Khi đó cắt theo thứ tự sau, dừng ngay khi đủ:

1. Giữ nguyên phần so sánh hai lệnh cũ, chỉ sửa hai lỗi của nó, không đổi giao diện.
2. E5 (nhu cầu lệch kế hoạch), rồi E4 (quá tải máy).
3. Ghi chú có lịch sử đầy đủ trên giao diện; giữ ghi chú đơn giản.
4. Trang tải máy chỉ sửa bộ lọc.

**Không cắt**: phân bổ không trùng, tiến độ một phần, so sánh trước–sau, duyệt khác người, E1, E2, E3, E6, tự đóng và mở lại, kiểm thử quyền. Đây là hành trình demo tối thiểu. Cần cắt thì tôi báo ngay, không chờ tới mốc.

## Công việc

| Mã | Việc | Kiểm chứng |
|---|---|---|
| **Nền** | | |
| T001 | Checkpoint 005 theo [danh mục](checkpoint-005.md) | So danh sách và mã băm trước khi commit |
| T002 | Nhánh và worktree mới từ checkpoint; chuyển bốn thư mục tài liệu 006–008 sang | Worktree 005 giữ nguyên |
| T003 | Site cô lập theo [phương án](isolated-site-plan.md) | Cấu hình site khác không đổi |
| T004 | Dữ liệu demo bằng chứng từ native | Số đầu kỳ khớp [kịch bản](demo-script.md) |
| T005 | Kiểm tra native cho điểm chưa chắc (bảng rủi ro R1) | Ghi kết quả thật |
| **006** | | |
| T010 | Viết ca kiểm thử cho L1–L5 trước, xác nhận đều đỏ trên mã cũ | Đỏ đúng lý do |
| T011 | `engine/production_readiness.py` | 006-AC-01 đến 11, 15 |
| T012 | `adapters/production_sources.py` | Đọc theo tập, giới hạn 500 lệnh |
| T013 | `production_control`, `capacity_by_day`, `compare_capacity` | 006-AC-05, 12, 13 |
| T014 | Trang Production Control | UI test, trình duyệt |
| **007** | | |
| T020 | `engine/production_replan.py`, tham số `sequence` | 007-AC-01 đến 06, 15 |
| T021 | DocType, service, endpoint, quyền | 007-AC-07 đến 13 |
| T022 | Màn hình phương án | UI test, trình duyệt; 007-AC-14 |
| T023 | 006 đọc ưu tiên đã duyệt | 006-AC-08 |
| **008** | | |
| T030 | `engine/production_exceptions.py` | 008-AC-01 đến 03 |
| T031 | DocType, service, endpoint, quyền | 008-AC-04 đến 08, 10 |
| T032 | Phần đầu Planning Dashboard | UI test, trình duyệt; 008-AC-09, 11 |
| **Chung** | | |
| T040 | Hồi quy: toàn bộ bộ kiểm thử Python và trang; MTS, Linked Plan, Material Request, Feature 005 | So với mốc 472 Python và 13 trang của Feature 005 |
| T041 | Chứng minh không ghi native: chụp số lượng và thời điểm sửa trước và sau | 006-AC-14, 007-AC-11, 008-AC-12 |
| T042 | Đồng thời: hai phiên duyệt, hai phiên kiểm tra | 007-AC-08, 09; 008-AC-10 |
| T043 | Trình duyệt theo từng vai trò; ảnh chụp | Mọi nút trong ba bảng nút |
| T044 | Đo thời gian mở trang, tính phương án, phê duyệt | Số đo thật, không chạy việc khác cùng lúc |
| T045 | Diễn tập 1 và 2 | Ghi thời lượng và lỗi |
| T046 | Tài liệu kiến trúc, bản đồ mã, quyền, giới hạn; bản nháp BPMN 05 sau khi mã đóng băng | Trình duyệt riêng |
| T047 | Hồ sơ nghiệm thu và nội dung báo cáo | Chủ dự án quyết định |

T010 là bước đầu của 006; 007 cần T011–T012; 008 cần T011–T012 và T021. Giao diện của từng feature làm sau khi phần tính đã đúng.

## Rủi ro kỹ thuật

| | Rủi ro | Xử lý |
|---|---|---|
| R1 | Ngày Job Card phụ thuộc cấu hình capacity planning của ERPNext. Khi bật, native tự xếp `scheduled_time_logs`; khi tắt, Job Card không có ngày | Kiểm tra ngay ở T005. Thiết kế không phụ thuộc ngày Job Card với lệnh chưa chạy |
| R2 | Khóa khi duyệt làm người dùng khác chờ vài giây | Đo ở T044. Không đạt mục tiêu thì báo, không tự nới an toàn |
| R3 | Lúc submit, native đổi ngày kết thúc theo công đoạn | Dữ liệu demo lấy ngày sau khi submit |
| R4 | Ngày site đổi lúc 17:00 UTC | Không chạy kiểm thử hoặc diễn tập qua mốc này |
| R5 | Đĩa và cơ sở dữ liệu dùng chung với các site khác | Một bộ kiểm thử site một lúc |

## Đối chiếu đầy đủ

| Yêu cầu của chủ dự án | Nơi đáp ứng |
|---|---|
| D1, giới hạn Forecast tới thành phẩm | Kịch bản demo, bước 0 và lời dẫn cuối |
| D2, chỉ lệnh chưa bắt đầu; dự báo dẫn về lập kế hoạch; không tự sửa Work Order | 007 FR-001, FR-008, US4; 007-AC-05, 11, 14 |
| D3, thứ tự ưu tiên; không trùng Ready; không gọi là giữ chỗ | 006 BR-002, FR-002, FR-010; 006-AC-01, 08 |
| D4, nhận việc, ghi chú, nguồn mới đóng, tái diễn mở lại | 008 FR-004 đến 006; 008-AC-04 đến 08 |
| Hai lỗi đã tái hiện | 006-AC-01, 006-AC-02 |
| Vừa thiếu vừa trễ | 006-AC-03, 008-AC-02 |
| Bộ lọc Từ ngày/Đến ngày | 006-AC-05 |
| Mỗi nút có quyền, kết quả, lỗi, nguồn | Mục 5 của cả ba đặc tả |

## Nội dung báo cáo cho 006–008

1. Vấn đề và quy trình trước khi có ba feature, kèm lỗi đã tái hiện.
2. Quy tắc phân bổ, hai loại trạng thái, ví dụ số từ kịch bản demo.
3. Phương án trước–sau và cổng phê duyệt; vì sao không tự sửa Work Order.
4. Vòng đời ngoại lệ.
5. Kết quả kiểm thử và số đo thật, kể cả kết quả xấu.
6. Giới hạn: dữ liệu tổng hợp, một máy chính, không quét nền, chưa có chuỗi thực thi liên tục từ Forecast.
7. Phụ lục: ảnh màn hình, ma trận quyền, truy vết yêu cầu tới kiểm thử.

## Phê duyệt

**Thiết kế kỹ thuật của chủ dự án**: [duyệt ngày 2026-12-20](owner-design-approval.md).
