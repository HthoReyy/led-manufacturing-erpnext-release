# Nội dung báo cáo: điều hành sản xuất, lập lại kế hoạch và xử lý vấn đề

Bản thảo cho phần Features 006–008. Mọi số lấy từ [bằng chứng](evidence.md), trên dữ liệu tổng hợp.

## 1. Vấn đề

Trước khi có ba chức năng này, người lập kế hoạch gặp bốn khó khăn:

- Trang điều hành xét từng lệnh sản xuất riêng lẻ. Kho có 10, hai lệnh cùng cần 10 thì cả hai đều báo đủ vật tư.
- Một lệnh đã nhập kho một phần bị báo "cần kiểm tra", nên không thấy được tiến độ thật.
- Khi nhà cung cấp trễ hoặc khách cần sớm hơn, không có cách so sánh các thứ tự làm việc trước khi quyết định.
- Không có nơi ghi ai đang xử lý vấn đề nào.

Hai lỗi đầu được tái hiện bằng kiểm thử trên mã cũ trước khi sửa.

## 2. Giải pháp

**Tình trạng vật tư và tiến độ (006).** Mỗi đơn vị tồn kho chỉ được tính cho một lệnh. Thứ tự là: phần đã giữ chỗ trong ERPNext, lệnh đang chạy, ưu tiên đã duyệt, ngày kết thúc kế hoạch sớm hơn. Mỗi lệnh có hai thông tin riêng: vật tư (đủ, chờ hàng, thiếu, cần kiểm tra) và tiến độ (đúng hạn, có nguy cơ trễ, trễ). Nhờ vậy một lệnh vừa thiếu vừa trễ được hiện đủ cả hai. Đây là phân tích, không phải giữ chỗ trong kho, và màn hình ghi rõ điều đó.

**Lập lại kế hoạch có kiểm soát (007).** Người lập kế hoạch đổi thứ tự các lệnh chưa bắt đầu tại máy chính và xem kết quả trước–sau. Một quản lý khác phải duyệt. Hệ thống giữ các chứng từ nguồn trong lúc duyệt, nên không thể duyệt trên số cũ. Việc duyệt không tự sửa Work Order: quản lý sửa ngày trên ERPNext, hệ thống chỉ theo dõi đã làm hay chưa. Cách này giữ ERPNext là nguồn dữ liệu chính và để con người chịu trách nhiệm thay đổi.

**Danh sách vấn đề (008).** Hệ thống phát hiện bảy loại vấn đề từ chứng từ gốc và gán vai trò phụ trách. Người dùng nhận việc và ghi chú, nhưng không ai đóng vấn đề bằng tay. Vấn đề chỉ đóng khi chứng từ gốc cho thấy đã hết, và mở lại cùng bản ghi nếu tái diễn.

## 3. Ví dụ

Hai đơn hàng dùng chung tản nhiệt nhôm. Kho còn 500 cái; 220 cái đang đặt mua.

| | Lệnh A, 400 sản phẩm | Lệnh B, 320 sản phẩm |
|---|---|---|
| Ban đầu | Đủ vật tư | Làm được ngay 100, thiếu 220, hàng về sau 3 ngày |

Nhà cung cấp lùi ngày giao tới T+9, khách của B cần hàng ngày T+4 (T là ngày lập kế hoạch).

| | Giữ thứ tự cũ | Đưa B lên trước |
|---|---:|---:|
| Số lệnh trễ | 1 | 0 |
| Tổng ngày trễ | 6 | 0 |
| Dòng vật tư thiếu | 1 | 1 |

B xong ngày T+1 và kịp hạn. A phải chờ 220 cái tới T+9, vẫn kịp ngày giao T+12. Số vật tư thiếu **không giảm**: phương án chỉ chuyển phần thiếu sang lệnh có thể chờ, không tạo ra hàng.

Sau khi quản lý duyệt và sửa ngày, mọi vấn đề tự đóng ở lần kiểm tra tiếp theo. Lệnh B được chuyển vật tư, ghi công đoạn và nhập 100 thành phẩm; trang điều hành hiện đúng 100/320. Khi hàng về, A chuyển sang đủ vật tư.

## 4. Kết quả kiểm thử

- 526 kiểm thử Python và 50 kiểm thử giao diện đều đạt.
- 100 kiểm tra trên site cô lập đạt, gồm quyền của 12 tài khoản và các thao tác đồng thời.
- Hành trình 26 bước chạy trọn trên trình duyệt, số liệu khớp chứng từ ERPNext.
- Không hành động nào của 007 và 008 làm thay đổi chứng từ gốc.
- Duyệt một phương án mất trung vị 0,4 giây khi máy chủ rảnh và khoảng 2,9 giây trong hành trình demo.

## 5. Giới hạn

- Dữ liệu là tổng hợp, chỉ có ba lệnh đang mở. Kết quả chứng minh hệ thống tính và kiểm soát đúng, **không** chứng minh hiệu quả ở nhà máy thật hoặc tốc độ với dữ liệu lớn.
- Phương án xếp theo ngày cho một máy chính, không phải lịch tối ưu cho cả xưởng.
- Chưa có chuỗi thực thi liên tục từ dự báo tới lệnh sản xuất thành phẩm. Khi dự báo đổi, hệ thống dẫn người dùng về trang lập kế hoạch vật tư.
- Không quét nền. Vấn đề xuất hiện rồi hết giữa hai lần kiểm tra không được ghi lại.
- Người khác vẫn có thể xuất phần vật tư mà phân tích dành cho một lệnh.

## 6. Hình đề xuất

| Hình | Nội dung |
|---|---|
| [04](browser/screenshots/04-production-control.png) | Vật tư và tiến độ của ba lệnh |
| [05](browser/screenshots/05-materials-of-b.png) | Vì sao lệnh B thiếu 220 |
| [06](browser/screenshots/06-three-problems.png) | Ba vấn đề, ba vai trò phụ trách |
| [09](browser/screenshots/09-plan-again-proposal.png) | So sánh trước và sau |
| [13](browser/screenshots/13-approved-nothing-changed.png) | Đã duyệt, chưa Work Order nào thay đổi |
| [20](browser/screenshots/20-resolved-history.png) | Lịch sử xử lý sau khi nguồn xác nhận đã hết |

Ma trận quyền: [ROLE_PERMISSIONS](../../docs/ROLE_PERMISSIONS.md). Truy vết yêu cầu tới kiểm thử: [evidence](evidence.md#truy-vết-tiêu-chí).
