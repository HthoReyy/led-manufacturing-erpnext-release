# Hướng dẫn sử dụng

Mở `http://localhost:18511`, đăng nhập rồi chọn **Bảng kế hoạch** ở menu trái. Kế hoạch đang xem được chọn ở ô trên cùng.

Nếu trình duyệt báo không kết nối được: trong VS Code mở tab **Ports**, bấm **Forward a Port**, nhập `18511`, rồi mở lại địa chỉ trên.

## Ai làm gì

| Việc | Nhân viên kế hoạch | Quản lý sản xuất | Mua hàng |
|---|---|---|---|
| Xem mọi bước | Có | Có | Có |
| Lập kế hoạch, tính lại, đổi nhà cung cấp, sửa tồn đầu kỳ | Có | Có | |
| Duyệt kế hoạch | | Có | |
| Tạo Lệnh sản xuất nháp | Có | Có | |
| Tạo Đơn mua hàng nháp | | Có | Có |
| Thử kịch bản máy hỏng, bảo trì | Có | Có | Có |
| Áp dụng hoặc gỡ phương án | | Có | |

Hai dòng tạo đơn dựa vào quyền tạo chứng từ của ERPNext mà tài khoản demo đang có.

## Lập kế hoạch cho kỳ mới

1. Bấm **⋯ → Kế hoạch mới**. Ngày lập là hôm nay; kỳ bán được điền sẵn là quý kế tiếp chưa có kế hoạch và còn đủ thời gian mua, sản xuất.
2. Bấm **Tạo và tính**. Mục **Cần chú ý** ở trang Tổng quan cho biết vật tư nào về trễ, lô nào không đủ giờ máy.
3. Xem các bước 1 đến 4. Sửa xong thì kế hoạch tự tính lại.
4. Quản lý bấm **Duyệt kế hoạch**. Từ đây số liệu được chốt. Muốn thay đổi thì mở chứng từ kế hoạch, hủy và lập bản sửa đổi.

![Tổng quan](images/1-overview.png)

## Bước 1. Dự báo bán

Chọn sản phẩm để xem số bán **mỗi ngày** và **cả kỳ**. Sai số (WAPE) càng thấp càng tốt. Sản phẩm được đặt không đều có sai số từng ngày
rất cao; với nhóm này hãy dùng tổng tuần hoặc tổng kỳ.

![Dự báo](images/2-forecast.png)

## Bước 2. Sản lượng

Cần sản xuất = dự kiến bán + tồn an toàn − tồn đầu kỳ. Tồn đầu kỳ lấy từ tồn cuối của kế hoạch liền trước; bấm **Sửa tồn đầu kỳ** nếu bạn
có số kiểm kê. Mỗi tuần bán có một lô cho mỗi sản phẩm, làm xong và kiểm tra xong trước tuần đó. Trước kỳ nghỉ như Tết, lô tự bắt đầu sớm hơn.

Sau khi duyệt, bấm **Tạo … Lệnh sản xuất nháp**, rồi kiểm tra và gửi (Submit) từng lệnh trong ERPNext.

![Sản lượng](images/3-production.png)

## Bước 3. Vật tư và nhà cung cấp

Hệ thống chọn nơi có **tổng tiền thấp nhất** trong các nhà cung cấp **giao kịp** và có tỷ lệ đúng hẹn đạt mức tối thiểu (mặc định 90%).
Bấm **So sánh** để xem mọi báo giá và **Chọn** nơi khác. Lựa chọn của bạn được giữ khi tính lại.

Ô **Lần đặt tiếp theo** cho biết ngày phải đặt và số tiền. Sau khi duyệt, bấm **Tạo Đơn mua hàng nháp**: mỗi nhà cung cấp và ngày đặt có một đơn.
Giá lấy từ **Bảng giá** (Item Price) có ghi nhà cung cấp; tỷ lệ đúng hẹn nằm trên hồ sơ Nhà cung cấp.

![So sánh nhà cung cấp](images/10-suppliers.png)

## Bước 4. Điều hành sản xuất

Ví dụ máy lắp ráp số 1 hỏng 7 ngày:

1. Chọn **Hỏng máy**, chọn máy, ngày bắt đầu, số ngày và số giờ tăng ca tối đa mỗi ngày.
2. Bấm **So sánh phương án**. Bốn thẻ cho thấy mỗi cách để lại bao nhiêu lô trễ, có hết hàng không và tốn thêm bao nhiêu.
3. Quản lý bấm **Áp dụng**. Ngày xong dự kiến và chi phí tăng ca được ghi vào các Lệnh sản xuất còn nháp. **Gỡ** sự cố thì các ngày trở lại như trước.

**Lỡ tuần bán** nghĩa là lô xong sau khi tuần bán của nó bắt đầu. Nếu vẫn ghi **Hết hàng: Không** thì tồn an toàn đủ bù.

Với bảo trì, bấm **Tìm ngày bảo trì tốt nhất** để xem năm ngày bắt đầu ít ảnh hưởng nhất trong 8 tuần tới.

![Bốn phương án](images/13-responses.png)

## Bước 5. Giá thành lô

Giá chuẩn được chốt khi tính kế hoạch. Lô chưa làm hiện chi phí **dự kiến**; lô đã làm hiện chi phí **thực tế** từ Lệnh sản xuất, Thẻ công việc và
phiếu kho. Chênh lệch tách thành bốn nguyên nhân: giá vật tư, lượng vật tư, giờ công và giờ máy, tăng ca. Lô vượt chuẩn từ 5% được đưa lên đầu.
Bấm **Chi tiết** để xem từng vật tư.

![Giá thành](images/16-cost.png)

## Kịch bản trình bày khoảng 10 phút

Dữ liệu demo có Quý 4/2026 gần làm xong, Quý 1/2027 đã duyệt và Quý 2/2027 còn nháp.

1. `kehoach`: mở **Quý 2/2027**, xem bước 1 đến 3, so sánh và đổi một nhà cung cấp.
2. `quanly`: duyệt Quý 2/2027, tạo Lệnh sản xuất nháp.
3. `muahang`: tạo Đơn mua hàng nháp.
4. `quanly`: mở **Quý 1/2027**, bước 4, thử máy Final Assembly Bench 1 hỏng 7 ngày, rồi tìm ngày bảo trì.
5. `quanly`: mở **Quý 4/2026**, bước 5, xem các lô vượt chuẩn và nguyên nhân.

Xong thì chạy `python scripts/demo_site.py restore demo` để trả dữ liệu về ban đầu.
Nếu trình bày vào ngày khác, hãy nạp lại dữ liệu theo lệnh trong [README](../README.md#chạy-bản-demo), nếu không các lô sẽ bị tính là trễ.

## Điều cần biết

- Hệ thống không theo dõi giao hàng nên tồn thành phẩm trong kỳ là số dự kiến. Hãy nhập tồn đầu kỳ khi có số thật.
- Kỳ bán càng xa ngày lập thì dự báo càng kém chắc chắn.
- ERPNext không cho sửa chi phí tăng ca trên Lệnh sản xuất đã gửi. Nếu áp dụng tăng ca sau khi gửi, hãy ghi khoản này vào lúc hoàn thành sản xuất, nếu không
  giá thành thực tế sẽ thiếu phần tăng ca.
- Bấm **Đã đóng** trên chứng từ kế hoạch khi kết thúc kỳ để kế hoạch không còn giữ vật tư và giờ máy.
