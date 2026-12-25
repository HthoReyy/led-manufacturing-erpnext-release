# Hướng dẫn sử dụng

Trang này giải thích **mọi thứ hiện trên màn hình**: từng ô số, cột, biểu đồ, nhãn và nút; cách bấm từng bước; chứng từ nào sinh ra và được dùng tiếp ở đâu.

| Bạn là | Nên đọc |
|---|---|
| Người mới, muốn nắm sản phẩm trong 10 phút | Mục [1](#1-sản-phẩm-làm-gì), [2](#2-ai-làm-gì), [5](#5-trang-tổng-quan) và [14](#14-theo-một-lô-từ-đầu-đến-cuối) |
| Người bấm thử bản demo | Lần lượt mục [3](#3-đăng-nhập-và-cách-đọc-màn-hình) đến [13](#13-bước-5-giá-thành-lô) |
| Người viết báo cáo | Các bảng "Đọc màn hình" ở mục 5 đến 13, kèm [36 sơ đồ](SO_DO.md) và [hướng dẫn dùng tài liệu](BAO_CAO.md) |
| Người gặp lỗi | Mục [16](#16-thông-báo-thường-gặp) |

**Mục lục.** [1. Sản phẩm làm gì](#1-sản-phẩm-làm-gì) · [2. Ai làm gì](#2-ai-làm-gì) · [3. Đăng nhập và cách đọc màn hình](#3-đăng-nhập-và-cách-đọc-màn-hình) ·
[4. Lập kế hoạch mới](#4-lập-kế-hoạch-mới) · [5. Trang Tổng quan](#5-trang-tổng-quan) · [6. Bước 1. Dự báo bán](#6-bước-1-dự-báo-bán) · [7. Bước 2. Sản lượng](#7-bước-2-sản-lượng) ·
[8. Bước 3. Vật tư và nhà cung cấp](#8-bước-3-vật-tư-và-nhà-cung-cấp) · [9. Duyệt và tạo đơn nháp](#9-duyệt-và-tạo-đơn-nháp) · [10. Chứng từ mua hàng](#10-chứng-từ-mua-hàng) ·
[11. Chứng từ sản xuất](#11-chứng-từ-sản-xuất) · [12. Bước 4. Điều hành sản xuất](#12-bước-4-điều-hành-sản-xuất) · [13. Bước 5. Giá thành lô](#13-bước-5-giá-thành-lô) ·
[14. Theo một lô từ đầu đến cuối](#14-theo-một-lô-từ-đầu-đến-cuối) · [15. Sửa, hủy, đóng kế hoạch](#15-sửa-hủy-đóng-kế-hoạch) · [16. Thông báo thường gặp](#16-thông-báo-thường-gặp) ·
[17. Tra tên gọi và thuật ngữ](#17-tra-tên-gọi-và-thuật-ngữ) · [18. Trình bày trước hội đồng](#18-trình-bày-trước-hội-đồng) · [19. Điều cần biết](#19-điều-cần-biết) · [20. Tiến độ dự án](#20-tiến-độ-dự-án)

> **Về ảnh và con số.** Số đỏ trong ảnh là số thứ tự ở bảng ngay bên dưới ảnh. Ảnh chụp ngày 25/12/2026 trên dữ liệu nạp ngày 24/12/2026: Quý 4/2026 đang chạy, Quý 1/2027 đã duyệt,
> Quý 2/2027 còn nháp. Dữ liệu demo tính theo ngày nạp, còn bước 4, bước 5 và mục **Kỳ này đến nay** tính theo ngày xem, nên số trên máy bạn có thể khác. Cách đọc thì không đổi.
> Mọi số liệu là **giả lập**, xem [DU_LIEU_DEMO.md](DU_LIEU_DEMO.md).

---

## 1. Sản phẩm làm gì

Mỗi quý, xưởng đèn LED lập **một kế hoạch**. Kế hoạch trả lời năm câu hỏi, mỗi câu là một thẻ trên trang **Bảng kế hoạch**:

| Thẻ | Câu hỏi | Kết quả chính |
|---|---|---|
| 1. Dự báo bán | Mỗi ngày, mỗi tuần, cả kỳ bán bao nhiêu? | Số dự báo và sai số của dự báo |
| 2. Sản lượng | Cần làm bao nhiêu, ngày nào làm bao nhiêu? | Các lô sản xuất |
| 3. Vật tư và nhà cung cấp | Mua gì, bao nhiêu, của ai, đặt ngày nào? | Các đợt giao vật tư |
| 4. Điều hành sản xuất | Lô nào trễ? Máy hỏng thì nên làm gì? | Bốn phương án để chọn |
| 5. Giá thành lô | Mỗi lô tốn bao nhiêu so với chuẩn, vì sao? | Chênh lệch theo năm nguyên nhân |

Kế hoạch được duyệt thì sinh ra các chứng từ thật của ERPNext. Sơ đồ dưới là toàn bộ đường đi của chứng từ; ô xanh là chứng từ mà người dùng của sản phẩm này làm việc trực tiếp.

![Luồng chứng từ](so-do/SD-04_luong_chung_tu.png)

| Chứng từ | Mã | Sinh ra khi | Người làm | Dùng tiếp ở đâu |
|---|---|---|---|---|
| Đơn bán hàng | – | Có sẵn trong ERPNext, chỉ đọc | Ngoài phạm vi | Lịch sử để dự báo; số đã đặt ở **Kỳ này đến nay** |
| Kế hoạch LED | `LED-PLAN-…` | **Kế hoạch mới → Tạo và tính** | Kế hoạch, Quản lý | Sinh Đơn mua hàng và Lệnh sản xuất; giữ giá chuẩn cho bước 5 |
| Đơn mua hàng | `PUR-ORD-…` | Bước 3, **Tạo Đơn mua hàng nháp** | Mua hàng, Quản lý | Gửi cho nhà cung cấp; ngày hẹn giao dùng để đo đúng hẹn |
| Biên nhận mua hàng | `MAT-PRE-…` | Trên Đơn mua hàng, **Tạo → Biên nhận mua hàng** | Mua hàng, kho | Tăng tồn kho vật tư; ngày nhận thật dùng để đo đúng hẹn cho kế hoạch sau |
| Lệnh sản xuất | `MFG-WO-…` | Bước 2, **Tạo … Lệnh sản xuất nháp** | Kế hoạch, Quản lý | Mỗi lô một lệnh; bước 4 đọc số đã làm |
| Thẻ công việc | `PO-JOB…` | Tự sinh khi gửi Lệnh sản xuất | Tổ sản xuất | Giờ làm thật và số hỏng, đi vào giá thành |
| Bút toán tồn kho, loại Sản xuất | `MAT-STE-…` | Trên Lệnh sản xuất, **Hoàn thành** | Tổ sản xuất, kho | Trừ vật tư, nhập thành phẩm; bước 5 đọc chi phí thực tế |
| Sự cố sản xuất LED | `LED-EVENT-…` | Bước 4, **Áp dụng** một phương án | Quản lý | Đổi ngày xong dự kiến và chi phí tăng ca của các lô |

Quy trình nghiệp vụ của từng bước, vẽ bằng BPMN: [bpmn/](bpmn/README.md). Nguồn nghiên cứu của từng công thức: [CO_SO_LY_THUYET.md](CO_SO_LY_THUYET.md).

## 2. Ai làm gì

| Việc | Nhân viên kế hoạch | Quản lý sản xuất | Mua hàng |
|---|---|---|---|
| Xem mọi bước, so kỳ đang chạy với đơn đã nhận | Có | Có | Có |
| Lập kế hoạch, tính lại, đổi nhà cung cấp, sửa tồn đầu kỳ, đổi cách tính tồn an toàn | Có | Có | |
| Duyệt, hủy, đóng kế hoạch | | Có | |
| Tạo Lệnh sản xuất nháp | Có | Có | |
| Tạo Đơn mua hàng nháp | | Có | Có |
| Thử kịch bản máy hỏng, bảo trì | Có | Có | Có |
| Áp dụng hoặc gỡ phương án | | Có | |
| Trên ERPNext: gửi Đơn mua hàng | | Có | Có |
| Trên ERPNext: ghi Biên nhận mua hàng | Có | Có | Có |
| Trên ERPNext: gửi Lệnh sản xuất, ghi Thẻ công việc, nhập kho thành phẩm | Có | Có | |

Tài khoản của bản demo: `kehoach@led.example`, `quanly@led.example`, `muahang@led.example`. Các dòng tạo đơn và các dòng trên ERPNext theo quyền ERPNext mà tài khoản demo đang có.
Bản demo không có tài khoản riêng cho kho và tổ sản xuất; hãy dùng `kehoach` hoặc `quanly`.

Nút không hiện khi bạn không có quyền. Máy chủ cũng kiểm tra lại quyền, nên không thể đi vòng bằng cách gọi thẳng địa chỉ.

## 3. Đăng nhập và cách đọc màn hình

1. Mở `http://localhost:18511`, đăng nhập bằng một trong ba tài khoản trên. Mật khẩu của bản Docker nằm ở [README](../README.md#chạy-thử-trên-máy-của-bạn).
   Trình duyệt báo không kết nối được: xem [CAI_DAT.md](CAI_DAT.md).
2. Chọn **Bảng kế hoạch** ở menu trái. Trang tự mở kế hoạch đang trong kỳ bán; nếu không có thì mở kế hoạch có kỳ bán muộn nhất.
3. Muốn xem kế hoạch khác, bấm vào ô **Kế hoạch** ở trên cùng rồi chọn.

![Màn hình chung](images/huong-dan/01-man-hinh-chung.png)

| Số | Phần | Ý nghĩa |
|---|---|---|
| 1 | Menu của sản phẩm | **Trang chính**; **Bảng kế hoạch** (nơi làm việc chính); **Danh sách kế hoạch**; **Sự cố sản xuất** |
| 2 | **Chứng từ ERPNext** | Mở thẳng danh sách Đơn mua hàng, Lệnh sản xuất, Nhà cung cấp, Định mức (BOM), Máy |
| 3 | Trạng thái kế hoạch | **Nháp** (cam): còn sửa được. **Đã duyệt** (xanh): số đã chốt. **Đã hủy** (đỏ). **Đã đóng** (xám): hết kỳ, chỉ xem được, không còn giữ vật tư và giờ máy |
| 4 | Ô chọn kế hoạch | Gõ hoặc chọn tên kế hoạch khác |
| 5 | Sáu thẻ | Tổng quan và năm bước. Đổi thẻ không làm mất dữ liệu |
| 6 | Nút **⋯** | **Mở chứng từ kế hoạch** và **Kế hoạch mới**. Kế hoạch nháp có thêm nút **Tính lại**, **Duyệt kế hoạch** bên cạnh |
| 7 | Các ô số | Số lớn là kết quả; dòng nhỏ bên dưới giải thích hoặc chia nhỏ số đó |
| 8, 9, 10 | Các mục của trang | Giải thích ở [mục 5](#5-trang-tổng-quan) |

### Ký hiệu dùng chung

| Ký hiệu | Nghĩa | Bạn cần làm |
|---|---|---|
| ✓ xanh | Đạt | Không phải làm gì |
| ! vàng nâu | Cần để ý, chưa gây thiếu hàng | Xem lý do, cân nhắc sửa |
| ✕ đỏ | Vấn đề cần xử lý | Xử lý trước khi duyệt hoặc trước khi sản xuất |
| • xám | Thông tin, không phải lỗi | Đọc để biết |
| Vạch màu bên trái ô số | Xanh, vàng, đỏ theo cùng ý nghĩa | |
| – | Không có số hoặc không áp dụng | |

### Cách dùng bảng

- Số nằm bên phải, chữ nằm bên trái. Số **in đậm** là số dùng để ra quyết định, ví dụ **Cần sản xuất**, **Số lượng đặt**.
- Bảng dài hiện 15 dòng đầu. Bấm **Xem thêm** để hiện thêm 40 dòng mỗi lần.
- Mã chứng từ và tên nhà cung cấp là liên kết, bấm để mở hồ sơ thật trong ERPNext. Chữ xám cạnh mã chứng từ là trạng thái hiện tại của nó.
- Tên kiểu `W05-LED-DOWNLIGHT-9W` là mã lô: tuần bán thứ 5 của kỳ, sản phẩm LED Downlight 9W.
- Dấu chấm ngăn hàng nghìn, dấu phẩy ngăn phần lẻ: 1.055 là một nghìn không trăm năm mươi lăm; 11,7 là mười một phẩy bảy.

### Cách dùng biểu đồ

- Trục ngang là ngày, trục dọc là số sản phẩm. Các vạch xám ngang giúp ước lượng giá trị.
- **Đưa chuột vào biểu đồ**: một vạch đứng chạy theo và một hộp nhỏ hiện đúng ngày cùng giá trị của từng đường. Đây là cách đọc số chính xác.
- Màu của đường và cột theo sản phẩm, giữ nguyên ở mọi thẻ. Màu xám luôn là số tham chiếu: số đã đặt hoặc tồn an toàn.
- Nếu biểu đồ có từ hai đường trở lên, chú thích nằm ngay phía trên.

## 4. Lập kế hoạch mới

**Ai làm:** nhân viên kế hoạch hoặc quản lý. **Bấm:** nút **⋯ → Kế hoạch mới**.

![Kế hoạch mới](images/huong-dan/02-ke-hoach-moi.png)

| Số | Ô | Ý nghĩa và cách điền |
|---|---|---|
| 1 | **Tên kế hoạch** | Điền sẵn, ví dụ "Quý 3/2027". Đổi được |
| 2 | **Công ty** | Công ty trong ERPNext. Kho và lịch nghỉ lấy theo công ty này |
| 3 | **Phương pháp dự báo** | **PPC-WLS** là phương pháp chính, cần ít nhất 621 ngày lịch sử. **Seasonal Naive** lặp lại số bán của cùng thứ trong tuần trước, dùng khi lịch sử ngắn |
| 4 | **Ngày lập kế hoạch** | Mặc định là hôm nay. "Chỉ dùng số bán trước ngày này", nên không có chuyện dự báo nhìn thấy tương lai. Cũng là ngày sớm nhất có thể đặt mua |
| 5, 6 | **Bán từ ngày**, **Bán đến ngày** | Kỳ bán cần lập, từ 1 đến 366 ngày. Điền sẵn quý kế tiếp chưa có kế hoạch và còn đủ thời gian mua, sản xuất |
| 7 | **Kho nguyên vật liệu** | Nơi nhận vật tư mua về, bản demo là Stores |
| 8 | **Kho bán thành phẩm đang làm** | Kho sản xuất dở dang, bản demo là Work In Progress |
| 9 | **Kho thành phẩm** | Nơi nhập đèn đã xong, bản demo là Finished Goods |
| 10 | **Tạo và tính** | Tạo chứng từ kế hoạch ở trạng thái Nháp, tính cả năm bước rồi mở trang Tổng quan |

Phần **Kho** được thu gọn khi đã điền sẵn; bấm vào chữ **Kho** để mở.

Khi bấm **Tạo và tính**, hệ thống lần lượt: đọc lịch sử bán, dự báo từng ngày, tính tồn an toàn, chia lô, san tải theo giờ máy, bung định mức, chọn nhà cung cấp. Chi tiết ở sơ đồ
[SD-07 Tính kế hoạch](SO_DO.md#sd-07-tính-kế-hoạch).

**Kết quả:** một chứng từ `LED-PLAN-…` ở trạng thái **Nháp**. Chưa có đơn mua hay lệnh sản xuất nào. Muốn xem thử rồi bỏ, xem [cách xóa kế hoạch nháp](#xóa-kế-hoạch-nháp).

**Nút Tính lại** (chỉ có ở kế hoạch nháp) tính lại từ đầu với dữ liệu mới nhất, nhưng giữ những gì người dùng đã tự nhập: tồn đầu kỳ nhập tay và nhà cung cấp chọn tay.

## 5. Trang Tổng quan

Trang này trả lời: kế hoạch có ổn không, chỗ nào phải xem kỹ.

### Bốn ô số và các mốc thời gian

![Ô số và mốc thời gian](images/huong-dan/03-tong-quan-the.png)

| Số | Phần | Cách đọc, theo ví dụ Quý 1/2027 |
|---|---|---|
| 1 | **Dự kiến bán** | 2.660 đèn cả ba sản phẩm, trung bình 29,6 mỗi ngày trong 90 ngày |
| 2 | **Cần sản xuất** | 2.647 đèn, chia thành 39 lô. Ít hơn số bán vì đầu kỳ đã có tồn |
| 3 | **Nguyên vật liệu cần mua** | 585.558.000 ₫, từ 5 nhà cung cấp |
| 4 | **Chi phí sản xuất chuẩn** | 753.595.800 ₫ cho toàn bộ sản lượng, trung bình 284.698 ₫ mỗi sản phẩm. Gồm vật tư theo giá chuẩn và công đoạn theo định mức |
| 5 | **Kế hoạch** | Ngày lập: 01-10-2026 |
| 6 | **Đặt mua vật tư** | Từ ngày đặt đơn đầu tiên đến ngày đặt đơn cuối cùng |
| 7 | **Nhận và kiểm tra** | Từ đợt giao đầu tiên đến đợt giao cuối cùng |
| 8 | **Sản xuất** | Từ ngày bắt đầu lô đầu tiên đến ngày xong lô cuối cùng |
| 9 | **Bán** | Kỳ bán của kế hoạch |

Các khoảng thời gian **chồng lên nhau** là bình thường: lô tuần 1 đã sản xuất trong khi vật tư cho lô tuần 10 chưa đặt. "Không có việc" nghĩa là giai đoạn đó trống, ví dụ tồn kho đủ nên không phải mua.

### Cần chú ý

![Cần chú ý](images/huong-dan/04-tong-quan-chu-y.png)

Mỗi dòng là một điều hệ thống tự phát hiện. Bấm **Xem** (số 2) để nhảy đến đúng bước có vấn đề. Số 1 là cảnh báo **!**, số 3 là vấn đề **✕**, số 4 là thông tin **•**.

| Dòng có thể gặp | Nghĩa | Nên làm |
|---|---|---|
| ! … đợt giao vật tư về sau ngày cần | Đặt ngay hôm lập vẫn không kịp | Bước 3: xem đợt trễ, so sánh nơi giao nhanh hơn; lần sau lập kế hoạch sớm hơn |
| ✕ … vật tư chưa có giá nhà cung cấp | Không có báo giá còn hiệu lực. **Không duyệt được** | Thêm **Bảng giá** (Item Price) có ghi nhà cung cấp, rồi **Tính lại** |
| ! … lô phải bắt đầu đúng hoặc trước ngày lập kế hoạch | Kỳ bán quá gần ngày lập | Trang gợi ý "Hãy lập sớm hơn hoặc giảm số ngày kiểm tra". Số ngày kiểm tra nằm ở thẻ Thiết lập |
| ✕ … thiếu … giờ thường mà không ngày nào trước đó nhận được | Máy đó kín việc, làm sớm cũng không đủ | Trang gợi ý "Hãy tính tăng ca hoặc dùng máy khác": thử ở bước 4 |
| • … đơn vị được làm sớm hơn tuần của chúng vì lúc đó máy đã kín việc | Hệ thống đã san tải | Không phải lỗi; xem cột **Làm sớm** ở bước 2 |
| ! PPC-WLS không tối ưu được … khối ngày nên đã dùng dự báo ngày | Một phần dự báo dùng cách dự phòng | Xem sai số ở bước 1 |
| ! chưa đo được sai số dự báo nên tồn an toàn dùng số ngày bán | Lịch sử quá ngắn | Xem lại số ngày ở **Đổi cách tính tồn an toàn** |
| ! hoặc ✕ … lô xong trễ so với kế hoạch nếu chỉ làm giờ thường, nhiều nhất … ngày | Mô phỏng từ hôm nay thấy trễ. ✕ khi có lô lỡ tuần bán | Trang gợi ý "Hãy so sánh phương án dùng máy khác và tăng ca": làm ở bước 4 |
| ✓ Mọi vật tư và lô đều kịp kế hoạch | Không có gì phải xử lý | |

Dòng về lô trễ cần đọc giờ máy nên hiện sau một chút; trong lúc đó trang ghi "Đang kiểm tra giờ máy…".

### Các sản phẩm

![Các sản phẩm](images/huong-dan/05-tong-quan-san-pham.png)

| Số | Cột | Cách đọc, theo dòng LED Downlight 9W |
|---|---|---|
| 1 | **Sản phẩm** | Mỗi sản phẩm có bán trong năm qua và có định mức là một dòng |
| 2 | **Bán mỗi ngày** | Trung bình 11,7 đèn |
| 3 | **Bán cả kỳ** | 1.055 đèn |
| 4 | **Kiểu nhu cầu** | Đều. Xem [cách phân loại](#đọc-các-ô-số-và-kiểu-nhu-cầu) |
| 5 | **Tồn đầu kỳ** | 42 đèn dự kiến có vào ngày đầu kỳ |
| 6 | **Tồn an toàn** | Giữ dự phòng 52 đèn |
| 7 | **Cần sản xuất** | 1.055 + 52 − 42, làm tròn lên thành 1.066 |
| 8 | **Giá thành chuẩn mỗi sản phẩm** | 269.400 ₫ |

Tổng cột 3 và cột 7 bằng đúng hai ô số đầu trang.

## 6. Bước 1. Dự báo bán

**Câu hỏi:** mỗi ngày bán bao nhiêu, cả kỳ bán bao nhiêu, và tin được đến mức nào?

### Đọc các ô số và kiểu nhu cầu

![Ô số dự báo](images/huong-dan/06-du-bao-the.png)

| Số | Phần | Cách đọc, theo ví dụ LED Downlight 9W |
|---|---|---|
| 1 | Nút chọn sản phẩm | Nút đen là sản phẩm đang xem. Lựa chọn được giữ khi sang bước 2 |
| 2 | **Bán mỗi ngày** | 11,7 đèn, trung bình cả kỳ |
| 3 | **Bán cả kỳ** | 1.055 đèn từ 01-01-2027 đến 31-03-2027 |
| 4 | **Sai số của PPC-WLS** | 16,4% cho nhu cầu 14 ngày. Dòng nhỏ: 44,9% theo ngày, 21,5% theo tuần |
| 5 | **Sai số của Seasonal Naive** | 18,7%. Đây là mốc so sánh đơn giản |
| 6 | **Kiểu nhu cầu** | Đều: gần như ngày nào cũng có đơn và cỡ đơn tương đối đều |
| 7 | Dòng giải thích | Hai số dùng để phân loại: ADI 1,05 và CV² 0,47 |

**Sai số (WAPE) đọc thế nào?** WAPE = tổng số lệch chia tổng số bán thật. 16,4% nghĩa là cứ 100 đèn bán thật trong các đoạn 14 ngày thì dự báo lệch khoảng 16 đèn, cao hơn hoặc thấp hơn.
Càng thấp càng tốt. Số đo lấy trên 84 ngày gần nhất đã biết: mỗi tuần hệ thống đứng tại một ngày trong quá khứ, dự báo 14 ngày tiếp theo rồi so với số bán thật.

**Vì sao số lớn là 14 ngày mà không phải từng ngày?** Vì quyết định sản xuất và đặt hàng dùng tổng của khoảng 14 ngày. Sai số từng ngày luôn cao hơn nhiều, do ngày thừa ngày thiếu bù cho nhau.

**Kiểu nhu cầu** phân loại theo số ngày trung bình giữa hai đơn (ADI, ngưỡng 1,32) và độ biến động của cỡ đơn (CV², ngưỡng 0,49), tính trên 365 ngày gần nhất:

| Kiểu | ADI | CV² | Nghĩa |
|---|---|---|---|
| **Đều** | thấp | thấp | Gần như ngày nào cũng có đơn, cỡ đơn tương đối đều |
| **Dao động** | thấp | cao | Gần như ngày nào cũng có đơn, nhưng cỡ đơn chênh lệch nhiều |
| **Gián đoạn** | cao | thấp | Nhiều ngày không có đơn; cỡ đơn tương đối đều |
| **Thất thường** | cao | cao | Nhiều ngày không có đơn, cỡ đơn chênh lệch lớn, như hàng theo dự án |
| **Chưa rõ** | | | Dưới 20 ngày có đơn trong năm qua, quá ít để kết luận |

### Đọc biểu đồ Số bán từng ngày

![Biểu đồ số bán](images/huong-dan/07-du-bao-bieu-do.png)

| Số | Phần | Cách đọc |
|---|---|---|
| 1 | Đường xám **Đã đặt** | Số đặt thật từ Đơn bán hàng, theo ngày giao, đến ngày trước ngày lập |
| 2 | Đường màu **Dự báo** | Số dự báo cho từng ngày của kỳ bán |
| 3 | Trục dọc | Số sản phẩm mỗi ngày |
| 4 | Hộp số khi đưa chuột | Ngày 08-02-2027 dự báo 2,9 đèn |
| 5 | Ghi chú | Khoảng ngày giữa lịch sử và kỳ bán không được vẽ, nên hai đường nằm sát nhau dù cách nhau ba tháng |
| 6 | Nhãn so sánh hai phương pháp | ✓ khi phương pháp đang dùng sát thực tế hơn; • khi phương pháp kia sát hơn |

Bốn điều nhìn thấy trong ảnh:

1. **Răng cưa đều mỗi bảy ngày:** cuối tuần, nhất là Chủ nhật, bán ít.
2. **Vùng thấp đầu tháng 2:** Tết (mùng 1 là 06-02-2027). Dự báo có tính lịch lễ.
3. **Đường dự báo mượt hơn đường đã đặt.** Dự báo là mức trung bình mong đợi, không đoán được từng đơn lớn. Đừng kỳ vọng nó có các đỉnh nhọn như lịch sử.
4. **Nên so mức chung, không so từng đỉnh.** Mức chung của hai đường gần nhau thì dự báo hợp lý.

### Bảng Dự báo từng tuần và Dự báo từng ngày

![Dự báo từng tuần](images/huong-dan/08-du-bao-bang.png)

| Số | Cột | Cách đọc |
|---|---|---|
| 1 | **Tuần** | Mỗi tuần 7 ngày, đếm từ ngày đầu kỳ bán, không theo thứ Hai. Tuần cuối có thể ngắn hơn |
| 2 | **Dự kiến bán** | Tổng 7 ngày. Các lô sản xuất theo đúng các tuần này: tuần thứ nhất ứng với lô `W01-…` |

Bên dưới là bảng **Dự báo từng ngày** với cột **Ngày** (T2 đến CN) và **Dự kiến bán**. Bảng này không hiện với sản phẩm gián đoạn hoặc thất thường.

### Sản phẩm thất thường

![Nhu cầu thất thường](images/huong-dan/09-du-bao-that-thuong.png)

| Số | Phần | Cách đọc |
|---|---|---|
| 1 | Kiểu nhu cầu: Thất thường | ADI 7,45: trung bình hơn bảy ngày mới có một đơn. CV² 0,62: cỡ đơn chênh nhau nhiều |
| 2 | Cảnh báo | Không thể dự báo từng ngày; hãy lập kế hoạch theo tổng tuần và tổng kỳ |
| 3 | Đường xám | Phần lớn là 0, thỉnh thoảng có đỉnh |
| 4 | Nhãn • | Seasonal Naive sát thực tế hơn với sản phẩm này. Trang nói thẳng, kể cả khi PPC-WLS kém hơn |

Đường dự báo nằm khoảng 0 đến 10 đèn mỗi ngày, không giống hình dạng lịch sử. Với loại hàng này chỉ nên dùng **tổng kỳ**, và cân nhắc làm theo đơn.

### Kỳ này đến nay

Mục này chỉ có ở kế hoạch **đã duyệt và đã vào kỳ bán**, nằm cuối thẻ 1. Bấm **So với đơn đã nhận** (số 1).

![Kỳ này đến nay](images/huong-dan/10-ky-nay-den-nay.png)

| Số | Phần | Cách đọc, theo dòng LED Downlight 9W |
|---|---|---|
| 2 | Dòng công thức | Hôm qua là ngày thứ 85 trên 92. Đơn tính đến 24-12-2026 |
| 3 | **Sản phẩm** | |
| 4 | **Dự báo đến nay** | Kế hoạch dự kiến bán 1.084 từ đầu kỳ đến hôm qua |
| 5 | **Đã đặt đến nay** | Thật ra khách đã đặt 1.225 |
| 6 | **Chênh lệch** | +13%. Có dấu **!** khi lệch từ 10% trở lên, bất kể cao hay thấp |
| 7 | **Phần còn lại: kế hoạch / dự báo mới** | Bảy ngày cuối: kế hoạch cũ 82, dự báo mới 102 |
| 8 | **Tồn cuối kỳ: theo kế hoạch / dự kiến lúc này** | Kế hoạch 42; lúc này −124. **Số âm là thiếu hàng** |
| 9 | **Tồn an toàn** | Mức muốn có ở cuối kỳ: 42 |
| 10 | **Đề xuất** | **Làm thêm 166** = 42 − (−124). Dòng nhỏ cho biết sửa ở đâu |

- "ở các lô chưa bắt đầu: …" nghĩa là còn Lệnh sản xuất nháp để sửa số lượng. Mở lệnh đó trong ERPNext, sửa ô **Số lượng Để Sản xuất**, rồi **Lưu**. Lần so sau, **dự kiến lúc này** và **Đề xuất** tính theo số lượng mới của lệnh.
- "không còn lô nào để sửa; dùng số này cho kế hoạch sau" nghĩa là nhập tồn cuối dự kiến làm **Tồn đầu kỳ** của kế hoạch sau.
- "Không cần đổi" nghĩa là tồn cuối dự kiến đã đúng mức. "Kỳ này chưa có đơn nào" nghĩa là chưa có gì để so.

Bấm nút này **không sửa gì cả**: kế hoạch đã duyệt giữ nguyên. Hệ thống không theo dõi giao hàng, nên đơn đã đặt được coi như đã bán.

## 7. Bước 2. Sản lượng

**Câu hỏi:** cần làm bao nhiêu, và mỗi ngày làm bao nhiêu?

### Cần sản xuất bao nhiêu

![Công thức sản lượng](images/huong-dan/11-san-luong-cong-thuc.png)

| Số | Phần | Cách đọc |
|---|---|---|
| 1 | **Dự kiến bán** | 1.055, từ bước 1 |
| 2 | **Tồn an toàn** | Cộng 52 để phòng bán nhiều hơn dự báo |
| 3 | Tồn đầu kỳ | Trừ 42 đã có sẵn. Dòng chữ dưới số cho biết **nguồn**: "Tồn cuối kỳ của LED-PLAN-…" (kế hoạch liền trước), "Tồn kho hiện có", hoặc "Người dùng nhập" |
| 4 | **Cần sản xuất** | 1.066. Số lẻ của dự báo được làm tròn lên nên có thể hơn phép cộng một đơn vị |
| 5 | Dòng giải thích tồn an toàn | Tại 12 thời điểm trong quá khứ, hệ thống lấy nhu cầu 14 ngày thật trừ dự báo. Phân vị 95% của các số lệch là 51,6 đèn: hầu như không lần nào thiếu nhiều hơn mức đó |
| 6 | Công thức tồn an toàn | 1/3 số của riêng sản phẩm cộng 2/3 số của nhóm cùng kiểu nhu cầu, không âm, làm tròn lên |

Khi dự báo thường cao hơn thực tế, dòng cuối ghi "Dự báo cao hơn nhu cầu thực ở hầu hết các thời điểm, nên bản thân dự báo đã có sẵn phần dự phòng", và tồn an toàn bằng 0.
Nếu dùng cách tính theo số ngày bán, dòng này đổi thành "Tồn an toàn: … ngày bán trung bình = …".

#### Sửa tồn đầu kỳ

Dùng khi có số kiểm kê thật. Chỉ có ở kế hoạch nháp. Bấm **Sửa tồn đầu kỳ**:

![Sửa tồn đầu kỳ](images/huong-dan/12-sua-ton-dau-ky.png)

| Số | Phần | Cách làm |
|---|---|---|
| 1 | **Tồn đầu kỳ** | Nhập số đếm được. Để trống để dùng số hệ thống tính |
| 2 | **Lý do** | Ví dụ "Kiểm kê ngày 24/12" |
| 3 | **Lưu** | Cả kế hoạch được tính lại: sản lượng, lô, vật tư, tiền mua |

Số cũ, số mới, người sửa và lý do được lưu vào phần **Hoạt động** ở cuối chứng từ kế hoạch.

#### Đổi cách tính tồn an toàn

Áp dụng cho **mọi sản phẩm** của kế hoạch. Bấm **Đổi cách tính tồn an toàn**:

![Đổi cách tính tồn an toàn](images/huong-dan/13-doi-ton-an-toan.png)

| Số | Ô | Cách chọn |
|---|---|---|
| 1 | **Cách tính tồn an toàn** | **Mức phục vụ**: theo sai số dự báo đo được, nên dùng. **Số ngày bán**: bán trung bình nhân số ngày, dễ hiểu nhưng không xét dự báo tốt hay kém |
| 2 | **Mức phục vụ** | Xác suất lượng tồn đủ cho nhu cầu của 14 ngày tới. 95% là mức thường dùng; cao hơn thì ít hết hàng hơn nhưng giữ nhiều hàng hơn. Với cách kia, ô này đổi thành **Tồn an toàn (số ngày bán)** |
| 3 | **Tính** | Tính lại cả kế hoạch |

### Biểu đồ Sản xuất mỗi ngày

![Sản xuất mỗi ngày](images/huong-dan/14-san-luong-moi-ngay.png)

Mỗi cột là số đèn phải làm trong một ngày (số 1 là trục số lượng). Hộp số 2: ngày 22-01-2027 làm 9 đèn.

- **Cột cao hơn hẳn** (cuối tháng 12, đầu tháng 1): sản xuất cho các tuần bán nhiều và dồn trước Tết.
- **Khe trống một ngày:** Chủ nhật hoặc ngày lễ. **Khoảng trống dài đầu tháng 2:** xưởng nghỉ Tết.
- Các cột trước ngày đầu kỳ bán là lô phải làm trước. Ở đoạn này biểu đồ chỉ vẽ ngày có làm, nên khoảng cách giữa các nhãn ngày không đều.

### Biểu đồ Tồn kho dự kiến

![Tồn kho dự kiến](images/huong-dan/15-ton-kho-du-kien.png)

| Số | Phần | Cách đọc |
|---|---|---|
| 1 | Đường màu **Tồn kho dự kiến** | Số đèn còn lại sau mỗi ngày bán, nếu bán và sản xuất đúng kế hoạch |
| 2 | Đường đứt **Tồn an toàn** | Mức dự phòng không muốn chạm xuống dưới |
| 3 | Hộp số | Ngày 13-02-2027 còn 104,4 đèn, trong khi tồn an toàn là 52 |

Hình răng cưa là đúng: **tăng dựng đứng** vào ngày đầu mỗi tuần bán vì lô mới sẵn sàng, rồi **giảm dần** khi bán, cuối tuần về gần đường đứt.

- Đường màu xuống **dưới đường đứt**: đang dùng vào phần dự phòng.
- Đường màu xuống **dưới 0**: dự kiến thiếu hàng.

### Bảng Lô sản xuất

![Lô sản xuất](images/huong-dan/16-lo-san-xuat.png)

| Số | Phần | Cách đọc |
|---|---|---|
| 1 | Máy thiếu giờ | ✕ Final Assembly Bench 2 thiếu 37,7 giờ thường. Tổng của cả kế hoạch, không riêng sản phẩm đang xem |
| 2 | Nút hoặc dòng chữ | Nút **Tạo … Lệnh sản xuất nháp** khi còn lô chưa có lệnh; ngược lại là một câu giải thích, xem [mục 9](#9-duyệt-và-tạo-đơn-nháp) |
| 3 | **Lô** | Mỗi sản phẩm một lô cho mỗi tuần bán |
| 4 | **Số lượng** | Số đèn của lô |
| 5 | **Sản xuất** | Ngày bắt đầu đến ngày làm xong |
| 6 | **Bán từ** | Ngày đầu của tuần bán. Lô phải làm xong và kiểm tra xong trước ngày này |
| 7 | **Làm sớm** | "18 đơn vị, máy kín việc": 18 đèn được đẩy lên làm trước vì những ngày sát tuần bán máy đã đầy |
| 8 | **Lệnh sản xuất** | Mã lệnh và trạng thái trong ERPNext. Bấm để mở |

**Vì sao lô W05 bắt đầu từ 22-12-2026 mà đến 29-01-2027 mới bán?** Tháng 1 máy kín việc, nên 18 đèn được làm sớm. Hệ thống chỉ làm sớm chừng nào **chi phí giữ hàng** (20% giá trị mỗi năm)
còn thấp hơn **chi phí tăng ca** (thêm 50% mỗi giờ). Ví dụ đèn 9W được làm sớm tối đa 64 ngày ở máy lắp ráp cuối, 14 ngày ở máy đóng gói.
Thuật toán ở sơ đồ [SD-09 San tải](SO_DO.md#sd-09-san-tải).

"Tồn kho đủ bán. Không cần sản xuất." hiện khi sản phẩm không có lô nào.

## 8. Bước 3. Vật tư và nhà cung cấp

**Câu hỏi:** mua gì, bao nhiêu, của ai, đặt ngày nào?

### Ba ô số và bảng Nhà cung cấp

![Vật tư và nhà cung cấp](images/huong-dan/17-vat-tu-the.png)

| Số | Phần | Cách đọc, theo ví dụ Quý 1/2027 |
|---|---|---|
| 1 | **Nguyên vật liệu cần mua** | 585.558.000 ₫, chia thành 79 đợt giao từ 5 nhà cung cấp |
| 2 | **Đã đặt mua** | 245.273.000 ₫. Chỉ tính Đơn mua hàng **đã gửi**; đơn nháp chưa được tính |
| 3 | **Lần đặt tiếp theo** | Ngày gần nhất còn đơn phải gửi: 26-12-2026, cần đặt 50.185.000 ₫. "Đã đặt đủ." khi không còn |
| 4 | Nút hoặc dòng chữ | Nút **Tạo Đơn mua hàng nháp**, hoặc câu giải thích vì sao không có nút |
| 5 | **Nhà cung cấp** | Bấm để mở hồ sơ nhà cung cấp |
| 6 | **Số đợt giao** | Số dòng trong bảng **Các đợt giao** thuộc nơi này |
| 7 | **Thành tiền** | Xếp từ nhiều đến ít |
| 8 | **Giao hàng** | ✓ Kịp, hoặc ! số đợt về sau ngày cần |

### Bảng Tổng cho từng vật tư

![Tổng cho từng vật tư](images/huong-dan/18-tong-vat-tu.png)

| Số | Cột | Cách đọc, theo dòng Aluminum Heat Sink |
|---|---|---|
| 1 | **Nguyên vật liệu** | Tên vật tư |
| 2 | **Tổng nhu cầu** | 3.142 cái theo định mức của mọi lô trong kỳ |
| 3 | **Lấy từ tồn** | 35. Cộng cả phần dư của đợt giao trước trong cùng kế hoạch, xem giải thích dưới |
| 4 | **Số lượng đặt** | 3.140, đã làm tròn theo quy cách đóng gói |
| 5 | **Thành tiền** | 118.512.000 ₫ |
| 6 | **Nhà cung cấp** | Có thể nhiều nơi: đợt gấp mua nơi nhanh, đợt sau mua nơi rẻ |

**Vì sao Tổng nhu cầu − Lấy từ tồn không bằng Số lượng đặt?** Vì mỗi đợt phải mua tròn hộp nên thường dư vài cái. Phần dư được dùng cho đợt sau và được cộng vào **Lấy từ tồn** lần nữa.
Đọc theo từng đợt ở bảng dưới thì phép tính luôn khớp.

### Bảng Các đợt giao

Đây là bảng quan trọng nhất của bước 3. Mỗi dòng là **một lần nhà cung cấp mang hàng đến**.

![Các đợt giao](images/huong-dan/19-cac-dot-giao.png)

| Số | Cột | Cách đọc |
|---|---|---|
| 1 | **Nguyên vật liệu** | |
| 2 | **Cần trước** | Ngày vật tư phải có trong kho: ngày bắt đầu lô sớm nhất cần nó, trừ 2 ngày kiểm tra đầu vào |
| 3 | **Tổng nhu cầu** | Lượng mà các lô trong tháng đó cần. Nhu cầu gộp theo tháng, đổi thành tuần được ở thẻ Thiết lập |
| 4 | **Lấy từ tồn** | Tồn kho còn dùng được, cộng phần dư của đợt trước. Cách tính tồn dùng được ở ngay dưới bảng |
| 5 | **Số lượng đặt** | Phần còn thiếu, làm tròn lên theo lượng tối thiểu và hộp |
| 6 | **Tồn an toàn** | "+… để bù tồn an toàn" khi tồn kho đang thấp hơn mức **Safety Stock** trên hồ sơ vật tư. Chỉ mua bù ở đợt đầu |
| 7 | **Nhà cung cấp** | Tên, và lý do chọn bằng chữ nhỏ. "Đủ tồn kho" khi không phải mua |
| 8 | **Đơn giá** | Giá đã áp bậc. "mua lên bậc …" khi hệ thống mua nhiều hơn để được giá rẻ hơn; "giá theo bậc, giá niêm yết …" khi lượng cần đã đủ bậc |
| 9 | **Ngày đặt** | Phải gửi đơn vào ngày này |
| 10 | **Ngày nhận** | Ngày đặt cộng thời gian giao. "! Trễ 4 ngày" khi về sau ngày cần |
| 11 | Đơn mua hàng | Mã đơn và trạng thái. Kế hoạch nháp thì là nút **So sánh** |

**Tồn dùng được** = tồn kho hiện có + hàng sắp về − vật tư mà các lô chưa xong của kế hoạch trước còn cần.

- **Hàng sắp về** gồm phần chưa nhận của mọi Đơn mua hàng đã gửi, kể cả đơn lập ngoài kế hoạch, và phần kế hoạch trước còn phải đặt (đơn nháp, hoặc chưa có đơn).
- Sửa số lượng trên đơn thì kế hoạch sau tính theo số mới. Đơn đã gửi được đóng sớm bằng nút **Đóng** của ERPNext thì phần chưa nhận không còn được tính.
- Đơn bị hủy mà chưa tạo lại vẫn được tính là sẽ đặt, vì các lô của kế hoạch trước vẫn cần vật tư đó. Không cần nữa thì hủy hoặc đóng kế hoạch trước.

**Đọc thử dòng 5:** đến 04-01-2027 cần 928 cái, còn dư 1, thiếu 927. Tản nhiệt đóng hộp 20 cái nên đặt 940. Binh Duong giao 14 ngày, nên phải đặt ngày 21-12-2026.

**Đọc thử dòng 1:** cần trước 30-09-2026, nhưng kế hoạch lập ngày 01-10-2026, nên đặt ngay vẫn trễ. Hệ thống chọn Dong Nai vì giao nhanh nhất (3 ngày), dù đắt nhất.

### So sánh và đổi nhà cung cấp

Bấm **So sánh** ở một dòng của kế hoạch nháp:

![So sánh nhà cung cấp](images/huong-dan/20-so-sanh-nha-cung-cap.png)

| Số | Phần | Cách đọc, theo ví dụ |
|---|---|---|
| 1 | Nhu cầu của đợt này | Cần 50 trước ngày 27-02-2027 |
| 2 | **Nhà cung cấp** | Nhãn ✓ **Đang chọn** ở nơi kế hoạch đang dùng |
| 3 | **Đơn giá** | Binh Duong 37.250 ₫, Saigon 38.400 ₫, Dong Nai 41.800 ₫ |
| 4 | **Số lượng đặt** | Có thể nhiều hơn số cần và khác nhau giữa các nơi. Ví dụ cần 50 nhưng đặt 60, vì nơi đó đóng hộp 20 cái |
| 5 | **Thành tiền** | Số dùng để so sánh: đơn giá thấp chưa chắc tổng tiền thấp |
| 6 | **Thời gian giao** | Số ngày từ lúc đặt đến lúc nhận |
| 7 | **Đúng hẹn** | Binh Duong 96,8%: gộp số nhập tay 91% với 18/18 lần giao đúng hạn trong 365 ngày |
| 8 | **Ngày nhận** | |
| 9 | **Đánh giá** | Xem bảng dưới |
| 10 | **Chọn** | Đổi sang nơi này |

| Đánh giá | Nghĩa |
|---|---|
| ✓ Rẻ nhất mà kịp hạn | Tổng tiền thấp nhất trong các nơi giao kịp và đúng hẹn từ 90%. Hệ thống chọn nơi này |
| ✓ Kịp và đáng tin cậy | Cũng đạt, nhưng đắt hơn |
| ! Kịp nhưng hay giao trễ | Giao kịp trên giấy, nhưng tỷ lệ đúng hẹn dưới 90% |
| ✕ Trễ | Không kịp ngày cần, dù rẻ đến đâu |

**Đổi nhà cung cấp:** bấm **Chọn** → ghi **Lý do** → **Chọn**. Bảng và tổng tiền cập nhật ngay, dòng đó ghi "Người dùng chọn". Nơi mới bắt mua dư nhiều hơn thì các đợt sau của vật tư đó tự giảm. Khi **Tính lại**, lựa chọn này vẫn được giữ.

**Tỷ lệ đúng hẹn** = (10 × số nhập tay + 100 × số lần đúng hẹn) / (10 + số lần giao). Số nhập tay nằm ở ô **Tỷ lệ giao đúng hẹn** trên hồ sơ nhà cung cấp, chỉ tính như 10 lần giao; càng
nhiều lần giao thật, số đo càng nặng ký. "nhập tay, chưa có lần giao nào" nghĩa là chưa có số đo.

**Mua lên bậc giá:** hệ thống chỉ mua thêm để đạt bậc khi tiền hàng cộng chi phí giữ phần mua thêm vẫn thấp hơn. Bậc giá là **Quy tắc định giá** (Pricing Rule) của ERPNext.
Toàn bộ quy tắc chọn: sơ đồ [SD-08](SO_DO.md#sd-08-chọn-nhà-cung-cấp).

## 9. Duyệt và tạo đơn nháp

![Nút duyệt](images/huong-dan/21-nut-duyet.png)

| Số | Phần | Ý nghĩa |
|---|---|---|
| 1 | **Nháp** | Mọi thứ còn sửa được |
| 2 | **Tính lại** | Tính lại với dữ liệu mới nhất |
| 3 | **Duyệt kế hoạch** | Chỉ quản lý thấy nút này |

### Trước khi duyệt nên xem gì

- [ ] **Tổng quan → Cần chú ý**: không còn dòng ✕ mà bạn chưa hiểu.
- [ ] **Bước 1**: tổng kỳ của từng sản phẩm hợp lý so với kỳ trước.
- [ ] **Bước 2**: tồn đầu kỳ đúng nguồn; máy thiếu giờ đã có hướng xử lý.
- [ ] **Bước 3**: các đợt trễ và các nơi "Người dùng chọn" có lý do.

### Duyệt

1. Quản lý bấm **Duyệt kế hoạch**, đọc câu hỏi "Duyệt …? Sau khi duyệt, số liệu được chốt và có thể tạo đơn nháp.", rồi bấm **Có**.
2. Trạng thái đổi sang **Đã duyệt**. Số liệu không đổi nữa, kể cả khi giá hay định mức gốc thay đổi. Muốn sửa phải [hủy và lập bản sửa đổi](#hủy-và-lập-bản-sửa-đổi).

Hệ thống **từ chối duyệt** khi:

- kế hoạch chưa tính, hoặc còn vật tư chưa có nhà cung cấp;
- trùng ngày với một kế hoạch đã duyệt còn mở;
- **số liệu đã cũ**: từ lần tính trước, tồn kho, giá, đơn mua hoặc kế hoạch kỳ trước đã đổi đến mức lô hay vật tư phải khác đi. Hệ thống tính thử lại lúc bấm duyệt để biết điều này.
  Bấm **Tính lại**, xem lại số liệu, rồi duyệt.

### Tạo đơn nháp

| | Đơn mua hàng | Lệnh sản xuất |
|---|---|---|
| Ở đâu | Bước 3, góc phải mục **Nhà cung cấp** | Bước 2, góc phải mục **Lô sản xuất** |
| Nút | **Tạo Đơn mua hàng nháp** | **Tạo … Lệnh sản xuất nháp**, số trong nút là số lô chưa có lệnh |
| Ai | Quản lý, Mua hàng | Kế hoạch, Quản lý |
| Gom thế nào | Một đơn cho mỗi **nhà cung cấp và ngày đặt**, nhiều vật tư trên một đơn | Một lệnh cho mỗi **lô** |
| Ngày trên đơn | Ngày đặt và ngày nhận của kế hoạch | Ngày bắt đầu và ngày xong của lô |
| Kết quả | "Đã tạo … Đơn mua hàng nháp." | "Đã tạo … Lệnh sản xuất nháp." |

Bấm hai lần, hoặc hai người cùng bấm, vẫn không ra đơn trùng.

**Không thấy nút?** Câu chữ ở đúng chỗ đó cho biết lý do:

| Câu hiện ra | Lý do |
|---|---|
| Có thể tạo đơn sau khi duyệt. | Kế hoạch còn nháp |
| Mọi lần giao đã có Đơn mua hàng. / Mọi lô đã có Lệnh sản xuất. | Đã tạo đủ. Xem mã đơn ở cột cuối của bảng. Quý 1/2027 của bản demo đang như vậy |
| Chỉ quản lý và người mua hàng tạo được Đơn mua hàng. | Bạn đang đăng nhập bằng tài khoản kế hoạch |
| Chỉ người lập kế hoạch và quản lý tạo được Lệnh sản xuất. | Bạn đang đăng nhập bằng tài khoản mua hàng |

Hệ thống không dùng Yêu cầu mua hàng (Material Request): việc duyệt kế hoạch thay cho bước đó.

## 10. Chứng từ mua hàng

Từ đây trở đi là màn hình gốc của ERPNext. Mọi chứng từ theo cùng một nhịp:

> **Lưu** (bản nháp, sửa được) → **Gửi** (có hiệu lực, không sửa được) → **Hủy** nếu sai → **Sửa đổi** để lập bản thay thế

Khi bấm **Gửi**, ERPNext hỏi "Gửi vĩnh viễn …?"; bấm **Có**.

### 10.1. Kiểm tra và gửi Đơn mua hàng

**Ai:** mua hàng hoặc quản lý. **Mở:** bấm mã đơn ở cột cuối bảng **Các đợt giao**, hoặc menu **Đơn mua hàng**.

![Đơn mua hàng nháp](images/huong-dan/22-don-mua-nhap.png)

| Số | Phần | Kiểm tra gì |
|---|---|---|
| 1 | **Nháp** | Chưa có hiệu lực, chưa tính vào ô **Đã đặt mua** |
| 2 | **Gửi** | Bấm khi mọi thứ đúng |
| 3 | **Nhà cung cấp** | Đúng nơi kế hoạch đã chọn |
| 4 | **Ngày** | Ngày đặt theo kế hoạch. **Nên gửi đơn vào đúng ngày này** |
| 5 | **Yêu cầu trước** | Ngày hẹn giao. Dùng để đánh giá đúng hẹn sau này |
| 6 | **Đặt kho mục tiêu** | Kho nhận vật tư: Stores |
| 7 | **Mục** | Mỗi dòng một vật tư: số lượng, đơn giá, thành tiền lấy từ kế hoạch |
| 8 | **Kết nối** | Sau này xem Biên nhận mua hàng của đơn ở đây |

**Sau khi gửi:** trạng thái thành **Nhận và thanh toán**. Trên Bảng kế hoạch, ô **Đã đặt mua** tăng và ô **Lần đặt tiếp theo** nhảy sang ngày kế. ERPNext không tự gửi email cho nhà cung cấp trong bản demo.

### 10.2. Nhận hàng: tạo Biên nhận mua hàng

Khi hàng đến, mở Đơn mua hàng đã gửi, bấm **Tạo → Biên nhận mua hàng** (số 2). Số 1 là trạng thái còn chờ nhận hàng.

![Tạo biên nhận](images/huong-dan/23-tao-bien-nhan.png)

ERPNext chép sẵn các dòng từ đơn mua:

![Biên nhận mua hàng](images/huong-dan/24-bien-nhan.png)

| Số | Phần | Cách điền |
|---|---|---|
| 1 | **Lưu**, sau đó thành **Gửi** | Bấm cả hai lần |
| 2 | **Ngày** | Ngày nhận thật. Không được trước ngày của Đơn mua hàng |
| 3 | **Kho được chấp nhận** | Stores |
| 4 | **Số lượng được chấp nhận** | Số đạt sau khi kiểm tra. Nhận thiếu thì nhập số thật |
| 5 | **Số lượng bị từ chối** | Số không đạt. Nhập vào đây thì ERPNext đòi thêm **Kho bị từ chối** |

**Sau khi gửi:**

- Tồn kho vật tư ở Stores tăng theo **số được chấp nhận** và **đơn giá thật**. Đơn giá này đi vào giá thành của lô.
- Nhận đủ thì Đơn mua hàng chuyển sang **Cần thanh toán**. Nhận thiếu thì vẫn là **Nhận và thanh toán**; lần sau lại bấm **Tạo → Biên nhận mua hàng** cho phần còn lại.
- Ngày nhận so với ngày hẹn được dùng để tính **Đúng hẹn** cho các kế hoạch lập hoặc tính lại sau đó. Kế hoạch đã duyệt không đổi.

**Cần thanh toán** là điểm cuối trong phạm vi dự án. Hóa đơn mua hàng và thanh toán thuộc kế toán.

### 10.3. Khi đơn mua sai

| Tình huống | Làm gì | Kế hoạch thay đổi thế nào |
|---|---|---|
| Đơn còn nháp, sai ít | Sửa ngay trên đơn, **Lưu** | Kế hoạch này giữ số cũ. Kế hoạch của kỳ sau tính theo số trên đơn |
| Đơn còn nháp, muốn tạo lại từ kế hoạch | Mở đơn, **⋯ → Xóa** hoặc **Loại bỏ** | Nút **Tạo Đơn mua hàng nháp** hiện ra |
| Đơn đã gửi, chưa nhận hàng | **Hủy**, rồi **Sửa đổi** để lập đơn thay thế | Kế hoạch tự trỏ sang đơn mới |
| Đơn đã gửi, đã nhận hàng | Hủy Biên nhận mua hàng trước, rồi hủy đơn | |

> **Xóa hay Loại bỏ?** Cả hai nằm trong menu **⋯** của đơn nháp, và cả hai đều cho tạo lại đơn từ kế hoạch. **Xóa** (Shift+Ctrl+D) bỏ hẳn đơn. **Loại bỏ** giữ đơn lại ở trạng thái Đã hủy để còn dấu vết.
> Đơn đã hủy cũng vậy: nút **Tạo Đơn mua hàng nháp** hiện lại. Hãy chọn **một** cách, **Sửa đổi** đơn cũ hoặc tạo lại từ kế hoạch. Đã tạo lại rồi mà còn bấm **Sửa đổi** đơn cũ thì hệ thống từ chối, để không có hai đơn cho cùng một lần giao. Lệnh sản xuất cũng vậy.

Vòng đời của đơn mua: sơ đồ [SD-23](SO_DO.md#sd-23-đơn-mua-hàng).

## 11. Chứng từ sản xuất

Đường đi: **Lệnh sản xuất → năm Thẻ công việc → Bút toán tồn kho**. Trình tự đầy đủ: [SD-11](SO_DO.md#sd-11-sản-xuất-một-lô) và [SD-18](SO_DO.md#sd-18-lệnh-sản-xuất-đến-nhập-kho).

### 11.1. Kiểm tra và gửi Lệnh sản xuất

**Ai:** kế hoạch hoặc quản lý. **Khi nào:** vào ngày bắt đầu của lô, khi vật tư đã nhận và kiểm tra xong. **Mở:** bấm mã lệnh ở bảng **Lô sản xuất**.

![Lệnh sản xuất nháp](images/huong-dan/25-lenh-nhap.png)

| Số | Phần | Kiểm tra gì |
|---|---|---|
| 1 | **Nháp** | Còn sửa được số lượng và ngày. Đây cũng là lúc bước 4 tự ghi được chi phí tăng ca vào lệnh |
| 2 | **Gửi** | Sau khi gửi, lệnh thành **Chưa bắt đầu** |
| 3 | **Mặt hàng cần Sản xuất** | Loại đèn |
| 4 | **Số BOM** | Định mức nhiều cấp: gồm cả module LED và bộ nguồn |
| 5 | **Số lượng Để Sản xuất** | Số lượng của lô, ví dụ 107 |
| 6 | **Các yêu cầu vật tư** | Từng vật tư cần dùng và số đang có trong kho |
| 7 | **Bỏ qua chuyển nguyên vật liệu sang Kho WIP** | Đã đánh dấu: vật tư trừ thẳng từ Stores khi hoàn thành, không cần phiếu chuyển kho |

**Khi gửi, ERPNext tự tạo năm Thẻ công việc**, mỗi công đoạn một thẻ. Xem ở thẻ **Các thẻ công việc** của lệnh.

### 11.2. Ghi Thẻ công việc

![Thẻ công việc](images/huong-dan/26-the-cong-viec.png)

| Số | Phần | Ý nghĩa |
|---|---|---|
| 1 | **Mở** | Chưa làm |
| 2 | Ba bước của ERPNext | Gợi ý tiến trình của thẻ |
| 3 | **Bắt đầu công việc** | Cách 1: bấm giờ theo nhân viên, xem bên dưới |
| 4 | **Lệnh sản xuất** | Lệnh mà thẻ thuộc về |
| 5 | **Hoạt động** | Công đoạn, ví dụ Driver Assembly |
| 6 | **Số lượng để sản xuất** | |
| 7 | **Máy** | Máy theo định mức |
| 8 | **Nhật ký thời gian** | Nơi lưu giờ làm thật. Cách 2: tự nhập ở đây |

**Cách 1. Bấm giờ khi đang làm**

1. Bấm **Bắt đầu công việc**. Ở hộp **Gán Công việc cho Nhân viên**, bấm vào ô và chọn người làm (bản demo có 10 nhân viên giả lập), rồi bấm **Gửi**. Đồng hồ chạy, thẻ thành **Đang thực hiện**.
2. Nghỉ giữa chừng thì bấm **Tạm dừng công việc**.
3. Làm xong thì bấm **Hoàn thành Công việc**. Hộp hiện ra điền sẵn mọi sản phẩm là đạt. Có sản phẩm hỏng thì giảm **Số lượng Đã hoàn thành** và ghi phần hỏng vào **Số lượng Tổn thất**. Bấm **Cập nhật**.
4. Bấm **Gửi**. Thẻ thành **Đã hoàn thành**.

Giờ được tính theo đồng hồ thật, nên bấm bắt đầu rồi hoàn thành ngay thì chi phí công đoạn gần bằng 0. **Khi trình bày, nên dùng cách 2** để giá thành có số hợp lý.

**Cách 2. Nhập giờ sau khi làm**, ở thẻ **Nhật ký thời gian**:

![Nhật ký thời gian](images/huong-dan/27-nhat-ky-thoi-gian.png)

1. Mở thẻ **Nhật ký thời gian** (số 1), bấm **Thêm hàng** (số 4).
2. Nhập **Từ thời gian** (số 2), giờ kết thúc, và **Số lượng Hoàn thành** (số 3).
3. Có sản phẩm hỏng thì **chỉ nhập số đạt**. Khi lưu, ERPNext tự tính **Số lượng Lỗ** = số phải làm − số đạt. Ví dụ phải làm 107, đạt 104 thì lỗ 3. Các công đoạn sau cũng nhập 104.
4. **Lưu** (thẻ thành **Đang thực hiện**), rồi **Gửi** (số 5). Thẻ thành **Đã hoàn thành**.

Với cả hai cách, làm lần lượt cho cả năm thẻ: hai thẻ lắp module LED và lắp bộ nguồn làm song song, rồi lắp ráp cuối, kiểm tra điện, đóng gói.

**Dùng tiếp ở đâu:** giờ thật × đơn giá giờ của máy = chi phí công đoạn, đi vào nguyên nhân **Giờ công và giờ máy** ở bước 5.

### 11.3. Hoàn thành và nhập kho

Khi thẻ đầu tiên có giờ làm, lệnh chuyển sang **Đang xử lý** (số 1) và có nút **Hoàn thành** (số 2). Số 3 là danh sách năm thẻ.

![Lệnh đang làm](images/huong-dan/28-lenh-dang-lam.png)

1. Bấm **Hoàn thành**. Hộp **Chọn Số lượng** điền sẵn số tối đa. Nhập ít hơn nếu mới xong một phần. Bấm **Tạo**.
2. ERPNext mở một **Bút toán tồn kho** mới. Nếu hiện thông báo "Không được phép đối với Cài đặt tồn kho", bấm **X** để đóng; thông báo này không chặn việc.
3. Kiểm tra theo bảng dưới, bấm **Lưu**, rồi **Gửi**.

![Bút toán tồn kho](images/huong-dan/29-but-toan.png)

| Số | Phần | Kiểm tra gì |
|---|---|---|
| 1 | **Gửi** | Sau khi gửi, tồn kho thay đổi ngay |
| 2 | **Loại bút toán tồn kho** | Phải là **Sản xuất** |
| 3 | **Lệnh sản xuất** | Lệnh của lô |
| 4 | **Kho nguồn** | 11 dòng vật tư trừ từ Stores |
| 5 | **Kho đích** | Dòng cuối là thành phẩm, nhập vào Finished Goods |
| 6 | **Số lượng** | Lượng theo định mức. **Dùng nhiều hoặc ít hơn thì sửa ở đây**, để giá thành ra đúng nguyên nhân **Lượng vật tư** |
| 7 | **Xử lý Lỗ** | Số sản phẩm hỏng, ERPNext lấy sẵn từ các Thẻ công việc. Đi vào nguyên nhân **Hao hụt** |
| 8 | **Chi phí bổ sung** | Chi phí công đoạn do ERPNext điền. Tăng ca phát sinh sau khi đã gửi lệnh thì **thêm một dòng ở đây** |

**Sau khi gửi:** tồn vật tư giảm, tồn thành phẩm tăng. Khi số đạt cộng số hỏng bằng số của lệnh, lệnh thành **Đã hoàn thành**. Trên Bảng kế hoạch, bước 4 ghi lô **Đã xong**, bước 5 chuyển từ chi phí dự kiến
sang chi phí thực tế. Nếu kho không đủ vật tư, ERPNext không cho gửi: hãy nhận hàng trước.

## 12. Bước 4. Điều hành sản xuất

**Câu hỏi:** sản xuất có kịp không, và khi có sự cố thì nên làm gì?

Mỗi lần mở, trang đọc các Lệnh sản xuất rồi **mô phỏng từ hôm nay** đến khi mọi lô xong. Vì vậy số thay đổi theo ngày xem. Mọi kế hoạch đã duyệt còn mở dùng chung máy nên được mô phỏng cùng nhau.

### Bốn ô số

![Bốn ô điều hành](images/huong-dan/30-dieu-hanh-the.png)

| Số | Ô | Cách đọc |
|---|---|---|
| 1 | **Lô đã xong** | 2 / 39 lô, và tổng số đèn đã làm |
| 2 | **Lô trễ so với kế hoạch** | Xong sau ngày kế hoạch, kèm số ngày trễ nhiều nhất. 0 là "đúng tiến độ", vạch xanh; có trễ là vạch vàng |
| 3 | **Lô lỡ tuần bán** | Xong sau khi tuần bán của lô đã bắt đầu, vạch đỏ. Dòng nhỏ: "đủ hàng bán", hoặc "hết hàng từ …" |
| 4 | **Chi phí thêm do tăng ca** | Tiền và số giờ tăng ca của các phương án đã áp dụng |

**Trễ khác lỡ tuần bán.** Lô có thể xong trễ vài ngày so với kế hoạch mà vẫn trước tuần bán, vì có 2 ngày kiểm tra và phần làm sớm. **Lỡ tuần bán** mới ảnh hưởng đến khách.
Và lỡ tuần bán chưa chắc **hết hàng**: tồn an toàn có thể bù được.

### Nếu máy dừng thì sao

![Biểu mẫu sự cố](images/huong-dan/31-bieu-mau-su-co.png)

| Số | Ô | Cách điền |
|---|---|---|
| 1 | **Sự cố** | **Hỏng máy**, **Bảo trì**: máy dừng hẳn. **Thiếu nhân công**: hiện thêm ô **Công suất mất (%)**. **Tăng ca**: hiện thêm ô **Số giờ mỗi ngày** |
| 2 | **Máy** | Máy gặp sự cố. Để trống là mọi máy, chỉ dùng cho thiếu nhân công và tăng ca |
| 3 | **Từ ngày** | Điền sẵn ngày mai |
| 4 | **Số ngày** | Số ngày sự cố kéo dài, tính cả Chủ nhật |
| 5 | **Tăng ca tối đa (giờ mỗi ngày)** | Giới hạn cho hai phương án có tăng ca. Luật cho tối đa nửa ngày làm việc (4 giờ) và 40 giờ mỗi tháng; mô phỏng giữ giới hạn này trên từng máy |
| 6 | **So sánh phương án** | Mô phỏng bốn cách xử lý. **Chưa lưu gì** |
| 7 | **Tìm ngày bảo trì tốt nhất** | Dùng khi chủ động chọn được ngày dừng máy |

### Đọc bốn phương án

![Bốn phương án](images/huong-dan/32-bon-phuong-an.png)

Ảnh là kết quả khi **Final Assembly Bench 1** dừng 7 ngày từ 26-12-2026, tăng ca tối đa 2 giờ mỗi ngày:

| Số | Phương án | Lô trễ | Lô lỡ tuần bán | Trễ lâu nhất | Hết hàng | Tăng ca | Chi phí thêm |
|---|---|---|---|---|---|---|---|
| 1 | **Không xử lý** | 1 | 1 | 2 ngày | Không | 0 giờ | 0 ₫ |
| 2 | **Dùng máy khác** (cùng loại) | 1 | 1 | 1 ngày | Không | 0 giờ | 0 ₫ |
| 3 | **Tăng ca** | 1 | 1 | 1 ngày | Không | 7,3 giờ | 218.000 ₫ |
| 4 | **Máy khác và tăng ca** ✓ Khuyên dùng | 0 | 0 | 0 ngày | Không | 6,8 giờ | 204.500 ₫ |

- **Khuyên dùng** (số 5) xếp theo thứ tự: ít lô lỡ tuần bán nhất, trễ ngắn nhất, chi phí thấp nhất. Đây là gợi ý; quản lý có thể chọn phương án khác.
- Dòng **Hết hàng** ghi "Không", hoặc "thiếu … sản phẩm".
- Bên dưới là bảng "Nếu không xử lý, các lô sau xong trễ:" với **Lô**, **Ngày xong theo kế hoạch**, **Ngày xong dự kiến**, **Trễ**, và cột **Bán hàng** ("Vẫn kịp" hoặc "Lỡ tuần bán").
  "Sự cố này không làm trễ lô nào" nghĩa là không cần làm gì.
- Kết quả phụ thuộc ngày xem: cùng sự cố này, xem ngày 24/12/2026 thì "Không xử lý" để lại 2 lô trễ.

**Áp dụng** (chỉ quản lý, và kế hoạch phải đã duyệt): bấm **Áp dụng** trên thẻ → **Có**. Hệ thống ghi một chứng từ **Sự cố sản xuất LED**, đổi **Ngày xong dự kiến** của các lô còn mở, và ghi ngày xong cùng
chi phí tăng ca vào các Lệnh sản xuất **còn nháp**. Lệnh **đã gửi** không sửa được, nên khi hoàn thành hãy tự thêm tiền tăng ca vào **Chi phí bổ sung** của bút toán.

### Tìm ngày bảo trì tốt nhất

![Ngày bảo trì](images/huong-dan/33-ngay-bao-tri.png)

Hệ thống thử dừng máy ở từng ngày trong 8 tuần tới và đưa ra năm ngày ít ảnh hưởng nhất.

| Số | Cột | Cách đọc |
|---|---|---|
| 1, 2 | **Từ ngày**, **Đến ngày** | Khoảng dừng máy |
| 3 | **Lô trễ** | |
| 4 | **Lô lỡ tuần bán** | Xếp hạng theo cột này trước |
| 5 | **Trễ lâu nhất** | |
| 6 | **Dùng ngày này** | Điền ngày vào biểu mẫu và đổi sự cố thành **Bảo trì**. Tiếp theo bấm **So sánh phương án** |

### Sự cố đã ghi

Bảng liệt kê các sự cố đang áp dụng: **Sự cố**, **Máy** ("Mọi máy" nếu để trống), **Số ngày**, **Phương án**, **Chi phí thêm**, **Ghi chú**. Quản lý bấm **Gỡ** khi sự cố không xảy ra hoặc đã xử lý xong sớm;
ngày xong dự kiến được tính lại. Mở chứng từ **Sự cố sản xuất** để sửa hoặc xóa cũng cho kết quả như trên trang: cùng giới hạn tăng ca, và ngày xong được tính lại. "Chưa ghi sự cố nào. Sản xuất theo kế hoạch." là trạng thái ban đầu của bản demo.

### Tải máy theo tuần

![Tải máy theo tuần](images/huong-dan/34-tai-may.png)

Mỗi dòng là một máy (số 1), mỗi cột là một tuần, tên cột là ngày thứ Hai (số 2). Ô ghi **phần trăm giờ làm thường đã có việc**; màu càng đậm càng kín.

| Thấy | Nghĩa |
|---|---|
| Final Assembly Bench 2 từ 85% đến 98% gần như mọi tuần | **Nút cổ chai**. Máy này hỏng thì trễ ngay |
| Driver Assembly Bench 2 và Packaging Bench 2 luôn 0% | Máy dự phòng: định mức không dùng, nhưng phương án **Dùng máy khác** sẽ dùng |
| 100% | Không còn giờ trống, muốn làm thêm phải tăng ca |
| – | Tuần đó máy không có giờ làm |

Bảng gồm 12 tuần kể từ tuần có việc đầu tiên. Tuần hiện tại chỉ tính từ hôm nay. "Không còn việc đang mở" khi mọi lô đã xong.

### Các lô

![Các lô](images/huong-dan/35-cac-lo.png)

| Số | Cột | Cách đọc |
|---|---|---|
| 1 | **Lô** | Lô chưa xong nằm trên, lô đã xong nằm dưới |
| 2 | **Đã làm** | 24 / 29: đã nhập kho 24 trên 29 đèn |
| 3 | **Ngày xong theo kế hoạch** | |
| 4 | **Ngày xong dự kiến** | Theo mô phỏng từ hôm nay, có tính sự cố đã ghi |
| 5 | **Trạng thái** | ✓ **Đã xong** · ✓ **Đúng tiến độ** · ! **Trễ … ngày, vẫn kịp bán** · ✕ **Trễ … ngày, lỡ tuần bán**. Quy tắc: [SD-25](SO_DO.md#sd-25-nhãn-trạng-thái-của-một-lô) |
| 6 | **Lệnh sản xuất** | Mã và trạng thái của ERPNext |

## 13. Bước 5. Giá thành lô

**Câu hỏi:** mỗi lô tốn bao nhiêu so với chuẩn, và chênh lệch do đâu?

- **Chuẩn**: chi phí *nên* tốn, chốt lúc tính kế hoạch, theo định mức × giá mua chuẩn + giờ định mức × đơn giá giờ.
- **Thực tế**: chi phí *đã* tốn, đọc từ Lệnh sản xuất, Thẻ công việc và Bút toán tồn kho.
- **Dự kiến**: cho lô chưa làm, theo giá mua của kế hoạch và tăng ca mô phỏng.

### Bốn ô số và bảng nguyên nhân

![Tổng giá thành](images/huong-dan/36-gia-thanh-the.png)

| Số | Phần | Cách đọc, theo ví dụ Quý 4/2026 |
|---|---|---|
| 1 | **Lô đã có chi phí thực tế** | 41 / 41 lô đã có ít nhất một phần nhập kho |
| 2 | **Chi phí thực tế** | 809.316.362 ₫, trong khi chuẩn cho cùng số đèn là 803.104.600 ₫ |
| 3 | **Chênh lệch so với chuẩn** | +0,8%, tức tốn thêm 6.211.762 ₫. Vạch vàng khi vượt, đỏ khi vượt từ 5% |
| 4 | **Lô vượt chuẩn từ 5%** | 5 lô cần xem kỹ |
| 5 | **Vì sao chi phí thực tế khác chuẩn** | Chia 6.211.762 ₫ theo năm nguyên nhân. Cộng năm dòng lại bằng đúng ô số 3 |

**Số dương là tốn thêm, số âm là tiết kiệm.** Ở đây giá vật tư tiết kiệm 2.255.802 ₫, nhưng hao hụt tốn thêm 3.297.400 ₫ và tăng ca 3.830.000 ₫. Tổng thể chỉ +0,8%, nhưng từng lô có thể lệch nhiều, nên cần xem bảng dưới.

| Nguyên nhân | Cách tính | Đọc từ | Thường do |
|---|---|---|---|
| **Giá vật tư** | (giá thực tế − giá chuẩn) × lượng đã dùng | Giá xuất kho của vật tư trên bút toán Sản xuất. ERPNext tính giá này từ các lần nhận hàng | Nhà cung cấp tăng giá, mua gấp nơi đắt, được giá theo bậc |
| **Lượng vật tư** | (lượng đã dùng − lượng chuẩn của số đã bắt đầu) × giá chuẩn | Dòng vật tư của bút toán | Dùng dư, làm rơi vỡ, định mức chưa đúng |
| **Hao hụt** | số sản phẩm hỏng × giá thành chuẩn một sản phẩm | Số lượng Lỗ | Hỏng ở kiểm tra điện |
| **Giờ công và giờ máy** | chi phí công đoạn thật − chuẩn của số đã bắt đầu | Thẻ công việc | Làm chậm hoặc nhanh hơn định mức |
| **Tăng ca và chi phí thêm** | các dòng chi phí thêm, không phải công đoạn | Chi phí bổ sung của bút toán | Tăng ca khi xử lý sự cố |

### Bảng Giá thành từng lô

![Giá thành từng lô](images/huong-dan/37-gia-thanh-lo.png)

| Số | Cột | Cách đọc |
|---|---|---|
| 1 | **Lô** | Lô vượt chuẩn từ 5% nằm trên cùng |
| 2 | **Số lượng** | Số đèn **đạt** đã nhập kho. Lô chưa làm thì là số kế hoạch |
| 3 | **Chuẩn mỗi sản phẩm** | |
| 4 | **Chi phí mỗi sản phẩm** | Tổng chi phí chia số đèn đạt |
| 5 | **Chênh lệch** | ✕ khi từ +5% |
| 6 | **Nguyên nhân chính** | Nguyên nhân lớn nhất trong năm nguyên nhân. Dòng nhỏ "hao hụt … đơn vị". Nhãn "Tăng ca … chưa được ghi" khi đã áp dụng tăng ca mà bút toán chưa có |
| 7 | **Nguồn số liệu** | **Thực tế**: lô đã xong, kể cả khi có hàng hỏng. **Thực tế đến nay**: lô đang làm dở, mới nhập kho một phần. **Dự kiến**: chưa làm |
| 8 | **Chi tiết** | Mở hộp chi tiết của lô |

### Chi tiết giá thành một lô

![Chi tiết giá thành](images/huong-dan/38-gia-thanh-chi-tiet.png)

| Số | Phần | Cách đọc, lô `W10-LED-DOWNLIGHT-9W` |
|---|---|---|
| 1 | **Chuẩn** | 28.287.000 ₫ = 105 đèn đạt × 269.400 ₫ |
| 2 | **Thực tế** | 30.667.343 ₫ |
| 3 | **Chênh lệch** | 2.380.343 ₫, 8,4% |
| 4 | **Nguyên nhân** | Giá vật tư 830.223 · Lượng 0 · Hao hụt 808.200 · Giờ 241.920 · Tăng ca 500.000. Cộng lại đúng 2.380.343 |
| 5 | **Nguyên vật liệu** | Vật tư lệch nhiều nhất nằm trên |
| 6 | **Lượng chuẩn** | Cho 105 đèn đạt |
| 7 | **Số lượng** | Đã dùng cho cả 108 đèn bắt đầu làm |
| 8 | **Giá chuẩn** | Vỏ nhôm 42.000 ₫ |
| 9 | **Đơn giá** | Vỏ nhôm thật 48.085 ₫ |
| 10 | **Do giá** | (48.085 − 42.000) × 108 = 657.180 ₫ |
| 11 | **Do lượng dùng** | 0, vì dùng đúng định mức cho 108 đèn |
| 12 | Ghi chú hao hụt | 3 đèn hỏng. Vật tư và giờ của 3 đèn này đã nằm trong **Hao hụt**, nên cột 11 không tính lần nữa |
| 13 | **Mở Lệnh sản xuất …** | Sang chứng từ gốc |

**Vì sao cột 6 là 105 mà cột 7 là 108, nhưng cột 11 vẫn bằng 0?** Vì 3 đèn hỏng cũng đã dùng vật tư. Phần đó tính vào **Hao hụt** (3 × 269.400 = 808.200 ₫) để không đếm trùng.

## 14. Theo một lô từ đầu đến cuối

Phần này đi theo lô **`W10-LED-DOWNLIGHT-9W`** của **Quý 4/2026** qua mọi chứng từ. Dùng nó để hiểu các con số nối với nhau thế nào, hoặc làm ví dụ xuyên suốt trong báo cáo.

![Thời gian của lô](so-do/SD-31_thoi_gian_mot_lo.png)

### Bước 1 và 2: vì sao là 108 đèn

| Tuần bán 10 | T5 03/12 | T6 04/12 | T7 05/12 | CN 06/12 | T2 07/12 | T3 08/12 | T4 09/12 | Tổng |
|---|---|---|---|---|---|---|---|---|
| Dự báo | 19,12 | 20,00 | 9,34 | 2,07 | 22,23 | 18,04 | 17,04 | **107,84** |

Tổng 107,84 làm tròn lên thành lô **108 đèn**. Cả kỳ, sản phẩm này dự kiến bán 1.166, tồn đầu 60 (người dùng nhập), tồn an toàn 42, nên cần sản xuất 1.148.

Lô phải xong và kiểm tra xong trước 03/12. Kiểm tra cuối mất 2 ngày, nên ngày làm cuối là 30/11. Xưởng làm 18 đèn mỗi ngày trong sáu ngày làm việc, từ 24/11 đến 30/11, nghỉ Chủ nhật 29/11.

### Bước 3: vật tư

Nhu cầu cả tháng 11 gộp vào một đợt giao, phải có trong kho trước **01/11/2026**. Bốn nhà cung cấp, bốn Đơn mua hàng, bốn Biên nhận mua hàng, đều đúng hẹn:

| Ngày đặt | Đơn mua hàng | Nhà cung cấp | Vật tư và số lượng cho cả đợt | Biên nhận 01/11 |
|---|---|---|---|---|
| 18/10 | `PUR-ORD-2026-00011` | Binh Duong, giao 14 ngày | Tản nhiệt 1.000 (mua lên bậc 1.000 để giảm 5%), vỏ nhôm 900, hộp giấy 900 | `MAT-PRE-2026-00020` |
| 23/10 | `PUR-ORD-2026-00012` | Viet LED, giao 9 ngày | Chip LED 3030 5.000 (bậc giảm 5%), IC nguồn 900, mạch nhôm 900, đầu nối 1.800 | `MAT-PRE-2026-00021` |
| 25/10 | `PUR-ORD-2026-00013` | Saigon, giao 7 ngày | Tấm tán quang 900, dây silicone 1.900, keo tản nhiệt 900 | `MAT-PRE-2026-00022` |
| 28/10 | `PUR-ORD-2026-00014` | Hanoi, giao 4 ngày | Mạch nguồn 900, chip LED 5050 500 | `MAT-PRE-2026-00023` |

Trong tình huống demo, Binh Duong tăng giá nhôm 18% so với giá của kế hoạch: vỏ nhôm từ 40.750 lên 48.085 ₫, tản nhiệt từ 35.387,5 lên 41.757 ₫.

### Sản xuất

| Chứng từ | Nội dung |
|---|---|
| `MFG-WO-2026-00032` | Lệnh sản xuất 108 đèn, kèm 500.000 ₫ tăng ca |
| `PO-JOB00156` Driver Assembly | 1.123,2 phút, 898.560 ₫ |
| `PO-JOB00157` LED Module Assembly | 1.123,2 phút, 898.560 ₫ |
| `PO-JOB00158` Final Assembly | 2.134,08 phút, 2.134.080 ₫ |
| `PO-JOB00159` Electrical Testing | 1.572,48 phút, 1.886.976 ₫. Phát hiện **3 đèn hỏng**, còn 105 đèn đạt |
| `PO-JOB00160` Packaging | 673,92 phút, 471.744 ₫ |
| `MAT-STE-2026-00032`, 30/11/2026 | Trừ vật tư 23.877.423 ₫; cộng công đoạn 6.289.920 ₫ và tăng ca 500.000 ₫; nhập 105 đèn trị giá **30.667.343 ₫** |

### Bước 5: lô này đắt hơn chuẩn vì đâu

| | Phép tính | Số tiền |
|---|---|---|
| Chuẩn | 105 × 269.400 (213.400 vật tư + 56.000 công đoạn) | 28.287.000 ₫ |
| Giá vật tư | Vỏ nhôm +657.180, tản nhiệt +405.783, các vật tư khác −232.740 | +830.223 ₫ |
| Lượng vật tư | Dùng đúng định mức của 108 đèn | 0 ₫ |
| Hao hụt | 3 × 269.400 | +808.200 ₫ |
| Giờ công và giờ máy | 6.289.920 − 108 × 56.000 | +241.920 ₫ |
| Tăng ca | Trên Lệnh sản xuất | +500.000 ₫ |
| **Thực tế** | | **30.667.343 ₫** (+8,4%) |

**Kết luận rút ra từ lô:** giá nhôm và hàng hỏng ở khâu kiểm tra điện là hai nguyên nhân lớn nhất. Đó là loại câu trả lời mà bước 5 nhắm tới.

> Tình huống này do dữ liệu demo cố ý tạo ra ([danh sách](DU_LIEU_DEMO.md#5-những-gì-đã-diễn-ra-trước-ngày-demo)). Kết quả cần nêu trong báo cáo là hệ thống **tìm lại được** các nguyên nhân đó, không phải xưởng thật có vấn đề này.

## 15. Sửa, hủy, đóng kế hoạch

### Chứng từ kế hoạch

Bấm **⋯ → Mở chứng từ kế hoạch**. Đây là nơi lưu mọi thứ của kế hoạch; ngày thường không cần mở.

![Chứng từ kế hoạch](images/huong-dan/39-chung-tu-ke-hoach.png)

| Số | Phần | Ý nghĩa |
|---|---|---|
| 1 | **Mở bảng kế hoạch** | Quay lại trang chính |
| 2 | **Thiết lập** | Các quy tắc của kế hoạch, xem dưới |
| 3 | **Chi tiết** | Toàn bộ dòng: các lô, vật tư, kế hoạch từng ngày |
| 4 | **Đã đóng** | Đánh dấu khi hết kỳ. Sau đó kế hoạch chỉ xem được |
| 5 | **Kết quả** | Các tổng đã tính, chỉ đọc: dự kiến bán, cần sản xuất, lịch sử bán đến ngày, tổng tiền mua, chi phí sản xuất chuẩn, thời điểm tính, số đơn vị làm sớm vì giờ máy, giờ máy còn thiếu |

Nút **Gửi** ở đây có tác dụng như **Duyệt kế hoạch**.

### Thiết lập

![Thiết lập](images/huong-dan/40-thiet-lap.png)

| Ô | Mặc định | Đổi thì ảnh hưởng |
|---|---|---|
| **Cách tính tồn an toàn**, **Mức phục vụ**, **Tồn an toàn (số ngày bán)** | Mức phục vụ, 95%, 3 ngày | Tồn an toàn và sản lượng |
| **Kiểm tra cuối (ngày)** | 2 | Lô phải xong sớm hơn tuần bán bao nhiêu ngày |
| **Kiểm tra đầu vào (ngày)** | 2 | Vật tư phải về sớm hơn ngày sản xuất bao nhiêu ngày |
| **Phụ trội tăng ca** | 50% | Chi phí tăng ca ở bước 4, và mức làm sớm khi san tải |
| **Chi phí lưu kho mỗi năm** | 20% | Làm sớm bao nhiêu, có mua lên bậc giá không |
| **Chu kỳ giao hàng** | Hàng tháng | Gộp nhu cầu vật tư theo tháng hay theo tuần |
| **Tỷ lệ đúng hẹn tối thiểu** | 90% | Nhà cung cấp nào được coi là đáng tin |
| **Kho** | Ba kho của bản demo | Nơi trừ và nhập hàng |

Cách đổi: chỉ ở kế hoạch nháp. Sửa ô → **Lưu** → **Mở bảng kế hoạch** → **Tính lại**. Các mặc định này là giả định của nhóm, xem mục 6 của [CO_SO_LY_THUYET.md](CO_SO_LY_THUYET.md).

### Xem lịch sử thay đổi

Cuối chứng từ kế hoạch có phần **Hoạt động**: ai sửa tồn đầu kỳ, ai đổi nhà cung cấp, từ gì sang gì, lý do. Các thay đổi khác nằm trong lịch sử phiên bản ngay bên dưới.

![Lịch sử thay đổi](images/24-timeline.png)

### Xóa kế hoạch nháp

Mở chứng từ kế hoạch, bấm **⋯ → Xóa**, rồi xác nhận.

### Hủy và lập bản sửa đổi

Dùng khi kế hoạch **đã duyệt** nhưng sai nhiều.

1. Hủy các Đơn mua hàng và Lệnh sản xuất **đã gửi** của kế hoạch. Nếu còn, hệ thống báo "Hãy hủy … đã gửi trước". Đơn **còn nháp** thì không cần làm gì.
2. Quản lý mở chứng từ kế hoạch, bấm **Hủy**. Nếu kế hoạch còn đơn nháp, hệ thống hỏi "… Đơn mua hàng nháp và … Lệnh sản xuất nháp của kế hoạch này sẽ bị xóa. Tiếp tục?".
   Chọn **Có** thì các đơn đó bị xóa cùng lúc và kế hoạch thành **Đã hủy**; bản sửa đổi sẽ tạo đơn mới. Chọn **Không** thì không có gì thay đổi.
3. Bấm **Sửa đổi** để có một bản nháp mới, giữ các thiết lập cũ nhưng chưa có kết quả. Lưu, rồi bấm **Tính lại** và duyệt như bình thường.

Đơn đã hủy của một kế hoạch đã hủy thì không **Sửa đổi** được nữa. Hãy tạo đơn từ bản kế hoạch sửa đổi.

Thay đổi nhỏ thì không cần hủy: sửa thẳng số lượng trên Lệnh sản xuất nháp, hoặc sửa Đơn mua hàng nháp.

### Đóng kế hoạch khi hết kỳ

Quản lý mở chứng từ kế hoạch, đánh dấu **Đã đóng**, bấm **Cập nhật**. Kế hoạch không còn giữ vật tư và giờ máy, nên kế hoạch sau không bị tính trùng.

Kế hoạch đã đóng **chỉ xem được**: bước 1 đến 5 vẫn mở được, nhưng không tạo đơn, không ghi hay gỡ sự cố. Đóng nhầm thì bỏ dấu **Đã đóng** rồi **Cập nhật**;
hệ thống từ chối nếu trong lúc đó đã duyệt một kế hoạch khác cho cùng những ngày này.

Sau khi đóng, kế hoạch lập sau đó không lấy tồn cuối dự kiến của kế hoạch này nữa mà lấy **tồn kho hiện có**. Vì vậy chỉ đóng khi sổ kho đã đúng với thực tế.

## 16. Thông báo thường gặp

### Trên Bảng kế hoạch

| Thông báo | Vì sao | Cách xử lý |
|---|---|---|
| Kế hoạch chưa có kết quả. Hãy chọn Tính lại. | Bản sửa đổi hoặc kế hoạch tạo từ danh sách chưa được tính | Bấm **Tính lại** |
| PPC-WLS cần 621 ngày lịch sử. Hãy dùng Seasonal Naive. | Lịch sử bán quá ngắn | Đổi **Phương pháp dự báo** |
| Không sản phẩm nào vừa có Đơn bán hàng trong năm qua vừa có định mức mặc định. | Thiếu dữ liệu gốc | Kiểm tra Đơn bán hàng và Định mức (BOM) |
| Kỳ bán phải bắt đầu sau ngày lập kế hoạch. | Ngày bán không hợp lệ | Sửa **Bán từ ngày** |
| Kế hoạch … đã được duyệt cho các ngày này. Hãy đóng hoặc hủy kế hoạch đó trước. | Hai kế hoạch đã duyệt trùng kỳ | Đóng hoặc hủy kế hoạch cũ |
| Chưa có nhà cung cấp cho: … | Vật tư không có báo giá còn hiệu lực. Bảng So sánh ghi "Chưa nhà cung cấp nào có giá còn hiệu lực cho vật tư này." | Thêm **Bảng giá** có nhà cung cấp, rồi **Tính lại** |
| Dữ liệu đã đổi sau lần tính lúc …: … lô và … dòng vật tư nay khác. Hãy bấm Tính lại, xem lại số liệu, rồi duyệt. | Tồn kho, giá, đơn mua hoặc kế hoạch kỳ trước đã đổi sau lần tính | Bấm **Tính lại**, xem lại, rồi duyệt |
| Kế hoạch đã đóng. Chỉ xem được. | Kế hoạch có dấu **Đã đóng** | Đóng nhầm thì bỏ dấu, xem [mục 15](#đóng-kế-hoạch-khi-hết-kỳ) |
| Kế hoạch … đã có … thay cho …. Hãy xóa … trước, hoặc giữ nó và không sửa đổi …. | Sửa đổi một đơn đã hủy, trong khi đơn thay thế đã được tạo từ kế hoạch | Giữ một trong hai đơn |
| Kế hoạch … đã hủy nên không sửa đổi được …. Hãy tạo đơn từ bản kế hoạch sửa đổi. | Đơn thuộc kế hoạch đã hủy | Tạo đơn từ bản kế hoạch sửa đổi |
| Kế hoạch đã duyệt không thay đổi. Hãy hủy và lập bản sửa đổi. | Sửa kế hoạch đã duyệt | Xem [mục 15](#hủy-và-lập-bản-sửa-đổi) |
| Hãy tải lại trang. Kế hoạch đã được tính lại. | Người khác vừa tính lại trong lúc bạn đang xem | Tải lại trang |
| Người khác vừa đổi kế hoạch này hoặc vừa tạo đơn cho nó. Hãy tải lại trang. | Hai người cùng tạo đơn | Tải lại trang, đơn đã có sẵn |
| Quản lý sản xuất là người áp dụng phương án. | Bạn không phải quản lý | Báo quản lý |
| Có thể áp dụng phương án sau khi kế hoạch được duyệt. | Kế hoạch còn nháp | Duyệt trước |
| Hãy chọn máy bị dừng. | Sự cố hỏng máy, bảo trì phải có máy | Chọn **Máy** |
| Tăng ca … được áp dụng sau khi Lệnh sản xuất đã gửi. Hãy ghi khoản này vào Chi phí thêm (Additional Costs) của phiếu sản xuất. | Giá thành đang thiếu tiền tăng ca | Thêm dòng ở **Chi phí bổ sung** của bút toán |

Các câu "Đang tải kế hoạch…", "Đang tính kế hoạch…", "Đang duyệt…", "Đang lưu…", "Đang tính…", "Đang mô phỏng…", "Đang dự báo phần còn lại của kỳ…", "Đang đọc Lệnh sản xuất và giờ máy…", "Đang đọc chi phí…",
"Đang tạo Đơn mua hàng…", "Đang tạo Lệnh sản xuất…" nghĩa là hệ thống đang chạy; hãy đợi. Câu màu xanh ở góc màn hình như "Đã duyệt kế hoạch.", "Kế hoạch đã được tính lại.", "Đã đổi nhà cung cấp.",
"Đã áp dụng phương án." báo đã xong. Nếu chưa có kế hoạch nào, trang hiện "Lập kế hoạch cho quý tới" với nút **Kế hoạch mới**.

### Trên chứng từ ERPNext

| Hiện tượng | Vì sao | Cách xử lý |
|---|---|---|
| "Ngày đăng … không thể trước ngày Đơn mua hàng" | Đơn có ngày đặt trong tương lai, nhưng nhận hàng hôm nay | Chọn đơn đã đến ngày đặt, hoặc sửa **Ngày** của đơn trước khi gửi |
| Không gửi được bút toán vì thiếu tồn kho | Vật tư chưa về | Ghi Biên nhận mua hàng trước |
| "Không được phép đối với Cài đặt tồn kho" khi bấm Hoàn thành | Tài khoản demo không đọc được trang cài đặt kho | Bấm **X**, làm tiếp |
| Danh sách nhân viên trống khi bấm **Bắt đầu công việc** | Bản demo được dựng trước ngày 25/12/2026, chưa có nhân viên | Nạp lại dữ liệu bằng lệnh `today` ở [CAI_DAT.md](CAI_DAT.md), hoặc nhập giờ theo cách 2 |
| Không thấy nút **Gửi** | Chưa lưu, hoặc không có quyền | Bấm **Lưu** trước; xem [mục 2](#2-ai-làm-gì) |
| Mở **Bảng giá** bị từ chối | Tài khoản demo không có quyền xem | Xem giá ở nút **So sánh**, hoặc dùng tài khoản quản trị |

## 17. Tra tên gọi và thuật ngữ

### Tên trên màn hình và tên gốc của ERPNext

| Trên màn hình | Tên gốc | Trên màn hình | Tên gốc |
|---|---|---|---|
| Đơn mua hàng | Purchase Order | Gửi | Submit |
| Biên nhận mua hàng, phiếu nhập kho | Purchase Receipt | Hủy | Cancel |
| Lệnh sản xuất | Work Order | Sửa đổi | Amend |
| Thẻ công việc | Job Card | Loại bỏ | Discard |
| Bút toán tồn kho | Stock Entry | Kết nối | Connections |
| Định mức (BOM) | Bill of Materials | Chi phí bổ sung | Additional Costs |
| Máy | Workstation | Số lượng Lỗ | Process Loss Qty |
| Bảng giá | Item Price | Quy tắc định giá | Pricing Rule |
| Danh sách ngày nghỉ | Holiday List | Hoàn thành | Finish |

| Trạng thái | Tên gốc | Ở chứng từ | Nghĩa |
|---|---|---|---|
| Nháp | Draft | Mọi chứng từ | Chưa có hiệu lực |
| Nhận và thanh toán | To Receive and Bill | Đơn mua hàng | Đã gửi, chờ hàng về |
| Cần thanh toán | To Bill | Đơn mua hàng, biên nhận | Đã nhận đủ hàng |
| Chưa bắt đầu | Not Started | Lệnh sản xuất | Đã gửi, chưa làm |
| Đang xử lý | In Process | Lệnh sản xuất | Đang làm |
| Đã hoàn thành | Completed | Lệnh sản xuất, thẻ công việc | Xong |
| Mở, Đang thực hiện | Open, Work In Progress | Thẻ công việc | Chưa làm, đang làm |

### Câu ghi chú trên từng trang

Các câu chữ xám trên Bảng kế hoạch, viết lại nguyên văn; dấu … là chỗ trang điền số hoặc tên. Cảnh báo và thông báo lỗi nằm ở [mục 5](#cần-chú-ý) và [mục 16](#16-thông-báo-thường-gặp).

| Trang | Câu trên màn hình | Nghĩa |
|---|---|---|
| Khi chưa có kế hoạch | Kế hoạch cho biết mỗi ngày bán bao nhiêu, cần sản xuất gì, mua gì của ai và mỗi lô tốn bao nhiêu. | Giới thiệu, nằm dưới dòng "Lập kế hoạch cho quý tới". Tên trang lúc này là **Kế hoạch sản xuất LED** |
| Tổng quan | Vật tư về và được kiểm tra trước khi sản xuất. Mỗi lô làm xong và kiểm tra xong trước tuần bán. | Cách đọc bốn thanh mốc thời gian: mua, nhận, làm, bán |
| Dự báo bán | Số ngày trung bình giữa hai đơn (ADI) …, độ biến động của cỡ đơn (CV²) …, tính trên 365 ngày gần nhất. Ngưỡng 1,32 và 0,49 (Syntetos, Boylan và Croston). | Hai số dùng để xếp kiểu nhu cầu, và nguồn của hai ngưỡng |
| Dự báo bán | Không thể dự báo từng ngày cho sản phẩm này. Hãy lập kế hoạch theo tổng tuần và tổng kỳ bên dưới. | Sản phẩm gián đoạn hoặc thất thường. Bảng từng ngày được ẩn |
| Dự báo bán | Lịch sử lấy từ Đơn bán hàng đến …. Phương pháp dự báo: …. | Ngày cuối cùng của dữ liệu được dùng, và phương pháp đã chọn khi lập |
| Dự báo bán | Biểu đồ bỏ qua các ngày nằm giữa đơn cuối và đầu kỳ bán. | Hai đường nằm sát nhau trên hình nhưng thật ra cách nhau một khoảng ngày |
| Dự báo bán | Trong 84 ngày gần nhất đã biết, … sát thực tế hơn với nhu cầu 14 ngày tới, là phần mà quyết định đặt hàng dùng đến. | Phương pháp nào có sai số thấp hơn. Dấu ✓ khi đó cũng là phương pháp kế hoạch đang dùng |
| Dự báo bán, kế hoạch tính bằng bản cũ | Trong 84 ngày gần nhất đã biết, … sát thực tế hơn với sản phẩm này. | Như trên, nhưng so theo từng ngày |
| Dự báo bán, kế hoạch tính bằng bản cũ | … theo ngày; …% theo tuần, 84 ngày gần nhất đã biết. Hoặc: WAPE trên 84 ngày gần nhất đã biết | Ô sai số khi chưa có số đo 14 ngày: số lớn là sai số từng ngày |
| Dự báo bán, Kỳ này đến nay | Đơn đã nhận từ đầu kỳ so với dự báo, và dự báo mới cho phần còn lại. Kế hoạch đã duyệt không thay đổi. | Bảng này chỉ để theo dõi, không tự sửa kế hoạch |
| Dự báo bán, Kỳ này đến nay | Ngày … trên …, đơn tính đến …. Tồn cuối = tồn đầu + đã làm + còn làm − đã đặt − dự báo mới cho phần còn lại. | Kỳ đã qua bao nhiêu ngày, và cách tính cột tồn cuối kỳ. "Đã đặt" là khách đã đặt |
| Dự báo bán, Kỳ này đến nay | Làm thêm …, Làm bớt … | Số nên thêm hoặc bớt ở các lô chưa bắt đầu để tồn cuối kỳ về gần tồn an toàn |
| Dự báo bán, Kỳ này đến nay | Sửa số lượng của Lệnh sản xuất nháp trong ERPNext, hoặc nhập tồn cuối dự kiến làm tồn đầu kỳ của kế hoạch sau. | Hai cách làm theo gợi ý ở cột cuối |
| Sản lượng | Dự kiến bán cộng tồn an toàn, trừ tồn đầu kỳ. | Công thức của ô **Cần sản xuất** |
| Sản lượng | Tồn an toàn cho mức phục vụ …%: lấy nhu cầu 14 ngày trừ dự báo của nó tại … thời điểm dự báo trước đây. Phân vị …% của sản phẩm này là …; của nhóm (…) là …. | Hai số lệch dùng để tính tồn an toàn: của riêng sản phẩm và của nhóm. Trong ngoặc là "… sản phẩm có kiểu nhu cầu …", hoặc "chỉ sản phẩm này có kiểu nhu cầu …" khi nhóm có một sản phẩm |
| Sản lượng | Tồn an toàn = max(0; … × … + … × …) = …, làm tròn lên. Trọng số … = 12 / (12 + 24) theo công thức (5) của bài báo PPC-WLS. | Trộn hai số trên: 1/3 của sản phẩm, 2/3 của nhóm |
| Sản lượng, kế hoạch tính bằng bản cũ | Tồn an toàn cho mức phục vụ …%: z … × … (sai số của nhu cầu … ngày, đo trên 84 ngày gần nhất đã biết) = …. | Cách tính trước đây: hệ số z nhân độ lệch chuẩn của sai số |
| Sản lượng, hộp Sửa tồn đầu kỳ | Được lưu trong dòng thời gian của kế hoạch, ví dụ: kết quả kiểm kê. | Lý do bạn ghi sẽ nằm ở phần **Hoạt động** cuối chứng từ kế hoạch |
| Sản lượng, hộp Tồn an toàn của mọi sản phẩm | Xác suất lượng tồn đủ cho nhu cầu của 14 ngày tới. Thường dùng 95%. | Ý nghĩa của ô **Mức phục vụ** |
| Sản lượng, Sản xuất mỗi ngày | Chỉ tính ngày làm việc, đến ngày sản xuất cuối cùng. | Chủ nhật và ngày nghỉ không có cột |
| Sản lượng, Lô sản xuất | Mỗi sản phẩm một lô cho mỗi tuần bán. Ngày nào máy quá tải thì một phần lô được làm vào các ngày làm việc trước đó, chừng nào chi phí giữ hàng (…%/năm) còn thấp hơn chi phí tăng ca (thêm …% mỗi giờ). | Quy tắc chia lô và quy tắc làm sớm |
| Vật tư, ô Đã đặt mua | các Đơn mua hàng đã gửi | Ô này đếm riêng đơn đã gửi, chưa kể đơn nháp |
| Vật tư | Chọn nơi có tổng tiền thấp nhất trong các nhà cung cấp giao kịp và có tỷ lệ đúng hẹn từ …% trở lên. | Quy tắc chọn nhà cung cấp |
| Vật tư | Cho cả kỳ. Số lượng đặt làm tròn theo quy cách đóng gói. | Vì sao đặt mua nhiều hơn số cần |
| Vật tư | Mỗi dòng là một đợt giao. Vật tư về trước ngày sản xuất … ngày để kiểm tra. | Vì sao ngày cần vật tư sớm hơn ngày sản xuất |
| Vật tư | Không cần mua gì. | Tồn kho đủ cho mọi lô |
| Vật tư, hộp So sánh | Tỷ lệ đúng hạn gộp số nhập trên hồ sơ nhà cung cấp (tính như 10 lần giao hàng) với các phiếu nhập kho của 365 ngày gần nhất. Chỉ mua lên bậc giá khi tiền hàng cộng chi phí giữ phần mua thêm (…%/năm) vẫn thấp hơn. | Nguồn của tỷ lệ đúng hẹn, và khi nào mua thêm để được giá tốt |
| Điều hành | Nhập một sự cố để so sánh bốn phương án. Chưa có gì được lưu cho đến khi bạn áp dụng. | Có thể thử thoải mái |
| Điều hành | Tối đa một nửa ngày làm việc bình thường và 40 giờ mỗi tháng trên mỗi máy (Bộ luật Lao động 2019, Điều 107). | Giới hạn của hai ô tăng ca |
| Điều hành | Các ngày nên bắt đầu dừng … trong … ngày | Tiêu đề bảng năm ngày bảo trì, kèm tên máy và số ngày dừng |
| Điều hành | Đã điền ngày vào biểu mẫu. Tiếp theo hãy so sánh phương án. | Hiện sau khi bấm **Dùng ngày này** |
| Điều hành | Khuyên dùng theo thứ tự: ít lô lỡ tuần bán nhất, trễ ngắn nhất, chi phí thấp nhất. | Cách chọn thẻ ✓ **Khuyên dùng** |
| Điều hành, hỏi khi bấm Áp dụng | Ghi sự cố này với phương án “…”? Ngày xong dự kiến và Lệnh sản xuất nháp sẽ được cập nhật. | Từ đây mới có thay đổi thật |
| Điều hành, hỏi khi bấm Gỡ | Gỡ sự cố này? Ngày xong dự kiến của các lô sẽ được tính lại. | Sự cố không còn được tính |
| Điều hành | Tỷ lệ giờ làm việc thường đã dùng cho mọi kế hoạch đã duyệt. 100% là không còn giờ trống. | Bảng tải máy gộp mọi kế hoạch đã duyệt, không riêng kế hoạch đang xem |
| Giá thành | các lô còn lại hiển thị chi phí dự kiến | Lô chưa có chi phí thật thì cột giá là số dự kiến |
| Giá thành | Giá chuẩn được chốt khi tính kế hoạch. Chi phí thực tế lấy từ Lệnh sản xuất, Thẻ công việc và phiếu kho. | Nguồn của hai cột đem so sánh |
| Giá thành, hộp Chi tiết | … đơn vị bị hao hụt trong sản xuất. Vật tư và thời gian của chúng là nguyên nhân “Hao hụt”; các nguyên nhân khác so với chuẩn của cả … đơn vị đã đưa vào sản xuất. | Lô có đèn hỏng: tiền của đèn hỏng tách riêng, không lẫn vào các nguyên nhân khác |

"Dưới 20 ngày có đơn trong năm qua: quá ít để kết luận." là lời giải thích của kiểu nhu cầu **Chưa rõ**.

### Thuật ngữ

| Thuật ngữ | Nghĩa |
|---|---|
| **Kỳ bán** | Khoảng ngày mà kế hoạch phục vụ, thường là một quý |
| **Tuần bán** | Bảy ngày liên tiếp đếm từ ngày đầu kỳ bán |
| **Lô** | Số đèn của một sản phẩm cho một tuần bán; mỗi lô một Lệnh sản xuất |
| **Đợt giao** | Một lần nhà cung cấp giao một vật tư |
| **PPC-WLS** | Phương pháp dự báo chính, theo bài báo của nhóm: dự báo ở bốn mức thời gian rồi điều hòa cho khớp |
| **Seasonal Naive** | Mốc so sánh: lấy số bán của cùng thứ trong tuần gần nhất |
| **WAPE** | Sai số tương đối: tổng số lệch chia tổng số thật |
| **ADI**, **CV²** | Số ngày trung bình giữa hai đơn; độ biến động của cỡ đơn |
| **Mức phục vụ** | Xác suất tồn an toàn đủ bù phần bán vượt dự báo |
| **Tồn an toàn** | Hàng dự phòng. Thành phẩm tính theo sai số dự báo; vật tư theo số ghi trên hồ sơ |
| **San tải** | Chuyển một phần việc sang ngày trước đó khi máy đã kín |
| **Bung định mức** | Tính từ số đèn ra số vật tư qua các cấp của định mức |
| **Giá thành chuẩn** | Chi phí nên tốn cho một sản phẩm, theo định mức và giá chuẩn |

## 18. Trình bày trước hội đồng

[KICH_BAN_DEMO.md](KICH_BAN_DEMO.md) có danh sách chuẩn bị, các bước theo phút, lời nói gợi ý, câu hỏi thường gặp và phương án dự phòng. Khi được hỏi "số này ở đâu ra", dùng sơ đồ
[SD-28 Nguồn của các con số](SO_DO.md#sd-28-nguồn-của-các-con-số).

Sau khi bấm thử, trả dữ liệu về ban đầu bằng `docker compose exec app demo restore demo`. Nếu mở bản demo sau vài tuần, dựng lại dữ liệu theo ngày hiện tại bằng
`docker compose exec app demo today`, nếu không các lô sẽ bị tính là trễ. Trên Bench, dùng `python scripts/demo_site.py` thay cho `docker compose exec app demo`.

## 19. Điều cần biết

- Hệ thống không theo dõi giao hàng nên tồn thành phẩm trong kỳ là số dự kiến. Hãy nhập tồn đầu kỳ khi có số thật.
- Kỳ bán càng xa ngày lập thì dự báo càng kém chắc chắn.
- Với sản phẩm thất thường như Industrial Custom, PPC-WLS dự báo cao hơn thực tế nhiều (Quý 4/2026: dự báo đến ngày 24/12 là 648, thực tế mới đặt 151).
  Ở Quý 2/2027, tồn an toàn của loại này bằng 0 vì cả 12 lần đo, dự báo đều cao hơn thực tế; 12 lần đo là ít để ước lượng phân vị cao.
  Nên cân nhắc làm theo đơn cho loại hàng này.
- Chi phí giữ hàng 20%, mức phục vụ 95%, ngưỡng đúng hẹn 90% và các số mặc định khác là giả định của nhóm. Xem mục 6 của
  [CO_SO_LY_THUYET.md](CO_SO_LY_THUYET.md).
- San tải và chọn nhà cung cấp là quy tắc, không phải lời giải tối ưu toàn cục.
- San tải chỉ dùng máy ghi trong định mức. Máy cùng loại được dùng ở bước 4, không dùng khi lập lô.
- Lượng đặt tối thiểu áp dụng cho từng lần giao. Khi san tải chia nhu cầu một vật tư ra hai tháng, mỗi tháng có thể phải mua đủ lượng tối thiểu.
- ERPNext không cho sửa chi phí tăng ca trên Lệnh sản xuất đã gửi. Nếu áp dụng tăng ca sau khi gửi, hãy ghi khoản này vào **Chi phí bổ sung** của bút toán hoàn thành,
  nếu không giá thành thực tế sẽ thiếu phần tăng ca.
- Đánh dấu **Đã đóng** trên chứng từ kế hoạch khi kết thúc kỳ để kế hoạch không còn giữ vật tư và giờ máy.

## 20. Tiến độ dự án

| Phần | Nội dung | Trạng thái |
|---|---|---|
| Feature 010 | Năm bước: dự báo, sản lượng, vật tư và nhà cung cấp, điều hành sản xuất, giá thành lô | Xong, chờ chủ dự án nghiệm thu |
| Feature 011 | Tồn an toàn theo mức phục vụ; san tải theo giờ máy và định mức song song; tồn an toàn vật tư, lượng đặt tối thiểu, giá theo bậc, đúng hẹn đo được; nhu cầu thất thường và lịch lễ Tết; so kỳ đang chạy với đơn đã nhận; hao hụt và chi phí thêm trong giá thành; ghi lý do sửa tay | Xong, chờ chủ dự án nghiệm thu |
| Feature 012 | Cơ sở lý thuyết: đối chiếu mọi quy tắc với bài báo PPC-WLS và các nguồn Q1, Q2, CORE A*, A, B ([CO_SO_LY_THUYET.md](CO_SO_LY_THUYET.md)). Sửa theo nguồn: tồn an toàn theo công thức (5), sai số 14 ngày, kiểu nhu cầu cần 20 ngày có đơn, san tải theo chi phí giữ hàng và tăng ca, mua lên bậc có chi phí giữ hàng, tỷ lệ đúng hẹn học dần, tăng ca trong giới hạn luật. Sửa lỗi: giờ thiếu đếm trùng, giá đơn mua bị chiết khấu hai lần | Xong, chờ chủ dự án nghiệm thu. Chủ dự án đã đồng ý các giả định ở mục 6 của tài liệu cơ sở lý thuyết và bỏ tiêu chí SC-006 của Feature 011 (tồn an toàn của hàng thất thường) |
| Feature 013 | Đưa lên GitHub cho cả nhóm: 11 sơ đồ BPMN, bản demo chạy bằng Docker trên máy bất kỳ, dữ liệu dùng được đến cuối năm 2027, tài liệu cài đặt, thiết kế, viết báo cáo và kịch bản demo | Xong, chờ chủ dự án nghiệm thu |
| Feature 014 | Hướng dẫn sử dụng chi tiết với 40 ảnh đánh số; [36 sơ đồ](SO_DO.md) UML, ERD, DFD và luồng chứng từ có ảnh sẵn để đưa vào báo cáo | Xong, chờ chủ dự án nghiệm thu |
| Feature 015 | Vòng đời chứng từ chặt hơn, theo một lượt kiểm tra độc lập: kế hoạch đã đóng chỉ xem, số liệu cũ phải tính lại mới duyệt được, hủy kế hoạch thì đơn nháp bị xóa theo, không có hai đơn cho một nhu cầu, vật tư của kỳ trước tính theo đơn thật | Xong, chờ chủ dự án nghiệm thu |

Chi tiết yêu cầu, kiểm thử và kết quả đo nằm trong thư mục của từng feature ở [specs/](../specs) (`spec.md`, `plan.md`, `tasks.md`, `evidence.md`).
