# Hướng dẫn sử dụng

Mở `http://localhost:18511`, đăng nhập rồi chọn **Bảng kế hoạch** ở menu trái. Kế hoạch đang xem được chọn ở ô trên cùng.

Nếu trình duyệt báo không kết nối được: trong VS Code mở tab **Ports**, bấm **Forward a Port**, nhập `18511`, rồi mở lại địa chỉ trên.

Mọi số liệu trong bản demo là giả lập. Các giả định và lý do nằm ở [DU_LIEU_DEMO.md](DU_LIEU_DEMO.md).
Nguồn nghiên cứu của từng quy tắc và phép tính nằm ở [CO_SO_LY_THUYET.md](CO_SO_LY_THUYET.md).

## Ai làm gì

| Việc | Nhân viên kế hoạch | Quản lý sản xuất | Mua hàng |
|---|---|---|---|
| Xem mọi bước, so kỳ đang chạy với đơn đã nhận | Có | Có | Có |
| Lập kế hoạch, tính lại, đổi nhà cung cấp, sửa tồn đầu kỳ, đổi cách tính tồn an toàn | Có | Có | |
| Duyệt kế hoạch | | Có | |
| Tạo Lệnh sản xuất nháp | Có | Có | |
| Tạo Đơn mua hàng nháp | | Có | Có |
| Thử kịch bản máy hỏng, bảo trì | Có | Có | Có |
| Áp dụng hoặc gỡ phương án | | Có | |

Hai dòng tạo đơn dựa vào quyền tạo chứng từ của ERPNext mà tài khoản demo đang có.

## Lập kế hoạch cho kỳ mới

1. Bấm **⋯ → Kế hoạch mới**. Ngày lập là hôm nay; kỳ bán được điền sẵn là quý kế tiếp chưa có kế hoạch và còn đủ thời gian mua, sản xuất.
2. Bấm **Tạo và tính**. Mục **Cần chú ý** ở trang Tổng quan cho biết vật tư nào về trễ, máy nào thiếu giờ, bao nhiêu sản phẩm phải làm sớm.
3. Xem các bước 1 đến 4. Sửa xong thì kế hoạch tự tính lại.
4. Quản lý bấm **Duyệt kế hoạch**. Từ đây số liệu được chốt. Muốn thay đổi thì mở chứng từ kế hoạch, hủy và lập bản sửa đổi.

![Tổng quan](images/1-overview.png)

## Bước 1. Dự báo bán

Chọn sản phẩm để xem số bán **mỗi ngày**, **từng tuần** và **cả kỳ**. Dự báo đã tính đến Tết và các ngày lễ trong lịch nhà máy.

Hai thẻ sai số (WAPE) so PPC-WLS với Seasonal Naive trên 84 ngày gần nhất đã biết. Số lớn là sai số của **nhu cầu 14 ngày**: mỗi tuần một lần,
hệ thống so tổng 14 ngày bán thật với dự báo lập vào ngày đó, như bài báo PPC-WLS. Quyết định sản xuất và đặt hàng dùng chính tổng này, nên nhãn
"sát thực tế hơn" dựa vào nó. Dòng nhỏ cho thêm sai số theo ngày và theo tuần. Sai số càng thấp càng tốt.

![Dự báo](images/2-forecast.png)

**Kiểu nhu cầu** được phân loại theo số ngày trung bình giữa hai đơn (ADI) và độ biến động cỡ đơn (CV²), ngưỡng 1,32 và 0,49:
**Đều**, **Dao động**, **Gián đoạn** hoặc **Thất thường**. Cần ít nhất 20 ngày có đơn trong năm qua; ít hơn thì ghi **Chưa rõ**.
Với sản phẩm gián đoạn hoặc thất thường, trang báo không dự báo được từng ngày; hãy lập kế hoạch theo tổng tuần và tổng kỳ.

![Nhu cầu thất thường](images/22-lumpy.png)

### So kỳ đang chạy với đơn đã nhận

Ở kế hoạch đã duyệt và đang chạy, bấm **So với đơn đã nhận** trong mục **Kỳ này đến nay**. Bảng cho biết:

- dự báo và số đã đặt từ đầu kỳ đến hôm qua, chênh lệch bao nhiêu phần trăm;
- dự báo mới cho phần còn lại của kỳ;
- tồn cuối kỳ dự kiến lúc này = tồn đầu + đã làm + còn làm − đã đặt − dự báo phần còn lại;
- đề xuất làm thêm hay làm bớt để về lại mức tồn an toàn, và lô nào chưa bắt đầu còn sửa được.

Kế hoạch đã duyệt **không thay đổi**. Người dùng tự sửa số lượng Lệnh sản xuất nháp trong ERPNext, hoặc nhập tồn cuối dự kiến làm tồn đầu kỳ
của kế hoạch sau. Hệ thống không theo dõi giao hàng; đơn đã đặt được coi như đã bán.

![Kỳ này đến nay](images/25-tracking.png)

## Bước 2. Sản lượng

Cần sản xuất = dự kiến bán + tồn an toàn − tồn đầu kỳ. Tồn đầu kỳ lấy từ tồn cuối của kế hoạch liền trước. Nếu có số kiểm kê, bấm
**Sửa tồn đầu kỳ** và ghi lý do. Lý do được lưu vào lịch sử của kế hoạch.

**Tồn an toàn** mặc định tính theo **mức phục vụ 95%**, bằng công thức (5) của bài báo PPC-WLS. Tại 12 thời điểm dự báo trước đây, hệ thống lấy
nhu cầu 14 ngày thật (7 ngày giữa hai lần lập lô cộng 7 ngày chờ hàng) trừ dự báo của nó. Tồn an toàn = 1/3 × phân vị 95% của sản phẩm
+ 2/3 × phân vị 95% của các sản phẩm cùng kiểu nhu cầu, không âm, làm tròn lên. Dòng chữ dưới công thức cho biết từng số. Khi dự báo thường cao hơn
thực tế, phân vị âm và tồn an toàn bằng 0, vì bản thân dự báo đã có phần dự phòng.

Bấm **Đổi cách tính tồn an toàn** để đổi mức phục vụ, hoặc quay về cách cũ là **số ngày bán**. Khi chưa đo được sai số, hệ thống tự dùng số ngày bán
và báo ở mục Cần chú ý.

![Đổi cách tính tồn an toàn](images/23-safety-rule.png)

Mỗi tuần bán có một lô cho mỗi sản phẩm, làm xong và kiểm tra xong trước tuần đó. Hệ thống **san tải** theo giờ máy: ngày nào máy đã kín việc
(kể cả việc của kế hoạch đã duyệt khác) thì một phần lô được làm vào các ngày làm việc trước đó, chừng nào chi phí giữ hàng còn rẻ hơn tăng ca.
Chi phí giữ hàng mặc định là 20% giá trị mỗi năm (ô **Chi phí lưu kho mỗi năm** trên chứng từ kế hoạch). Ví dụ đèn 9W được làm sớm tối đa 64 ngày
ở máy lắp ráp cuối, 14 ngày ở máy đóng gói. Cột **Làm sớm** cho biết bao nhiêu.
Nếu vẫn không đủ, mục Cần chú ý báo **máy nào thiếu bao nhiêu giờ**. Khi đó hãy tính tăng ca hoặc dùng máy khác ở bước 4.

Sau khi duyệt, bấm **Tạo … Lệnh sản xuất nháp**, rồi kiểm tra và gửi (Submit) từng lệnh trong ERPNext. Khi mọi lô đã có lệnh, nút không còn và
trang ghi "Mọi lô đã có Lệnh sản xuất"; lệnh của từng lô ở cột cuối của bảng lô. Người mua hàng không tạo được Lệnh sản xuất.

![Sản lượng](images/3-production.png)

## Bước 3. Vật tư và nhà cung cấp

Lượng cần mua = nhu cầu theo định mức − tồn kho có thể dùng. **Tồn an toàn của vật tư** (ô Safety Stock trên hồ sơ Item) không được dùng cho sản xuất.
Nếu tồn kho đang thấp hơn mức đó, lần giao đầu tiên mua bù, cột **Tồn an toàn** ghi "+… để bù tồn an toàn".

Hệ thống chọn nơi có **tổng tiền thấp nhất** trong các nhà cung cấp **giao kịp** và có tỷ lệ đúng hẹn đạt mức tối thiểu (mặc định 90%). Khi so sánh:

- **Lượng đặt tối thiểu** (Minimum Order Qty trên Item) và quy cách đóng gói được làm tròn lên.
- **Giá theo bậc** lấy từ **Pricing Rule** mua hàng của ERPNext. Hệ thống chỉ mua lên bậc kế tiếp khi tiền hàng cộng chi phí giữ phần mua thêm, đến lần
  cần vật tư đó lần sau, vẫn thấp hơn; khi đó ghi "mua lên bậc …".
- **Tỷ lệ đúng hẹn** gộp số nhập tay trên hồ sơ Nhà cung cấp, tính như 10 lần giao, với các Phiếu nhập kho của 365 ngày so với ngày hẹn trên Đơn mua hàng:
  (10 × số nhập tay + 100 × số lần đúng hẹn) / (10 + số lần giao). Càng nhiều lần giao, số đo càng nặng ký. Bảng so sánh ghi ví dụ
  "nhập tay 91%, 18/18 lần giao đúng hạn".

Bấm **So sánh** để xem mọi báo giá và **Chọn** nơi khác, kèm lý do. Lựa chọn và lý do được giữ khi tính lại và ghi vào lịch sử của kế hoạch.

![So sánh nhà cung cấp](images/10-suppliers.png)

Ô **Lần đặt tiếp theo** cho biết ngày phải đặt và số tiền. Sau khi duyệt, bấm **Tạo Đơn mua hàng nháp**: mỗi nhà cung cấp và ngày đặt có một đơn.
Khi mọi lần giao đã có đơn, như Quý 1/2027 của bản demo, nút không còn và trang ghi "Mọi lần giao đã có Đơn mua hàng"; đơn của từng lần giao ở
cột cuối của bảng **Các đợt giao**. Người lập kế hoạch không tạo được Đơn mua hàng. Hệ thống không dùng Yêu cầu mua hàng (Material Request):
việc duyệt kế hoạch thay cho bước đó.
Giá lấy từ **Bảng giá** (Item Price) có ghi nhà cung cấp. Dòng đơn ghi giá niêm yết và chiết khấu của bậc, nên khi ERPNext tự áp Pricing Rule,
giá vẫn đúng bằng giá của kế hoạch.

Thay đổi tồn đầu kỳ và nhà cung cấp được ghi vào phần **Hoạt động** của chứng từ kế hoạch, kèm người sửa và lý do. Các thay đổi khác, như cách tính
tồn an toàn, nằm trong lịch sử phiên bản ngay bên dưới.

![Lịch sử thay đổi](images/24-timeline.png)

## Bước 4. Điều hành sản xuất

Ví dụ máy lắp ráp số 1 hỏng 7 ngày:

1. Chọn **Hỏng máy**, chọn máy, ngày bắt đầu, số ngày và số giờ tăng ca tối đa mỗi ngày. Theo Điều 107 Bộ luật Lao động 2019, tăng ca không quá
   nửa ngày làm việc (4 giờ) và 40 giờ mỗi tháng; mô phỏng giữ giới hạn này trên từng máy.
2. Bấm **So sánh phương án**. Bốn thẻ cho thấy mỗi cách để lại bao nhiêu lô trễ, có hết hàng không và tốn thêm bao nhiêu.
3. Quản lý bấm **Áp dụng**. Ngày xong dự kiến và chi phí tăng ca được ghi vào các Lệnh sản xuất còn nháp. **Gỡ** sự cố thì các ngày trở lại như trước.

Mô phỏng đi theo đường đi của định mức: module LED và bộ nguồn làm song song, lắp ráp cuối chờ cả hai.
**Lỡ tuần bán** nghĩa là lô xong sau khi tuần bán của nó bắt đầu. Nếu vẫn ghi **Hết hàng: Không** thì tồn an toàn đủ bù.

Với bảo trì, bấm **Tìm ngày bảo trì tốt nhất** để xem năm ngày bắt đầu ít ảnh hưởng nhất trong 8 tuần tới.

![Bốn phương án](images/13-responses.png)

## Bước 5. Giá thành lô

Giá chuẩn được chốt khi tính kế hoạch. Lô chưa làm hiện chi phí **dự kiến**; lô đã làm hiện chi phí **thực tế** từ Lệnh sản xuất, Thẻ công việc và
phiếu kho. Chênh lệch tách thành **năm nguyên nhân**, cộng lại đúng bằng tổng chênh lệch:

| Nguyên nhân | Cách tính |
|---|---|
| Giá vật tư | (giá thực tế − giá chuẩn) × lượng đã dùng |
| Lượng vật tư | (lượng đã dùng − lượng chuẩn của số sản phẩm đã bắt đầu) × giá chuẩn |
| Hao hụt | số sản phẩm hỏng × giá thành chuẩn một sản phẩm (lấy từ Process Loss của phiếu hoàn thành) |
| Giờ công và giờ máy | chi phí công đoạn thực tế − chuẩn của số sản phẩm đã bắt đầu |
| Tăng ca và chi phí thêm | các dòng chi phí thêm trên phiếu hoàn thành: tăng ca của Lệnh sản xuất và khoản ghi thêm sau khi gửi lệnh |

Lô vượt chuẩn từ 5% được đưa lên đầu. Bấm **Chi tiết** để xem từng vật tư. Nếu tăng ca được áp dụng sau khi Lệnh sản xuất đã gửi mà chưa ghi lên phiếu
hoàn thành, lô có nhãn **Tăng ca … chưa được ghi**.

![Giá thành](images/16-cost.png)

## Kịch bản trình bày khoảng 10 phút

Dữ liệu demo có Quý 4/2026 gần làm xong, Quý 1/2027 đã duyệt (có Tết, máy Final Assembly Bench 2 kín việc) và Quý 2/2027 còn nháp.

1. `kehoach`: mở **Quý 2/2027**.
   - Bước 1: xem sai số 14 ngày, theo ngày và theo tuần; chọn Industrial Custom để thấy cảnh báo nhu cầu thất thường.
   - Bước 2: đọc cách tính tồn an toàn theo công thức (5), thử đổi mức phục vụ lên 98% và xem sản lượng tăng.
   - Bước 3: mở **So sánh** chip LED 3030. Pearl Opto rẻ nhất nhưng chỉ 80% đúng hẹn. Viet LED rẻ thứ hai nhưng mới giao đúng hẹn 21/24 lần,
     ước lượng 89,7%, dưới mức 90%. Hệ thống chọn Hanoi. Đổi nhà cung cấp kèm lý do.
2. `quanly`: duyệt Quý 2/2027, tạo Lệnh sản xuất nháp.
3. `muahang`: tạo Đơn mua hàng nháp. Mở **Quý 4/2026**, bước 1, bấm **So với đơn đã nhận**.
4. `quanly`: mở **Quý 1/2027**, bước 4, thử máy Final Assembly Bench 1 hỏng 7 ngày, rồi tìm ngày bảo trì.
5. `quanly`: mở **Quý 4/2026**, bước 5, xem các lô vượt chuẩn và các nguyên nhân giá nhôm, hao hụt, tăng ca.

Xong thì chạy `python scripts/demo_site.py restore demo` để trả dữ liệu về ban đầu.
Nếu trình bày vào ngày khác, hãy nạp lại dữ liệu theo lệnh trong [README](../README.md#chạy-bản-demo), nếu không các lô sẽ bị tính là trễ.

## Điều cần biết

- Hệ thống không theo dõi giao hàng nên tồn thành phẩm trong kỳ là số dự kiến. Hãy nhập tồn đầu kỳ khi có số thật.
- Kỳ bán càng xa ngày lập thì dự báo càng kém chắc chắn.
- Với sản phẩm thất thường như Industrial Custom, PPC-WLS dự báo cao hơn thực tế nhiều (Quý 4/2026: dự báo 639, đến 23/12 mới đặt 151).
  Ở Quý 2/2027, tồn an toàn của loại này bằng 0 vì cả 12 lần đo, dự báo đều cao hơn thực tế; 12 lần đo là ít để ước lượng phân vị cao.
  Nên cân nhắc làm theo đơn cho loại hàng này.
- Chi phí giữ hàng 20%, mức phục vụ 95%, ngưỡng đúng hẹn 90% và các số mặc định khác là giả định của nhóm. Xem mục 6 của
  [CO_SO_LY_THUYET.md](CO_SO_LY_THUYET.md).
- San tải chỉ dùng máy ghi trong định mức. Máy cùng loại được dùng ở bước 4, không dùng khi lập lô.
- Lượng đặt tối thiểu áp dụng cho từng lần giao. Khi san tải chia nhu cầu một vật tư ra hai tháng, mỗi tháng có thể phải mua đủ lượng tối thiểu.
- ERPNext không cho sửa chi phí tăng ca trên Lệnh sản xuất đã gửi. Nếu áp dụng tăng ca sau khi gửi, hãy ghi khoản này vào phiếu hoàn thành sản xuất
  (Additional Costs), nếu không giá thành thực tế sẽ thiếu phần tăng ca.
- Bấm **Đã đóng** trên chứng từ kế hoạch khi kết thúc kỳ để kế hoạch không còn giữ vật tư và giờ máy.

## Tiến độ dự án

| Phần | Nội dung | Trạng thái |
|---|---|---|
| Feature 010 | Năm bước: dự báo, sản lượng, vật tư và nhà cung cấp, điều hành sản xuất, giá thành lô | Xong, chờ chủ dự án nghiệm thu |
| Feature 011 | Tồn an toàn theo mức phục vụ; san tải theo giờ máy và định mức song song; tồn an toàn vật tư, lượng đặt tối thiểu, giá theo bậc, đúng hẹn đo được; nhu cầu thất thường và lịch lễ Tết; so kỳ đang chạy với đơn đã nhận; hao hụt và chi phí thêm trong giá thành; ghi lý do sửa tay | Xong, chờ chủ dự án nghiệm thu |
| Feature 012 | Cơ sở lý thuyết: đối chiếu mọi quy tắc với bài báo PPC-WLS và các nguồn Q1, Q2, CORE A*, A, B ([CO_SO_LY_THUYET.md](CO_SO_LY_THUYET.md)). Sửa theo nguồn: tồn an toàn theo công thức (5), sai số 14 ngày, kiểu nhu cầu cần 20 ngày có đơn, san tải theo chi phí giữ hàng và tăng ca, mua lên bậc có chi phí giữ hàng, tỷ lệ đúng hẹn học dần, tăng ca trong giới hạn luật. Sửa lỗi: giờ thiếu đếm trùng, giá đơn mua bị chiết khấu hai lần | Xong, chờ chủ dự án nghiệm thu. Chủ dự án đã đồng ý các giả định ở mục 6 của tài liệu cơ sở lý thuyết và bỏ tiêu chí SC-006 của Feature 011 (tồn an toàn của hàng thất thường) |

Chi tiết yêu cầu, kiểm thử và kết quả đo nằm trong `specs/010-quarterly-production-planning/`, `specs/011-planning-depth/` và
`specs/012-theory-alignment/` (`spec.md`, `plan.md`, `tasks.md`, `evidence.md`).
