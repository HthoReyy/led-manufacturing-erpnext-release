# Feature Specification: Hướng dẫn chi tiết và sơ đồ cho báo cáo

**Created**: 2026-12-25 | **Status**: Chờ chủ dự án nghiệm thu

**Input** (chủ dự án, 2026-12-25): "file md HUONG_DAN_SU_DUNG này bạn làm chi tiết hơn được không, tôi muốn người đọc có thể hiểu được tất cả những gì hiển thị lên màn hình,
ví dụ như cách đọc biểu đồ, bảng, dashboard và kèm theo thao tác chi tiết và các chứng từ được sinh ra, sử dụng như thế nào trong toàn bộ luồng, cũng như bạn có thể vẽ thêm
cho tôi toàn bộ các sơ đồ cần thiết ví dụ như cái sequence và ERD bạn đã vẽ này, tôi đánh giá rất cao sơ đồ đó, có thể thêm activity... để bổ sung cho phần viết báo cáo thêm tốt hơn"

Đổi tài liệu và thêm script kiểm tra. Theo yêu cầu tiếp theo cùng ngày ("sửa ba lỗi nhỏ trên và thêm vài nhân viên giả lập vào dữ liệu demo"), sửa bốn điều ghi trong `evidence.md`.
Quy tắc nghiệp vụ và công thức không đổi.

## User Stories

- **US23. Hiểu màn hình (P1)**: Người chưa từng dùng sản phẩm đọc tài liệu và hiểu mọi ô số, biểu đồ, bảng, nhãn và thông báo trên trang.
- **US24. Làm theo được (P1)**: Người dùng làm trọn luồng từ lập kế hoạch đến giá thành, kể cả các bước trên chứng từ ERPNext, và biết mỗi chứng từ từ đâu ra, dùng để làm gì.
- **US25. Có sẵn sơ đồ (P1)**: Người viết báo cáo có sơ đồ phân tích và thiết kế kèm ảnh chèn được vào Word và LaTeX, và biết sơ đồ nào hợp với chương nào.

## Requirements

- **FR-034**: Hướng dẫn MUST giải thích mọi câu chữ của trang Bảng kế hoạch, và mọi số đánh dấu trong ảnh.
- **FR-035**: Hướng dẫn MUST mô tả từng thao tác trên Đơn mua hàng, Biên nhận mua hàng, Lệnh sản xuất, Thẻ công việc và Bút toán tồn kho, cùng kết quả của thao tác đó.
- **FR-036**: Sơ đồ MUST vẽ theo mã và chứng từ hiện có, không lặp lại 11 sơ đồ BPMN, và MUST có mã nguồn sửa được.
- **FR-037**: Ảnh màn hình và ảnh sơ đồ MUST tạo lại được bằng một lệnh.

## Success Criteria

- **SC-016**: `checks/guide.py` không tìm thấy câu chữ nào của trang, hay số nào trong ảnh, thiếu lời giải thích.
- **SC-017**: Mọi sơ đồ Mermaid vẽ được, không lỗi, và có đủ `.svg`, `.png`.
- **SC-018**: Mọi liên kết trong tài liệu trỏ đến tệp và mục có thật.

## Ngoài phạm vi

Đổi quy tắc nghiệp vụ; viết hộ báo cáo; hướng dẫn các màn hình ERPNext không thuộc luồng này.
