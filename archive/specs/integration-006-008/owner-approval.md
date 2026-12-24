# Phê duyệt phạm vi Features 006–008, 2026-12-20

Ghi nguyên văn chỉ thị của chủ dự án. Chỉ thị này duyệt **phạm vi nghiệp vụ** và D1–D4. Nó **không** duyệt đặc tả, thiết kế, việc viết mã, commit, tạo site, push, merge hoặc triển khai.

> Tôi duyệt phạm vi nghiệp vụ Features 006–008 và các quyết định D1–D4 trong báo cáo khảo sát, với các điều kiện sau.
>
> D1. Demo bắt đầu từ Sales Order và Production Plan native. Forecast và Feature 005 được trình bày bằng dữ liệu đã lưu. Ghi rõ giới hạn của việc chưa có chuỗi thực thi liên tục từ Forecast đến thành phẩm.
>
> D2. Feature 007 chỉ lập phương án cho Work Order chưa bắt đầu, so sánh trước–sau và trình Manager duyệt. Forecast thay đổi dẫn người dùng về bước lập kế hoạch phù hợp. Phê duyệt phương án không tự sửa Work Order.
>
> D3. Khi phân tích vật tư dùng chung, ưu tiên đã được Manager duyệt đứng trước, sau đó xét ngày kết thúc kế hoạch sớm hơn. Cùng một lượng tồn khả dụng không được làm hai lệnh cùng báo Ready. Kết quả phân tích không được mô tả là đã giữ chỗ native.
>
> D4. Feature 008 cho nhận việc và ghi chú. Chỉ dữ liệu nguồn xác nhận vấn đề đã hết mới đóng ngoại lệ; nếu vấn đề tái diễn thì mở lại.
>
> Đưa hai lỗi Production Control đã tái hiện và trường hợp vừa thiếu vật tư vừa trễ hạn vào acceptance cases. Kiểm tra bộ lọc Từ ngày/Đến ngày của tải máy.
>
> Hôm nay hãy hoàn thành đặc tả, làm rõ các quyết định còn thiếu và thiết kế kỹ thuật cho từng feature 006, 007, 008. Chuẩn bị một kế hoạch triển khai và một kịch bản demo tích hợp chung. Tái sử dụng audit vừa làm, không khảo sát lại toàn hệ thống.
>
> Ưu tiên giao diện và hành động dùng được thật. Với mỗi nút, chỉ rõ quyền, kết quả, trạng thái lỗi và chứng từ nguồn. Giữ ERPNext native làm nguồn sự thật và giữ các cổng duyệt của Constitution.
>
> Trình một hồ sơ duyệt thiết kế ngắn gọn trước khi viết mã. Chuẩn bị danh mục chính xác cho checkpoint Feature 005 và phương án site cô lập mới để tôi duyệt cùng thiết kế. Chưa commit, tạo site, sửa mã ứng dụng, push, merge hoặc triển khai ở bước này.
>
> Mục tiêu là bản demo và nội dung báo cáo cho 006–008 trước 26/12/2026. Lịch phải dành thời gian kiểm thử tích hợp, trình duyệt, diễn tập và sửa lỗi. Nếu mốc có nguy cơ trễ, báo ngay chức năng nào phải thu hẹp mà vẫn giữ một hành trình demo hoàn chỉnh. BPMN đang chờ duyệt được giữ nguyên và hoàn thiện sau khi hành vi sản phẩm ổn định.

## D1–D4 trong báo cáo khảo sát

| | Nội dung được duyệt, kèm điều kiện ở trên |
|---|---|
| D1 | Demo bắt đầu từ Sales Order và Production Plan native. Phát hành Feature 003 vẫn tắt |
| D2 | 007 sắp lại các Work Order đang mở và chỉ ra phần còn thiếu, không chạy lại toàn bộ MRP từ forecast |
| D3 | Ưu tiên đã duyệt trước, sau đó ngày kết thúc kế hoạch sớm hơn |
| D4 | Ngoại lệ chỉ đóng khi nguồn xác nhận đã hết. Người dùng nhận việc và ghi chú |
