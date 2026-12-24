# Phê duyệt đặc tả và thiết kế Features 006–008, 2026-12-20

Ghi nguyên văn chỉ thị của chủ dự án. Chỉ thị này không nghiệm thu sản phẩm và không duyệt BPMN hoặc 32 mục checklist Feature 005.

> Tôi duyệt đặc tả và thiết kế Features 006–008, gồm K1–K7, để triển khai trên nhánh và worktree riêng. Với K1, tôn trọng giữ chỗ native trước, sau đó ưu tiên lệnh đang chạy. Với K2, phần vật tư dành cho lệnh đứng trước chỉ là kết quả phân tích, không phải giữ chỗ trong ERPNext; giao diện phải nêu rõ lệnh đó còn thiếu vật tư nào và có chạy được ngay hay không.
>
> Tôi cho phép commit cục bộ checkpoint Feature 005 theo danh mục 79 tệp, tạo nhánh/worktree 006–008, và tạo site cô lập led-f006-demo.localhost. Chỉ được tạo chứng từ native, nhập xuất kho và phục hồi ảnh chụp trên site mới này; giữ phát hành Feature 003 ở trạng thái tắt. Không push, merge, triển khai lên site chính hoặc thay đổi các site được bảo vệ.
>
> Trước commit và tạo site, hãy xác minh Git status, đủ 79 tệp và mã băm, script không chứa bí mật, tên database/runtime/cổng chưa được sử dụng, cùng ranh giới quyền của site mới. Nếu một điều kiện không khớp, dừng bước đó và báo cụ thể. Viết test tái hiện hai lỗi mới phát hiện qua đọc mã trước khi sửa.
>
> Ưu tiên hành trình 006 → 007 → 008 chạy được trên trình duyệt, nút và quyền hoạt động đúng, số liệu đối chiếu với chứng từ native, rồi hoàn thiện bằng chứng demo và nội dung báo cáo trước 26/12. Đo thời gian thực của 007; không coi mục tiêu tốc độ trong đặc tả là kết quả đã đạt. BPMN và 32 mục checklist Feature 005 để nguyên trạng chờ duyệt riêng.
>
> Model đề xuất: Claude Opus 5.5, effort High cho triển khai tích hợp và xử lý lỗi; có thể dùng Sonnet ở mức Medium cho chỉnh giao diện, tài liệu và các test đơn giản sau khi logic chung đã ổn định.

## Thực hiện

- Checkpoint 005: commit cục bộ `b9fa3e2c4dd1a3a60ddfdafef745946d514166d0`, 79 tệp, từng blob khớp mã băm đã duyệt. Chưa push.
- Nhánh `006-production-execution-journey`, worktree `lmd-bench/feature006-008-implementation`, tách từ commit trên.
