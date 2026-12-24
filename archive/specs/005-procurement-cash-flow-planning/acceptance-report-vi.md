# Báo cáo nghiệm thu Feature 005

**Lập kế hoạch mua hàng và lịch tiền mua hàng** · 2026-12-20 01:21 UTC (ngày trên site 2026-12-20) · Site kiểm thử cô lập, dữ liệu tổng hợp

## Kết luận

**52/52 tiêu chí đã được xác minh trên mã nguồn cuối, kể cả AC-52.** Phù hợp để trình diễn và nghiên cứu. Chưa phù hợp để vận hành hằng ngày.

Báo cáo này đề nghị nghiệm thu. Quyết định nghiệm thu thuộc về chủ dự án.

## AC-52 đã được xử lý thế nào

| | Trước | Sau |
|---|---|---|
| Tồn kho đổi trong lúc đang tính phê duyệt | Vẫn duyệt, 2.574.000 VND hiển thị là đã kiểm tra | **Từ chối, không lưu gì** |
| Dữ liệu dùng để quyết định | Đọc lúc bắt đầu tính | Đọc lại dữ liệu mới nhất ngay trước khi lưu |
| Người khác lưu chứng từ đúng lúc đó | Không bị chặn, không được phát hiện | Chờ vài giây, lưu sau khi phê duyệt xong |

Đã thử với phiếu nhập kho, đơn bán, đơn mua và yêu cầu mua thật trên ERPNext. Cả bốn loại thay đổi đều bị phát hiện trước khi lưu. Thay đổi hợp lệ sau khi duyệt được lần kiểm tra kế tiếp báo lại, và số tiền rời khỏi phần đã kiểm tra.

BR-006 giữ nguyên. Không sửa Feature 003, ERPNext hay dữ liệu nghiên cứu.

## Nhiều forecast đã duyệt cùng kỳ

Các phiên bản được phép cùng tồn tại. Hệ thống không tự chọn bản mới nhất. Khi có xung đột, Planner phải xác nhận phiên bản dùng cho lần mua; lựa chọn được lưu trong lịch sử. Forecast khác kỳ hoặc khác sản phẩm không ảnh hưởng.

## Kết quả kiểm tra trên mã nguồn cuối

| Kiểm tra | Kết quả |
|---|---|
| Python, toàn bộ Feature 001–005 | 472/472 |
| Giao diện | 13/13 |
| Thay đổi nguồn và tranh chấp khi duyệt | 11/11 |
| Hết hạn báo giá, forecast, bản sửa đổi, tranh chấp | 16/16 |
| Hồ sơ phát hành Feature 003 và mua hàng gốc | 23/23; từ chối fingerprint sai |
| Từ nhu cầu đến phê duyệt, phân quyền | 20/20 |
| Công nợ, tạm ứng, hóa đơn, chứng cứ riêng tư | 15/15, 1/1 và 1/1 |
| Truy cập trực tiếp qua Frappe | 269/269 |
| Trình duyệt | Đạt: chọn forecast, so sánh, phê duyệt bị gián đoạn, lịch tiền, từ chối người không có quyền |
| Đối chiếu tiền | Chênh lệch 0 VND |

Một kiểm tra dùng lại kết quả cũ: ảnh hưởng khi ngày hoạch định thay đổi. Phép tính này không đổi.

## Giới hạn cần biết trước khi nghiệm thu

1. **Vẫn chậm, và chậm hơn báo cáo trước**: phê duyệt 174 đến 291 giây, bàn giao đến 395 giây trên dữ liệu kiểm thử. Thời gian tăng theo số chứng từ mua. Chưa phù hợp vận hành hằng ngày.
2. **Khi lưu phê duyệt, người dùng ở mọi Company phải chờ 7 đến 9 giây** nếu lưu chứng từ kho, đơn hàng hoặc kế hoạch. Đây là cái giá của cách sửa đã chọn.
3. Nếu người khác lưu liên tục quá 15 giây, phê duyệt bị từ chối và cần làm lại.
4. Dữ liệu là tổng hợp, trên một site cô lập. Kết quả không chứng minh hiệu quả trong nhà máy thật.

## Đề nghị chủ dự án

| Quyết định | Đề nghị |
|---|---|
| Nghiệm thu cho trình diễn và nghiên cứu | Đề nghị nghiệm thu |
| Vận hành hằng ngày | Chưa. Cần giảm thời gian tính trước |
| Commit, push, merge, triển khai, Feature 006 | Chưa thực hiện, chờ chỉ thị riêng |
| 32 mục trong phiếu duyệt thiết kế | Thuộc người duyệt, vẫn để trống |

## Hồ sơ

- Chi tiết: [final-qualification.md](final-qualification.md)
- Nguyên nhân và cách sửa AC-52: [ac52-correction-report.md](ac52-correction-report.md)
- Gói bằng chứng: `verification/f005-ac52-closure-20261219/feature005-ac52-closure-*.zip`, kèm tệp `.sha256`
