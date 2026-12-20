# Nội dung báo cáo: hành trình tích hợp từ dự báo đến theo dõi sản xuất

Bản thảo cho báo cáo. Mọi số lấy từ [bằng chứng](evidence.md), trên dữ liệu tổng hợp. Phần riêng của 006–008 nằm ở
[nội dung báo cáo 006–008](../integration-006-008/report-content-vi.md).

## 1. Câu hỏi cần trả lời

Các chức năng 001–008 đã được kiểm thử riêng. Còn một câu hỏi: khi ghép lại, một con số dự báo có đi được tới quyết định mua, hàng trong kho và
lệnh sản xuất hay không, và có lần ngược lại được không?

## 2. Cách chứng minh

Một hành trình duy nhất trên một site cô lập, cùng Company, cùng sản phẩm, cùng kho. Mỗi vai trò đăng nhập riêng và chỉ làm phần việc của mình.
Việc phát hành yêu cầu mua đi qua đúng chốt kiểm soát của Feature 003: chứng nhận trên mã nguồn cuối, bật cho site này, dùng, rồi tắt.

| Chặng | Kết quả |
|---|---|
| Dự báo và hai đơn hàng → kế hoạch vật tư | Cần mua 776 tản nhiệt: 720 cho hai đơn, 56 cho dự báo của những ngày chưa có đơn |
| Đề xuất mua → duyệt | So sánh hai nhà cung cấp; duyệt xong chưa có chứng từ mua nào |
| Phát hành có kiểm soát | 6 Material Request, gửi lại yêu cầu không sinh bản trùng |
| Mua và nhận hàng | Một Purchase Order 776, nhận lần đầu 500 |
| Kế hoạch sản xuất → lệnh | Lệnh A 400 và B 320 từ chính hai đơn hàng đó |
| Sự cố | Nhà cung cấp trễ, khách B cần sớm: B sẽ trễ 6 ngày |
| Lập lại thứ tự | B hết trễ; phần thiếu 220 **không giảm**, chuyển sang lệnh A vốn chờ được |
| Thực hiện | B nhập 100/320; nhận nốt 276; mọi vấn đề tự đóng theo chứng từ |

## 3. Đối chiếu

- Yêu cầu = đặt = nhận = 776.
- Tồn cuối 456 = nhận 776 − chuyển cho lệnh B 320. Bin và sổ kho cho cùng một số.
- Không có yêu cầu mua nào bị tạo hai lần, kể cả từ Production Plan.

## 4. Mức liên kết thật

Đơn hàng là điểm nối. Kế hoạch mua ghi tên đơn hàng, lệnh sản xuất cũng ghi tên đơn hàng. Nhờ đó nút **Planning Origin** đi ngược từ lệnh B tới dự báo,
kế hoạch, đề xuất, yêu cầu mua, đơn mua và phiếu nhận. Không có liên kết trực tiếp từ dự báo sang lệnh, và tồn kho là chung nên không thể nói một chiếc
tản nhiệt cụ thể của phiếu nhận nào đã vào lệnh nào. [Chi tiết](lineage.md).

## 5. Một kết quả kỹ thuật: tìm đúng chỗ chậm

Lần ghép đầu tiên, một phép tính kế hoạch mất 254 giây. Đo chi tiết cho thấy khoảng 98% thời gian là hỏi lại quyền đọc của cùng những chứng từ, không phải
khoá hay phép tính. Dùng lại câu trả lời "được đọc" trong phạm vi một lần tính đưa thời gian xuống 3,8 giây với kết quả giống hệt. Không khoá nào bị bỏ,
không quyền nào được nới, và câu trả lời từ chối không bao giờ được lưu lại. [Số đo](performance.md).

## 6. Giới hạn phải nêu

- Dữ liệu tổng hợp, ba lệnh mở, một người dùng mỗi lúc. Chưa kiểm định tải.
- Mỗi lần duyệt mua hoặc phát hành giữ khoá 6–10 giây; người lưu chứng từ liên quan phải chờ.
- Hành trình trên trình duyệt do bộ thao tác tự động bấm. Chủ dự án chưa tự thao tác các bước 4, 11, 12.
- Dữ liệu phải dựng lại theo ngày trình diễn. Hóa đơn và thanh toán không nằm trong hành trình này.
- Kết quả chứng minh hệ thống tính và kiểm soát đúng; không chứng minh hiệu quả ở nhà máy thật.
