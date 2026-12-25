# Kịch bản demo trước hội đồng

Khoảng 12 phút trình bày, kèm danh sách kiểm tra, câu hỏi thường gặp và phương án dự phòng.

Dữ liệu demo tính theo **ngày nạp**, nên tài liệu gọi ba kế hoạch theo vai trò:

| Trong tài liệu này | Khi nạp ngày 24/12/2026 | Trạng thái |
|---|---|---|
| **Quý đang chạy** | Quý 4/2026 | Đã duyệt, các lô gần làm xong |
| **Quý kế** | Quý 1/2027 | Đã duyệt, đang mua hàng và bắt đầu sản xuất |
| **Quý nháp** | Quý 2/2027 | Vừa lập, chưa duyệt |

Nạp vào quý khác thì cả ba dời theo. **Hãy đọc số trên màn hình**, không đọc số trong tài liệu. Số ví dụ dưới đây là của lần nạp 24/12/2026.

## 1. Chuẩn bị

**Trước một ngày**, trên đúng máy sẽ dùng:

- [ ] `docker compose up -d`, rồi `docker compose exec app demo today`: dữ liệu theo ngày hiện tại. Nếu demo vào ngày đầu quý thì phải chạy lại đúng ngày đó, vì ba kế hoạch đổi vai.
- [ ] Chạy thử trọn kịch bản một lần, bấm giờ, ghi lại các số sẽ nói.
- [ ] Chạy thử khi tắt mạng. Bản demo không cần Internet sau lần cài đầu.
- [ ] Quay video một lần chạy trọn vẹn và lưu ảnh từng màn hình, để dự phòng.
- [ ] `docker compose exec app demo restore demo`: trả dữ liệu về ban đầu sau khi chạy thử.

**Trước 30 phút:**

- [ ] Cắm nguồn, tắt chế độ ngủ và thông báo, đặt độ phân giải của máy chiếu.
- [ ] Mở ba cửa sổ trình duyệt riêng (hồ sơ khác nhau, hoặc một cửa sổ thường, một ẩn danh, một trình duyệt khác), mỗi cửa sổ đăng nhập một người: `kehoach`, `quanly`, `muahang`.
- [ ] Ở mỗi cửa sổ, mở **Bảng kế hoạch** một lần để trang nạp xong. Phóng to 110–125% nếu phòng rộng.
- [ ] Mở sẵn [sơ đồ tổng quan](bpmn/QT-00_tong_quan.svg) ở một tab.

## 2. Các bước trình bày

### 0:00. Bài toán (1 phút, sơ đồ tổng quan)

> Đầu một quý, xưởng đèn LED phải lập kế hoạch cho quý sau nữa: bán bao nhiêu, làm bao nhiêu, mua gì của ai, máy hỏng thì sao, và mỗi lô tốn bao nhiêu.
> Sản phẩm trả lời năm câu hỏi đó trên cùng một trang, ngay trong ERPNext. Dữ liệu là giả lập, vì nhóm không có doanh nghiệp để khảo sát.

Chỉ sơ đồ QT-00: năm bước, một điểm duyệt, rồi mua hàng, sản xuất và theo dõi.

### 1:00. Dự báo bán (2 phút, `kehoach`, quý nháp, bước 1)

1. Chọn quý nháp ở ô trên cùng. Trang Tổng quan cho thấy tổng bán, sản lượng, tiền mua và mục **Cần chú ý**.
2. Mở **1. Dự báo bán**, chọn đèn 9W. Chỉ dự báo từng tuần và hai thẻ sai số.
3. Chọn đèn **Industrial Custom**: nhãn **Thất thường** và cảnh báo.

> Phương pháp chính là PPC-WLS, theo bài báo của nhóm. Seasonal Naive là mốc so sánh. Hệ thống luôn hiện sai số của cả hai, kể cả khi PPC-WLS kém hơn.
> Với loại đèn làm theo dự án, không phương pháp nào dự báo tốt, và trang nói thẳng điều đó.

### 3:00. Sản lượng và tồn an toàn (2 phút, `kehoach`, bước 2)

1. Đọc công thức: cần sản xuất = dự kiến bán + tồn an toàn − tồn đầu kỳ.
2. Chỉ dòng giải thích tồn an toàn, rồi bấm **Đổi cách tính tồn an toàn**, đặt mức phục vụ **98%**, bấm **Tính** (vài giây). Tồn an toàn và sản lượng thay đổi.
3. Chỉ cột **Làm sớm** trong bảng lô.

> Tồn an toàn không đặt tay. Nó lấy từ sai số dự báo của 14 ngày tại 12 thời điểm trong quá khứ, theo công thức (5) của bài báo.
> Ngày nào máy kín việc, một phần lô được làm sớm hơn, chừng nào giữ hàng còn rẻ hơn tăng ca.

### 5:00. Vật tư và nhà cung cấp (2 phút, `kehoach`, bước 3)

1. Chỉ ô **Lần đặt tiếp theo**.
2. Bấm **So sánh** ở chip LED 3030. Pearl Opto rẻ nhất nhưng hay trễ; đọc cột đúng hẹn và lý do hệ thống chọn.
3. Bấm **Chọn** một nơi khác và nhập lý do. Lý do được lưu vào lịch sử của kế hoạch.

> Hệ thống không chọn nơi rẻ nhất, mà chọn nơi rẻ nhất trong số giao kịp và đủ tin cậy. Tỷ lệ đúng hẹn học từ các Phiếu nhập kho. Con người vẫn quyết định cuối cùng.

### 7:00. Duyệt và tạo đơn (1 phút 30, `quanly`, rồi `muahang`)

1. `quanly`: tải lại quý nháp, bấm **Duyệt kế hoạch**. Mở bước 2, bấm **Tạo … Lệnh sản xuất nháp**.
2. `muahang`: tải lại, mở bước 3, bấm **Tạo Đơn mua hàng nháp**. Mở một đơn để thấy đây là Đơn mua hàng thật của ERPNext.

> Người lập không tự duyệt được, và máy chủ kiểm tra quyền này chứ không chỉ ẩn nút. Đơn luôn là nháp: con người kiểm tra rồi mới gửi.

### 8:30. Máy hỏng (2 phút, `quanly`, quý kế, bước 4)

1. Mở quý kế, bước **4. Điều hành sản xuất**. Chỉ bảng tải máy theo tuần.
2. Chọn **Hỏng máy**, máy **Final Assembly Bench 1**, từ hôm nay, **7 ngày**, tăng ca 2 giờ. Bấm **So sánh phương án**.
3. Đọc bốn thẻ, bấm **Áp dụng** ở phương án được đề xuất.

> Ví dụ của lần nạp 24/12/2026: không làm gì thì 2 lô trễ, 1 lô lỡ tuần bán. Dùng máy cùng loại kết hợp tăng ca khoảng 11 giờ thì không lô nào trễ, tốn thêm khoảng 324.500 đồng.
> Tăng ca được giữ trong giới hạn của Bộ luật Lao động.

### 10:30. Theo dõi và giá thành (1 phút 30, `quanly`, quý đang chạy)

1. Bước 1, bấm **So với đơn đã nhận**: dự báo và số đã đặt, đề xuất làm thêm hay làm bớt.
2. Bước 5: các lô vượt chuẩn từ 5% ở trên cùng. Bấm **Chi tiết** một lô, chỉ năm nguyên nhân.

> Tổng năm nguyên nhân luôn bằng đúng chênh lệch giữa thực tế và chuẩn. Quản lý biết ngay do giá mua, do dùng nhiều vật tư, do hỏng, do làm chậm hay do tăng ca.

### 12:00. Kết

> Mỗi công thức đều có nguồn trong tài liệu cơ sở lý thuyết, mỗi giả định đều được ghi rõ. Hướng phát triển là thử với dữ liệu của một doanh nghiệp thật.

**Xong**, chạy `docker compose exec app demo restore demo`.

**Chỉ có 5 phút?** Giữ các mục 0:00, 1:00, 7:00 và 8:30.

## 3. Câu hỏi hội đồng có thể hỏi

**Dữ liệu giả lập thì kết quả có ý nghĩa gì?**
Nó cho thấy quy trình và phép tính chạy đúng, từ dự báo đến giá thành, và cho phép kiểm tra lại vì cùng hạt giống luôn ra cùng dữ liệu. Nó **không** chứng minh doanh nghiệp
sẽ tiết kiệm bao nhiêu. Mỗi giả định và lý do nằm ở [DU_LIEU_DEMO.md](DU_LIEU_DEMO.md).

**PPC-WLS có tốt hơn phương pháp đơn giản không?**
Không phải lúc nào cũng vậy. Đo bằng sai số của tổng 14 ngày trên dữ liệu demo, PPC-WLS tốt hơn ở 4 trong 6 trường hợp của hai loại downlight. Với đèn công nghiệp thất thường,
Seasonal Naive tốt hơn ở cả ba kế hoạch. Vì vậy trang luôn hiện cả hai.

**PPC-WLS làm gì, nói ngắn gọn?**
Bốn mô hình dự báo theo ngày, 7, 14 và 28 ngày. Bốn dự báo này thường không khớp nhau, ví dụ tổng 7 ngày lẻ khác dự báo tuần. PPC-WLS điều chỉnh để chúng khớp, tin nhiều hơn vào mức
có sai số nhỏ, và giữ tổng 14 ngày đầu không lệch quá 5% so với dự báo ngày. 14 ngày là khoảng mà quyết định bổ sung hàng phụ thuộc vào.

**ERPNext v16 đã có Sales Forecast, Master Production Schedule và báo cáo MRP. Nhóm làm thêm gì?**
Trong ERPNext, số lượng của Sales Forecast do người dùng nhập, và MRP lấy nhà cung cấp mặc định của vật tư. App thêm: dự báo từ lịch sử có đo sai số; tồn an toàn tính từ sai số đó;
san tải theo giờ máy của từng công đoạn; so sánh nhà cung cấp theo giá bậc, hạn giao và độ đúng hẹn đo được; mô phỏng sự cố; và tách nguyên nhân chênh lệch giá thành.
Đơn mua, lệnh sản xuất, kho và kế toán vẫn là của ERPNext.

**Vì sao không tự gửi đơn mua?**
Đơn mua là cam kết tiền. Hệ thống tính và soạn nháp, con người chịu trách nhiệm gửi.

**Vì sao đèn công nghiệp có tồn an toàn bằng 0?**
Ở cả 12 thời điểm đo, dự báo đã cao hơn nhu cầu thật, nên bản thân dự báo đã có phần dư. Nhóm coi đây là giới hạn: 12 điểm là ít, và loại hàng này nên làm theo đơn.
(Câu trả lời này đúng với Quý 2/2027 của lần nạp 24/12/2026. Xem lại số trên màn hình.)

**Bảng theo dõi cho thấy nhu cầu lệch xa dự báo. Vậy kế hoạch sai?**
Kế hoạch lập trước quý bán ba tháng, nên lệch là bình thường, nhất là đèn 12W đang tăng nhanh. Ở lần nạp 24/12/2026, 12W bán vượt dự báo 31% và đèn công nghiệp chỉ đạt khoảng một phần tư.
Vì vậy hệ thống có bước so với đơn đã nhận, dự báo lại phần còn lại và đề xuất làm thêm hay bớt.

**San tải có phải tối ưu không?**
Không. Đó là heuristic dời việc về ngày trước, có cơ sở từ Dixon và Silver (1981). Lời giải tối ưu bằng quy hoạch nguyên là hướng phát triển.

**Các con số 95%, 20%, 90% lấy ở đâu?**
Mức phục vụ 95% nằm trong khoảng bài báo thử. Chi phí giữ hàng 20% mỗi năm và ngưỡng đúng hẹn 90% là giả định của nhóm, người dùng đổi được trên chứng từ kế hoạch.
Danh sách đầy đủ ở mục 6 của [CO_SO_LY_THUYET.md](CO_SO_LY_THUYET.md).

**Nhiều sản phẩm hơn thì có chạy nổi không?**
Phần tính của 200 sản phẩm trong 91 ngày mất 49,5 giây trên máy phát triển (giới hạn đặt ra là 120 giây). Nhóm chưa đo phần đọc và ghi ERPNext ở quy mô đó.

**Hai người cùng bấm tạo đơn thì sao?**
Không tạo trùng. Người đến sau phải chờ người trước xong, rồi hệ thống đọc lại và thấy đơn đã có. Đã thử với hai người đăng nhập cùng bấm một lúc.

**Vì sao không có bán hàng, giao hàng?**
Ngoài phạm vi. Đơn bán hàng chỉ là lịch sử để dự báo. Hệ quả: tồn thành phẩm trong kỳ là số dự kiến, và người dùng nên nhập số kiểm kê ở đầu kỳ.

**Làm sao biết các công thức đúng?**
52 kiểm thử thuật toán, 25 kiểm thử trên ERPNext và một hành trình 16 bước trên trình duyệt. GitHub chạy lại hai nhóm đầu trên một máy sạch mỗi khi mã trên `main` thay đổi.

## 4. Phương án dự phòng

| Sự cố | Làm gì |
|---|---|
| Lỡ bấm sai, dữ liệu rối | `docker compose exec app demo restore demo` (dưới một phút), tải lại trang |
| Trang trắng hoặc báo mất kết nối | `docker compose restart app`, đợi khoảng 20 giây, tải lại |
| Nút tạo đơn không có | Kế hoạch chưa duyệt, đã có đủ đơn, hoặc sai người. Trang ghi lý do ngay tại chỗ đó |
| Mọi lô đều trễ | Dữ liệu cũ. Không nạp lại giữa buổi; chuyển sang video, giải thích bằng ảnh |
| Máy không chạy được | Máy thứ hai đã cài sẵn, rồi đến video, rồi đến ảnh trong `docs/images/huong-dan/` |
