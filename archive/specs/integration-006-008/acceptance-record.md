# Biên bản nghiệm thu Features 006–008

**Ngày**: 2026-12-20 · **Người nghiệm thu**: chủ dự án
**Phạm vi nghiệm thu**: **trình diễn và nghiên cứu**. **Chưa** nghiệm thu cho vận hành hằng ngày.

## Quyết định của chủ dự án (nguyên văn)

> Tôi nghiệm thu Features 006–008 trong phạm vi trình diễn và nghiên cứu, chưa nghiệm thu cho vận hành hằng ngày. Ghi vào biên bản các giới hạn: dữ liệu hiệu năng chỉ có ba lệnh mở; ba bước 4, 11, 12 được xác minh qua API theo vai trò nhưng chưa thao tác tay trên form; cần dựng lại dữ liệu theo ngày demo; ô “Claims requiring attention” cũ tải 33–44 giây. Ghi số B trễ 6 ngày theo bản đính chính và nêu rõ các quy tắc được làm rõ ở mục 10 của từng đặc tả.
>
> Tôi cho phép tạo commit cục bộ cho 006–008 trên nhánh 006-production-execution-journey, không push hoặc merge. Trước khi commit, đối chiếu danh mục file, bảo đảm không đưa users.json, mật khẩu, cấu hình site hay dữ liệu riêng vào Git. Lưu biên bản nghiệm thu và mã băm commit vào hồ sơ bàn giao. Giữ nguyên các checklist và BPMN chưa duyệt.
>
> Sau đó chuẩn bị một lần diễn tập thao tác tay trên form ERPNext cho bước 4, 11 và 12 trước ngày trình diễn; báo riêng nếu kết quả khác bài kiểm thử API

## Cơ sở nghiệm thu

[Bằng chứng kiểm thử](evidence.md), [kịch bản demo](demo-script.md), [nội dung báo cáo](report-content-vi.md). Dữ liệu tổng hợp trên site cô lập `led-f006-demo.localhost`, phát hành Feature 003 tắt.

## Giới hạn được ghi nhận

1. **Hiệu năng**: số đo chỉ với **ba Work Order đang mở**. Không chứng minh tốc độ với dữ liệu lớn.
2. **Bước 4, 11, 12**: đã xác minh bằng API native dưới đúng vai trò, **chưa thao tác tay trên form** ERPNext.
3. **Dữ liệu demo gắn với ngày**: phải dựng lại theo ngày trình diễn ([cách làm](demo-script.md#chuẩn-bị-trong-ngày-demo)).
4. Ô **"Claims requiring attention"** có từ trước tải **33–44 giây** với dữ liệu tải lớn của Feature 005. Phần mới không chờ ô này.

## Đính chính số liệu kịch bản

Giữ thứ tự cũ thì lệnh B trễ **6 ngày** (xong T+10), không phải 5 như bản đã duyệt. B cần 8 giờ 20 phút qua ba công đoạn nên phần cuối sang ngày sau.

## Quy tắc được làm rõ sau triển khai (mục 10 của từng đặc tả)

**006** ([đặc tả](../006-production-readiness-progress/spec.md))

- Lệnh Cần kiểm tra có tiến độ **Chưa đánh giá (Not Assessed)**.
- **Có nguy cơ trễ** áp dụng cả khi phần thiếu chưa có ngày về.
- Lệnh **Stopped** hiện Cần kiểm tra ở Production Control, nhưng không tạo ngoại lệ ở 008.
- **Tải máy** tính từ số phút của công đoạn và lượng còn lại, không lấy số phút trên Job Card.
- Phần so sánh hai lệnh không trừ nhu cầu của chính hai lệnh đang so sánh, nên số khả dụng có thể khác trang chính.
- Auditor và Warehouse không mở được Production Control, như trước 006.

**007** ([đặc tả](../007-bounded-replanning/spec.md))

- Sau khi duyệt, lệnh bị lùi có thể hiện "At Risk" cho tới khi Manager sửa ngày Work Order.
- Lúc duyệt, chứng từ nguồn được giữ tới khi lưu xong; nếu người khác đang sửa nguồn thì việc duyệt bị từ chối, yêu cầu thử lại.

**008** ([đặc tả](../008-exception-dashboard/spec.md))

- Planner hoặc Production Manager mở trang thì hệ thống kiểm tra một lần; vai trò khác chỉ đọc.
- "Late order" ghi rõ **Late** hay **At Risk**, kèm các ngày liên quan.
- Vai trò không mở được Production Control được đưa thẳng tới chứng từ native.
- Ô "Claims requiring attention" không thuộc 008.

## Không thuộc nghiệm thu này

- Vận hành hằng ngày, triển khai, push, merge.
- [Checklist duyệt thiết kế 006–008](reviewer-checklist.md), 32 mục checklist Feature 005 và các BPMN chưa duyệt: **giữ nguyên, chưa đánh dấu**.

## Commit

`fc1db6cc8655ecb958335b870ec792f29c29a36f` trên nhánh `006-production-execution-journey`, cha là checkpoint 005 `b9fa3e2`. Danh mục và mã băm: [commit-006-008.sha256](commit-006-008.sha256). Trước commit đã quét 91 tệp: không có mật khẩu, khóa, cấu hình site hoặc `users.json`. Biên bản này và hồ sơ bàn giao được cập nhật mã băm ở một commit kế tiếp.
