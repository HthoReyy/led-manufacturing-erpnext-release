# Feature Specification: Bản phát hành cho nhóm

**Feature Branch**: `013-team-release`, từ `012-theory-alignment` | **Created**: 2026-12-24 | **Status**: Chờ chủ dự án nghiệm thu

**Input** (chủ dự án, 2026-12-24): "tiếp theo đây bạn sẽ làm tất cả những phần còn lại để đưa những gì vừa làm được lên repo github chính của nhóm, hoàn thiện sản phẩm
sẵn sàng cho việc viết báo cáo, demo trước hội đồng. Những gì bạn nghĩ là nên đưa lên github thì bạn cứ đưa lên, để teammate của tôi có thể vào và pull về để chạy thử
trên máy của họ với đủ dữ liệu demo có sẵn như bạn làm cho tôi, các tài liệu, nguồn để họ có thể dùng để viết báo cáo. Và trước hết bạn cần làm là dùng skill vẽ BPMN
[...] để vẽ BPMN cho toàn bộ dự án này, cũng đưa nó lên github luôn nha."

Yêu cầu này cũng là chỉ thị push cho repo `HthoReyy/led-manufacturing-erpnext-release`. Quy tắc nghiệp vụ và công thức không đổi so với Feature 012.

## User Stories

- **US18. Quy trình (P1)**: Người viết báo cáo mở được BPMN 2.0 của toàn bộ sản phẩm, có ảnh chèn vào báo cáo và mô tả từng bước.
- **US19. Chạy trên máy của mình (P1)**: Thành viên nhóm chỉ có Docker và Git, tải repo về, chạy một lệnh và đăng nhập được vào bản demo có đủ dữ liệu.
- **US20. Viết báo cáo (P1)**: Người viết biết mỗi chương lấy nội dung ở đâu, số liệu nào dùng được và điều gì không được nói quá.
- **US21. Trình bày (P1)**: Người trình bày có kịch bản theo phút, chạy được vào bất kỳ ngày nào đến cuối năm 2027, và trả được dữ liệu về ban đầu.
- **US22. Repo gọn (P2)**: Người mới thấy sản phẩm hiện tại trước; tài liệu của sản phẩm cũ nằm trong `archive/`.

## Requirements

- **FR-028**: `docs/bpmn/` MUST có một sơ đồ tổng quan và mỗi quy trình chính một sơ đồ, dạng `.bpmn` mở được bằng công cụ BPMN 2.0, kèm ảnh và tài liệu.
- **FR-029**: `docker compose up -d` MUST tạo site, nạp dữ liệu demo và mở trang ở `localhost`, không cần cài ERPNext. Cổng chỉ mở cho máy đang chạy.
- **FR-030**: Một lệnh MUST dựng lại dữ liệu cho ngày hôm nay; một lệnh MUST trả dữ liệu về lúc mới nạp.
- **FR-031**: Lịch sử bán giả lập MUST dài đến hết năm 2027, phần đã có không đổi.
- **FR-032**: Repo MUST có tài liệu cài đặt, thiết kế, viết báo cáo, kịch bản demo và danh mục tham khảo dạng BibTeX.
- **FR-033**: Repo công khai MUST NOT chứa mật khẩu riêng, cấu hình site, bài báo PPC-WLS hoặc `.thesis-inputs/`. Mật khẩu demo mặc định là mật khẩu công khai, chỉ dùng trên máy cá nhân.

- **NFR-003** (Feature 011) áp dụng cả khi yêu cầu của người thứ hai đã đọc dữ liệu trước khi người thứ nhất tạo đơn.

## Success Criteria

- **SC-012**: Trên một máy sạch, bản Docker dựng xong, đăng nhập được, có ba kế hoạch, và kiểm thử thuật toán cùng kiểm thử trên site đều đạt.
- **SC-013**: Dữ liệu demo nạp được vào các ngày khác nhau của năm 2027.
- **SC-014**: Mọi tệp BPMN đọc được bằng `bpmn-moddle`, không lỗi `bpmnlint`, và hiện đúng trong `bpmn-js`.
- **SC-015**: Mọi liên kết trong tài liệu trỏ đến tệp có thật.

## Ngoài phạm vi

Vận hành thật trên máy chủ, tên miền, HTTPS, sao lưu; viết hộ báo cáo; công bố bài báo PPC-WLS.
