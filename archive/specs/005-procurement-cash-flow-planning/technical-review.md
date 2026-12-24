# Feature 005 – Hồ sơ duyệt thiết kế kỹ thuật

Ngày 19/12/2026 · Nhánh `005-procurement-cash-flow-planning` · Mốc `486ae41c` · Chưa commit

**Trạng thái: chờ chủ dự án duyệt thiết kế.** Đặc tả nghiệp vụ đã được duyệt và đã sửa theo [yêu cầu làm rõ](business-approval.md). Chưa có mã ứng dụng, DocType, quyền, site hay dữ liệu nào được tạo hoặc thay đổi. Chưa chạy kiểm thử nào của Feature 005.

## 1. Thiết kế tóm tắt

Planner bàn giao nhu cầu từ một lần chạy MRP đã lưu. Purchasing Officer so sánh NCC và gửi duyệt. Production Manager duyệt. Trang thứ ba dự báo tiền phải trả theo tuần.

- Thêm: 5 module Python, 2 DocType, 1 trang có 3 màn hình.
- Sửa nhỏ: một nút trên trang MM, một lối tắt Workspace, hook phân quyền, bộ kiểm tra quyền.
- Không đổi: Feature 003, công thức MRP, ERPNext, dữ liệu nghiên cứu. Không có tác vụ nền, bộ nhớ đệm hay trường tùy chỉnh trên DocType native.

Sơ đồ kiến trúc, trình tự duyệt và ranh giới tích hợp: [plan.md](plan.md).

## 2. Quyết định thiết kế cần duyệt

| # | Đề xuất | Lý do | Đánh đổi |
|---|---|---|---|
| T1 | Planner bàn giao nhu cầu thành đề xuất nháp. Gửi duyệt cần kết quả tính lại **trong ngày**; khi duyệt, hệ thống tính lại lần nữa bằng quyền của người duyệt | Purchasing Officer không được đọc MRP, dự báo hay Sales Order | Để sang ngày khác, Planner phải bấm kiểm tra lại |
| T2 | Hai DocType: Đề xuất mua (mỗi phiên bản một bản ghi) và Quy định đặt hàng của NCC | Giữ nguyên bản đã duyệt; lưu được lượng tối thiểu kèm bằng chứng | Chi tiết phương án lưu dạng JSON, không lọc trực tiếp bằng báo cáo |
| T3 | Các quyền mới ở mục 3 | Đủ cho công việc, hẹp nhất có thể | Cần cấp phép riêng khi triển khai |
| T4 | Bốn phép đọc nội bộ, chỉ trả về kết quả hẹp (mục 3) | Tránh mở rộng quyền native cho quản lý và kế toán | Là ngoại lệ có kiểm soát, cần chủ dự án đồng ý |
| T5 | Số tiền tính khi mở trang, không lưu. Vượt 1.000 PO, 5.000 dòng hoặc 2.000 hóa đơn đang mở thì yêu cầu lọc hẹp | Không tạo sổ thứ hai; không bao giờ hiện tổng thiếu | Chưa biết tốc độ thực tế |
| T6 | Đề xuất chưa kiểm lại trong ngày vẫn nằm trong Dự kiến, kèm nhãn "Kiểm tra lần cuối ngày…" | Mở trang không kích hoạt tính lại nặng | Có thể chậm phát hiện thay đổi cho tới lần kiểm tra kế tiếp |
| T7 | Sau khi cài Feature 005, phải **chứng nhận lại** hồ sơ phát hành Feature 003 | Hồ sơ đó khóa theo mã và cấu trúc dữ liệu | Cho tới lúc đó, phát hành vẫn đóng |
| T8 | Làm Ưu tiên 1 trước (T001–T020), rồi liên kết chứng từ, rồi lịch tiền | Ưu tiên 1 dùng được độc lập | – |

## 3. Quyền

| Quyền đề xuất (chưa cấp) | Vai trò |
|---|---|
| Đọc đề xuất, không có giá | Production Planner |
| Đọc đề xuất, có giá | Purchasing Officer, Production Manager, Auditor |
| Tạo và sửa Quy định đặt hàng của NCC | Purchasing Officer |
| Đọc quy định đó | Production Manager, Auditor |
| Đọc Item Price và Payment Terms Template | Purchasing Officer |
| **Đọc Purchase Order** | Accounts Manager |

Không vai trò nào được ghi trực tiếp vào đề xuất. Người bàn giao, sửa hoặc gửi một phiên bản thì không được duyệt phiên bản đó, kể cả System Manager.

**Vì sao cần quyền cuối cùng?** Hiện không vai trò đơn lẻ nào đọc được cả PO, hóa đơn và phiếu chi, nên không ai xem được tổng gộp. Nếu không cấp, trang vẫn chạy nhưng tổng gộp bị ẩn với từng vai trò đơn lẻ.

**Bốn phép đọc nội bộ:**

1. Khi quản lý duyệt: báo giá, giá và NCC còn hiệu lực hay không.
2. Lượng đã phát hành, đã đặt và đã nhận của chính đề xuất.
3. Phát hành đang mở hay đóng.
4. Số tiền dự kiến dành cho kế toán, không kèm nhu cầu hay phương án khác.

**Giới hạn đã biết:** Planner hiện đã đọc được PO, gồm cả giá. Vì vậy giá ẩn trong đề xuất vẫn có thể lộ sau khi có PO. Thiết kế không đổi quyền đã nghiệm thu này. Chi tiết: [contracts/permissions.md](contracts/permissions.md).

## 4. Rủi ro chưa giải quyết

| Rủi ro | Ảnh hưởng | Cách xử lý |
|---|---|---|
| Hồ sơ phát hành thật của Feature 003 **chưa từng được chạy**; các lần thử trước dùng hồ sơ dành cho kiểm thử | Có thể không chứng minh được phần liên kết MR–PO | Kiểm tra ở T030; nếu không đạt thì dừng và báo cáo, không đi đường vòng |
| Sang ngày mới, số làm tròn của dự báo có thể đổi dù nghiệp vụ không đổi | Đề xuất bị báo "đã thay đổi" | Đo tần suất ở T030 rồi mới quyết định |
| Gộp đơn tạo nhiều MR một dòng; ví dụ chip có 34 dòng ngày | Người mua phải gom nhiều MR vào một PO; cần Buying Settings cho phép lặp mặt hàng | Kiểm tra ở T031; trang chỉ hiển thị cấu hình, không đổi |
| Phân bổ tạm ứng, hủy hóa đơn, thuế và lịch thanh toán mới được xác nhận bằng đọc mã nguồn | Có thể có trường hợp rơi vào "Chưa xác định" | Kiểm tra ở T032 |
| Tốc độ khi có nhiều chứng từ | Trang có thể chậm | Đo ở T033, không hứa trước |

Danh sách đầy đủ 11 điểm mới chỉ đọc từ mã nguồn: V1–V11 trong [research.md](research.md).

## 5. Khối lượng triển khai

| Phần | Tasks | Số task |
|---|---|---|
| Chuẩn bị và nền tảng | T001–T008 | 8 |
| Ưu tiên 1: nhu cầu, so sánh, duyệt | T009–T020 | 12 |
| Ưu tiên 2: liên kết và lịch tiền | T021–T027 | 7 |
| Kiểm chứng trên site cô lập | T028–T034 | 7 |
| Tài liệu và nghiệm thu | T035–T037 | 3 |
| **Tổng** | | **37** |

Phần nặng nhất là quy trình duyệt (T018–T019) và đối soát tiền (T023–T026). T029–T034 cần cho phép riêng về site, dữ liệu, quyền và phát hành. Chưa ước lượng thời gian chạy trên site vì chưa có số đo.

## 6. Kết quả Analyze

**Cách thực hiện:** làm thủ công theo hướng dẫn và script của Spec Kit 1.4.5, theo thứ tự Plan → Checklist → Tasks → Analyze. Các skill `/speckit-*` không cho phép tôi gọi trực tiếp nên **không có skill nào được chạy**. Không có extension hook.

| ID | Mức | Phát hiện | Xử lý |
|---|---|---|---|
| A1 | Cao | Phương án đặt ở mức quyền có giá nên Planner mất cả ngày và lượng được phép xem | Tách giá sang `pricing_json` |
| A2 | Cao | Bản nháp cho Accounts đọc toàn bộ đề xuất, rộng hơn đặc tả | Bỏ quyền; chỉ trả số tiền dự kiến |
| A3 | Cao | Không vai trò đơn lẻ nào xem được tổng gộp | Nêu thành quyết định T3 |
| A4 | Trung bình | Chưa quy định thứ tự khóa và thời điểm ghi khi duyệt | Bổ sung vào hợp đồng API |
| A5 | Trung bình | Chưa nêu cách hiển thị đề xuất chưa kiểm lại | Thêm nhãn ngày kiểm tra (T6) |
| A6 | Trung bình | Hàm đối chiếu có sẵn cần dữ liệu MRP, xem liên kết sẽ rất nặng | Giới hạn đầu vào theo mặt hàng và kho |
| A7 | Trung bình | Giới hạn 400 dòng nhu cầu quá thấp với kỳ dài | Nâng lên 1.000 |
| A8 | Thấp | Ba task ghi song song nhưng sửa cùng tệp; một task thiếu tệp kiểm thử; sáu quy tắc chưa gắn với giai đoạn A | Sửa tasks và bảng truy vết |

Sau khi sửa, kiểm tra lại cho kết quả:

| Chỉ số | Kết quả |
|---|---|
| Yêu cầu FR có task triển khai và task kiểm thử | 24/24 |
| Quy tắc BR có task triển khai và task kiểm thử | 13/13 |
| Tiêu chí SC có task | 7/7 |
| Tiêu chí nghiệm thu có task kiểm chứng | 46/46 |
| Trường dữ liệu của hai DocType được task dẫn chiếu | 47/47 |
| Task không gắn yêu cầu | 0 |
| Xung đột với Constitution | 0; T3 và T4 cần chủ dự án duyệt |

Các số này chứng minh tài liệu nhất quán, **không** chứng minh phần mềm chạy đúng. Bảng đầy đủ: [traceability.md](traceability.md).

## 7. Tài liệu cần duyệt

Theo thứ tự nên đọc:

1. Tài liệu này.
2. [plan.md](plan.md): kiến trúc, tệp bị ảnh hưởng, thiết kế trang.
3. [contracts/permissions.md](contracts/permissions.md): quyền và phép đọc nội bộ.
4. [contracts/procurement-planning.md](contracts/procurement-planning.md): vòng đời, duyệt, tính tiền.
5. [data-model.md](data-model.md): hai DocType, migrate và khôi phục.
6. [quickstart.md](quickstart.md): site cô lập và cách kiểm chứng.
7. [tasks.md](tasks.md): thứ tự triển khai.
8. [checklists/design-review.md](checklists/design-review.md): 32 mục, để trống cho người duyệt.

Tham khảo khi cần: [spec.md](spec.md), [scenarios.md](scenarios.md), [acceptance.md](acceptance.md), [native-integration.md](native-integration.md), [research.md](research.md).

## 8. Duyệt thiết kế sẽ cho phép gì

Duyệt T1–T8 có nghĩa là thiết kế được chấp nhận. Các việc sau vẫn cần cho phép riêng: viết mã, migrate, tạo site, cấp quyền, bật phát hành, tạo chứng từ kiểm thử, sửa BPMN, commit, push, merge và triển khai.
