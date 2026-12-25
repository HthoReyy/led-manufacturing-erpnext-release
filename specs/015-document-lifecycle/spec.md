# Feature Specification: Vòng đời kế hoạch và chứng từ

**Created**: 2026-12-25 | **Status**: Chờ chủ dự án nghiệm thu

**Input** (chủ dự án, 2026-12-25): đánh giá một báo cáo kiểm tra độc lập, "xem có phần nào đánh giá nói chưa đúng hoặc phát hiện đúng lỗi cần sửa", rồi
"tôi đồng ý sửa các mục trừ mục 4" và "sửa xong code thì nhớ sửa sơ đồ liên quan, rồi hướng dẫn sử dụng nếu cần".

Mục 4 là các cam kết của đề cương chưa có trong sản phẩm (vật tư sẵn sàng theo lô, truy vết thiếu hụt, thêm cách xử lý, mô phỏng cuốn chiếu, đơn đã xác nhận). Feature này không làm phần đó.

## Requirements

Ba quy tắc chủ dự án đồng ý:

- **FR-038**: Kế hoạch đã đóng MUST chỉ xem được: không tạo đơn, không ghi, sửa hay xóa sự cố. Bỏ dấu Đã đóng thì mở lại, trừ khi đã có kế hoạch khác được duyệt cho cùng ngày.
- **FR-039**: Bản nháp có số liệu đã cũ MUST NOT được duyệt. "Cũ" nghĩa là tính lại lúc duyệt cho lô hoặc dòng vật tư khác với bản đã lưu.
- **FR-040**: Hủy kế hoạch MUST xóa Đơn mua hàng và Lệnh sản xuất còn nháp của kế hoạch đó, sau khi hỏi xác nhận có nêu số đơn.

Sửa để đúng với các yêu cầu đã có:

- **FR-041** (FR-008): Một lô hoặc một lần giao MUST NOT có hai đơn còn hiệu lực, kể cả khi vừa tạo lại vừa sửa đổi đơn cũ. Đơn của kế hoạch đã hủy không sửa đổi được.
- **FR-042** (FR-006): Tồn dùng được của kế hoạch sau MUST theo đơn thật: số lượng trên đơn, phần chưa nhận, đơn đóng sớm, đơn gửi ngoài kế hoạch, số lượng trên lệnh, và lô đã xong dù có hao hụt.
  Phần kế hoạch trước chưa đặt vẫn được tính, vì nhu cầu của các lô đó cũng được trừ.
- **FR-043**: Sự cố sửa hoặc xóa trên form MUST theo cùng quy tắc với trang, và ngày xong dự kiến được tính lại.
- **FR-044**: Đổi nhà cung cấp MUST tính lại các đợt giao sau của vật tư đó.
- **FR-045**: Theo dõi kỳ và mô phỏng MUST theo số lượng trên Lệnh sản xuất; lệnh tạo sau khi áp dụng tăng ca MUST có chi phí tăng ca.
- **FR-046**: Việc bị xếp trước ngày sớm nhất có thể làm MUST được tính vào giờ máy thiếu.

## Success Criteria

- **SC-019**: Mỗi yêu cầu trên được tái hiện trên mã cũ `a8ba27c` và có kiểm thử đạt trên mã mới.
- **SC-020**: Trọn vòng duyệt, hủy, sửa đổi, đóng, mở lại chạy được trên trình duyệt.
- **SC-021**: Hướng dẫn, sơ đồ UML và BPMN mô tả đúng các quy tắc này.

## Giới hạn được ghi lại, không sửa

Hai phiên bản BOM của một bán thành phẩm trong một kế hoạch; tồn bán thành phẩm; ngày hết hạn của giá chuẩn; ngày về của hàng sắp về. Xem mục 6 của [CO_SO_LY_THUYET.md](../../docs/CO_SO_LY_THUYET.md).
Hai người cùng duyệt hai kế hoạch trong cùng một giây chưa được chặn.
