# Báo cáo tích hợp Features 001–009

Dành cho hội đồng. Dữ liệu tổng hợp, chạy ngày 2026-12-21 trên một site cô lập. Số chi tiết: [bằng chứng](evidence.md).

## Câu hỏi

Một con số dự báo có đi được tới quyết định mua, hàng trong kho, lệnh sản xuất và giá thành không? Và khi có sự cố, hệ thống giúp người quản lý ra quyết định thế nào?

## Câu chuyện đã chạy

1. **Dự báo và hai đơn hàng** cho ra nhu cầu 770 tản nhiệt nhôm: 720 cho hai đơn, 50 cho những ngày chưa có đơn.
2. **Mua có kiểm soát**: so hai nhà cung cấp, Manager duyệt, rồi mới phát hành 6 yêu cầu mua. Gửi lại yêu cầu không sinh bản trùng. Dữ liệu đổi giữa chừng thì hệ thống từ chối.
3. **Nhận một phần**: 500 trên 770. Lệnh 400 đèn làm được ngay, lệnh 320 đèn thiếu 220 tản nhiệt.
4. **Sự cố**: nhà cung cấp trễ, khách thứ hai cần sớm. Lệnh 320 đèn sẽ trễ 6 ngày.
5. **Đổi thứ tự**: hết trễ. Phần thiếu 220 không biến mất; nó chuyển sang lệnh còn chờ được.
6. **Giá thành**: hệ thống chỉ rõ giá trị đã ghi, chênh lệch so với định mức, chứng từ chứng minh và phần còn thiếu.

## Điều đã chứng minh

- Yêu cầu, đặt và nhận đều là 770. Tiền hàng 29.260.000 đồng giống nhau ở đơn mua, phiếu nhận, sổ kho và sổ cái.
- Số trên màn hình giá thành bằng sổ kho. Lô 50 đèn cao hơn định mức 176.200 đồng, tách hết thành ba lý do: giá mua 84.200, dùng thêm vật tư 84.000, làm lâu hơn 8.000.
- ERPNext vẫn là nơi duy nhất ghi chứng từ, tồn kho và sổ cái. Phần mềm không sửa lõi ERPNext và không ghi thẳng vào sổ.

## Điều không được nói quá

- **Dự báo không nối thẳng sang lệnh sản xuất.** Hai bên gặp nhau ở đơn hàng và ở kho chung.
- **Lệnh đi trọn từ dự báo đến giá thành chưa kết luận được giá**, kể cả khi làm xong, vì tồn đầu kỳ của dữ liệu mẫu ghi giá tượng trưng. Lô kết luận được giá lại là một lô riêng, không xuất phát từ dự báo.
- **Đây chưa phải giá thành đầy đủ**: chưa tách lương và khấu hao, chưa có chi phí sản xuất chung.
- **Chưa sẵn sàng vận hành thật**: mỗi lần duyệt mua hoặc phát hành giữ khoá 6–7 giây và chưa kiểm định tải.
- Kết quả chứng minh hệ thống tính và kiểm soát đúng, chưa chứng minh hiệu quả ở nhà máy thật.

Trình diễn: [kịch bản](demo-script.md). Quy trình đã chạy: [sơ đồ nháp, chưa duyệt](bpmn-draft/05-draft.png).
