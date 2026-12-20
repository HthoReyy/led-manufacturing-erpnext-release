# Hồ sơ duyệt thiết kế Features 006–008

**Người duyệt**: chủ dự án · **Ngày**: 2026-12-20 · Chưa viết mã, chưa commit, chưa tạo site

## Sản phẩm sau khi làm xong

| | Người dùng có thêm gì | Nằm ở đâu |
|---|---|---|
| [006](../006-production-readiness-progress/spec.md) | Biết lệnh nào chạy được, thiếu gì, khi nào đủ, đã làm bao nhiêu | Production Control |
| [007](../007-bounded-replanning/spec.md) | Đổi thứ tự lệnh, so sánh trước–sau, trình Manager duyệt | Mở từ Production Control |
| [008](../008-exception-dashboard/spec.md) | Danh sách việc cần xử lý, có người nhận và tự đóng khi nguồn đã ổn | Đầu trang Planning Dashboard |

Ba phần dùng **một phép tính chung**, nên số liệu giữa các màn hình không mâu thuẫn. Thêm hai DocType, không thêm trang, không sửa ERPNext, không cấp thêm quyền native. Không nút nào tạo, sửa, submit hoặc hủy chứng từ ERPNext.

## Lỗi hiện có sẽ được sửa

| Lỗi | Mức chứng minh |
|---|---|
| Một lượng tồn làm hai lệnh cùng Ready | Đã tái hiện |
| Nhập kho một phần làm lệnh bị "Needs Review" | Đã tái hiện |
| Lệnh trễ che mất tình trạng thiếu vật tư | Đã tái hiện |
| Tải máy bỏ qua "Từ ngày" khi có "Đến ngày" | Đọc mã, sẽ tái hiện bằng test trước khi sửa |
| So sánh hai lệnh trừ nhầm nhu cầu của chính lệnh đó | Đọc mã, sẽ tái hiện bằng test trước khi sửa |

## Quyết định cần bạn chốt

| | Câu hỏi | Đề xuất | Nếu chọn khác |
|---|---|---|---|
| **K1** | Lệnh **đang chạy** có nhận phần vật tư còn lại trước lệnh được ưu tiên không? | **Có**, để không bỏ dở lệnh đang làm. Điểm này bổ sung cho D3 | Theo đúng câu chữ D3: ưu tiên đã duyệt đứng trước cả lệnh đang chạy |
| **K2** | Lệnh đứng trước còn thiếu một vật tư: các vật tư khác có để dành cho nó không? | **Có**, để giữ đúng thứ tự ưu tiên | Nhường cho lệnh sau, tận dụng kho hơn nhưng ưu tiên yếu đi |
| **K3** | 007 nhận lệnh nào? | Đã submit, chưa bắt đầu, có một công đoạn ở máy chính | Nhận cả lệnh nháp: ngày kém chính xác hơn |
| **K4** | Bao nhiêu phương án có hiệu lực? | Một cho mỗi Company; duyệt cái mới thì thay cái cũ; Manager hủy được | Nhiều phương án: phải có quy tắc xử lý xung đột |
| **K5** | Khi nào ngoại lệ đóng hoặc mở lại? | Khi Planner hoặc Manager mở trang hoặc bấm Check Now | Quét theo lịch: cần bật scheduler, thêm kiểm thử |
| **K6** | Phần so sánh hai lệnh và chia lô cũ? | Giữ, thu gọn, sửa số tồn; không đưa vào demo | Bỏ hẳn |
| **K7** | Checkpoint 005 có gồm BPMN nháp và script tạo site không? | **Có cả hai**. BPMN ghi rõ "chưa duyệt" trong nội dung commit. Script không chứa mật khẩu và đang bị `.gitignore` bỏ qua | Để ngoài: commit thiếu một phần Feature 005 |

Ngoài ra, trạng thái "Một phần" được thay bằng con số "Làm được ngay".

## Điều cần biết trước khi duyệt

- **Phê duyệt phương án giữ dữ liệu nguồn vài giây**, người dùng ở mọi Company phải chờ khi lưu. Đây là cơ chế đã dùng ở Feature 005 (đo được 7–9 giây). Thời gian thật của 007 chưa đo.
- **Hai phép đọc nội bộ hẹp**: hệ thống đọc đủ lệnh của Company để phân bổ đúng; Purchasing thấy ngày cần vật tư nhưng không thấy mã Work Order.
- **Ngày Job Card không tự đổi** khi Manager sửa ngày Work Order. Màn hình ghi chú điểm này.
- **Forecast chưa nối liên tục tới thành phẩm.** Demo nói rõ, không che.

## Lịch

21/12 duyệt và làm 006 · 22/12 làm 007, 008 và chạy hết hành trình lần đầu · 23/12 tích hợp, quyền, trình duyệt · 24/12 trưa đóng băng mã, chiều diễn tập 1 · 25/12 diễn tập 2, báo cáo, nghiệm thu · 26/12 dự phòng.

**Mốc dễ trễ nhất là buổi duyệt sáng 21/12.** Nếu duyệt sau 12:00, tôi đề xuất bỏ trước tiên việc làm gọn phần so sánh cũ, rồi E5 và E4 của 008. Hành trình demo vẫn đủ.

## Tài liệu kèm theo

- Thiết kế: [006](../006-production-readiness-progress/plan.md) · [007](../007-bounded-replanning/plan.md) · [008](../008-exception-dashboard/plan.md)
- [Kế hoạch triển khai](implementation-plan.md) · [Kịch bản demo](demo-script.md) · [Checklist của người duyệt](reviewer-checklist.md)
- [Danh mục checkpoint 005](checkpoint-005.md) · [Phương án site](isolated-site-plan.md) · [Chỉ thị đã ghi](owner-approval.md)

## Các mục duyệt

| | Nội dung | Quyết định |
|---|---|---|
| 1 | Đặc tả 006–008 và K1–K7 | Chờ |
| 2 | Thiết kế kỹ thuật và bắt đầu viết mã | Chờ |
| 3 | Commit cục bộ Feature 005 đúng danh mục, không push | Chờ |
| 4 | Nhánh và worktree mới | Chờ |
| 5 | Site cô lập mới, gồm nhập xuất kho và phục hồi ảnh chụp của chính nó | Chờ |

BPMN 04, ghi chú trong BPMN 02, 03 và 32 mục checklist Feature 005 vẫn **chờ duyệt riêng**.
