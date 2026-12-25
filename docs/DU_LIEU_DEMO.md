# Dữ liệu demo và các giả định

Dự án không có doanh nghiệp thật để khảo sát. Mọi số liệu trong bản demo là **giả lập**, do nhóm tự đặt dựa trên hiểu biết chung về một
xưởng lắp ráp đèn LED nhỏ ở Việt Nam. Không số nào là số thật của một công ty, nhà cung cấp hay khách hàng có thật. Tên công ty và nhà cung cấp đều là tên bịa.

Tài liệu này ghi lại **mỗi giả định và lý do**, để giảng viên và thành viên nhóm biết số nào là đặt tay, số nào là do hệ thống tính ra.

- Bộ số bán: `SYN-SO-20270101-v2`, hạt giống ngẫu nhiên `20270101`, từ 01-01-2024 đến 31-12-2027.
  Cùng hạt giống thì luôn ra cùng một bộ số. Feature 013 kéo dài bộ số từ 30-06-2027 đến 31-12-2027 để demo được trong cả năm 2027; phần trước đó giữ nguyên từng dòng.
- Nơi đặt số liệu: [master_data.json](../custom_apps/led_planning/led_planning/demo/master_data.json) (danh mục),
  [synthetic_demand.py](../custom_apps/led_planning/led_planning/demo/synthetic_demand.py) (số bán),
  [seed.py](../custom_apps/led_planning/led_planning/demo/seed.py) (mua hàng và sản xuất đã diễn ra).
- Nạp lại theo ngày hôm nay: `docker compose exec app demo today`, hoặc `python scripts/demo_site.py today` trên Bench, khoảng 1 đến 2 phút.

## 1. Công ty và lịch làm việc

| Giả định | Giá trị | Lý do |
|---|---|---|
| Công ty | LED Manufacturing Demo, tiền VND | Một xưởng lắp ráp, mua linh kiện, không tự làm chip |
| Giờ làm | 08:00–12:00 và 13:00–17:00, 8 giờ mỗi ngày | Một ca hành chính, phổ biến ở xưởng nhỏ |
| Ngày nghỉ tuần | Chủ nhật | Thứ bảy vẫn làm, như nhiều nhà máy ở Việt Nam |
| Ngày lễ 2024–2028 | Tết Dương lịch, khoảng 7 ngày Tết Nguyên đán, Giỗ Tổ Hùng Vương, 30/4, 1/5, 2/9 và ngày nghỉ bù | Theo lịch nghỉ lễ thường gặp. Vài ngày nghỉ bù là ước đoán |
| Ngày mùng 1 Tết | 10-02-2024, 29-01-2025, 17-02-2026, 06-02-2027, 26-01-2028 | Theo âm lịch |

Lịch này nằm trong **Holiday List** "Lịch nhà máy" của ERPNext. Dự báo, lập lô và mô phỏng máy cùng dùng lịch này.

## 2. Sản phẩm, định mức và máy

| Sản phẩm | Giá bán | Tồn ban đầu | Cách bán |
|---|---|---|---|
| LED Downlight 9W | 390.000 ₫ | 60 | Hàng tiêu chuẩn, bán đều cho nhà phân phối và công trình nhỏ |
| LED Downlight 12W | 450.000 ₫ | 50 | Như trên, đang tăng trưởng nhanh vì thay dần loại 9W |
| LED Industrial Custom Luminaire | 890.000 ₫ | 15 | Làm theo dự án nhà xưởng, có đơn thì đơn lớn |

Mỗi sản phẩm có định mức (BOM) nhiều cấp: **module LED** và **bộ nguồn (driver)** là hai bán thành phẩm, **được làm song song** trên hai loại máy khác nhau.
Lắp ráp cuối chỉ bắt đầu khi cả hai đã có.

| Công đoạn | Máy | Đơn giá giờ máy và công | Phút mỗi sản phẩm (9W / 12W / Industrial) |
|---|---|---|---|
| Lắp module LED | LED Module Bench 1, 2 | 48.000 ₫ | 10 / 10 / 16 |
| Lắp bộ nguồn | Driver Assembly Bench 1, 2 | 48.000 ₫ | 10 / 10 / 10 |
| Lắp ráp cuối | Final Assembly Bench 1, 2 | 60.000 ₫ | 19 / 18 / 32 |
| Kiểm tra điện | Electrical Test Bench 1, 2 | 72.000 ₫ | 14 / 14 / 24 |
| Đóng gói | Packaging Bench 1, 2 | 42.000 ₫ | 6 / 6 / 10 |

Loại 12W và Industrial dùng máy số 2 ở lắp ráp cuối và kiểm tra. Vì vậy **Final Assembly Bench 2** là nút cổ chai: trong Quý 1/2027 máy này chạy
gần 100% suốt tám tuần. Đây là chủ ý, để bản demo có tình huống thiếu giờ máy thật.

Có 10 **nhân viên** tên giả lập, hai người cho mỗi công đoạn, để chọn khi bấm **Bắt đầu công việc** trên Thẻ công việc. Các thẻ đã ghi trước ngày demo không gắn tên người.
Nhân viên không ảnh hưởng đến kế hoạch hay giá thành: đơn giá giờ đã gộp cả máy và công.

## 3. Số bán (lịch sử Đơn bán hàng)

Đơn bán hàng chỉ dùng làm **lịch sử** cho dự báo. Bán hàng, giao hàng và chăm sóc khách hàng nằm ngoài phạm vi dự án.

### Đèn downlight

Số bán kỳ vọng mỗi ngày = **mức nền × mùa × thứ trong tuần × đầu tháng × Tết × ngày lễ**. Số đặt thật là một biến ngẫu nhiên
Poisson–Gamma (nhị thức âm) quanh số kỳ vọng đó. Thỉnh thoảng có một đơn lớn của nhà phân phối, gấp 2,5 lần ngày thường.

| Yếu tố | Giá trị | Lý do |
|---|---|---|
| Mức nền tháng 1/2024 | 9W: 13 cái/ngày; 12W: 7 cái/ngày | Quy mô một xưởng nhỏ |
| Tăng trưởng mỗi năm | 9W: 2%; 12W: 25% | 12W đang thay dần 9W |
| Mùa (tháng 1→12) | 1,00 · 0,90 · 0,95 · 1,00 · 1,00 · 0,95 · 0,85 · 0,90 · 1,00 · 1,10 · 1,15 · 1,20 | Xây dựng, sửa nhà chậm vào mùa mưa, dồn vào cuối năm |
| Thứ 2→CN | 1,10 · 1,05 · 1,05 · 1,05 · 1,10 · 0,70 · 0,15 | Khách doanh nghiệp ít đặt cuối tuần |
| Đầu tháng | ×1,15 cho ngày 1–5 | Nhà phân phối nhập hàng đầu tháng |
| Quanh Tết (tính từ mùng 1) | −21…−8: ×1,30; −7…−4: ×0,60; −3…+5: ×0,03; +6…+15: ×0,55; +16…+25: ×0,85 | Gom hàng trước Tết, gần như nghỉ trong Tết, khởi động chậm |
| Ngày lễ khác | ×0,05 | Văn phòng nghỉ |
| Độ nhiễu (shape Gamma) | 9W: 6; 12W: 5 | Càng nhỏ càng nhiễu |
| Đơn lớn | 9W: 2% số ngày; 12W: 3% | Nhà phân phối nhập dự trữ |

### Đèn công nghiệp làm theo dự án

Mỗi ngày làm việc có khoảng **20%** khả năng nhận một đơn dự án (cũng nhân theo mùa và Tết, tăng 5% mỗi năm). Cỡ đơn theo phân phối log-normal,
trung vị 9 cái, từ 3 đến 80 cái. Lý do: một công trình nhà xưởng cần một lô đèn cùng lúc, còn lại nhiều ngày không có đơn.

### Kết quả thu được

| Sản phẩm | 2024 | 2025 | 2026 | Ngày có đơn (2026) | Kiểu nhu cầu do hệ thống phân loại |
|---|---|---|---|---|---|
| Downlight 9W | 4.333 | 4.360 | 4.427 | 349/365 | Đều |
| Downlight 12W | 2.523 | 3.420 | 4.071 | 336/365 | Dao động |
| Industrial Custom | 1.098 | 910 | 651 | 54/365 | Thất thường |

Số của đèn công nghiệp giảm qua các năm chỉ do ngẫu nhiên. Nhóm đã thử nhiều hạt giống khác: tổng năm dao động 665–1.102 cái, nên năm 2026
vẫn hợp lý. Hạt giống được giữ nguyên, **không chọn lại cho đẹp số**.

## 4. Vật tư và nhà cung cấp

### Vật tư

12 vật tư mua ngoài. Giá chuẩn từ 2.400 ₫ (chip LED 3030) đến 42.000 ₫ (vỏ nhôm). Tồn an toàn của vật tư và lượng đặt tối thiểu (MOQ) ghi trên
hồ sơ **Item** (`safety_stock`, `min_order_qty`):

| Vật tư | Tồn an toàn | MOQ | Lý do |
|---|---|---|---|
| Chip LED 3030 | 1.000 | 2.000 | Hàng nhập, nhà phân phối bán theo cuộn |
| Chip LED 5050 | 100 | 500 | Như trên, dùng ít hơn |
| IC nguồn AC-DC | 200 | – | Linh kiện quan trọng, khoảng một tuần dùng |
| Các vật tư khác | 100–300 | – | Ba đến năm ngày dùng |

### Nhà cung cấp

| Nhà cung cấp | Nhóm hàng | Thời gian giao | Tỷ lệ đúng hẹn (nhập tay) | Giá so với chuẩn |
|---|---|---|---|---|
| Viet LED Components | Điện tử | 9 ngày | 95% | 0,97–1,02 |
| Hanoi Electronic Parts | Điện tử | 4 ngày | 98% | 0,99–1,06 |
| Pearl Opto Import | Điện tử | 35 ngày | 80% | 0,88–0,92 (rẻ nhưng xa và hay trễ) |
| Saigon Industrial Materials | Cơ khí | 7 ngày | 93% | 0,98–1,02 |
| Binh Duong Metal Works | Cơ khí | 14 ngày | 91% | 0,97–1,03 |
| Dong Nai Express Supply | Cơ khí | 3 ngày | 99% | 1,05–1,10 (nhanh nhưng đắt) |

Giá nằm trong **Item Price** của bảng giá "Báo giá nhà cung cấp", có ghi nhà cung cấp và số ngày giao.

**Giá theo bậc** là **Pricing Rule** mua hàng của ERPNext:

| Nhà cung cấp | Vật tư | Từ số lượng | Giảm |
|---|---|---|---|
| Viet LED Components | Chip LED 3030 | 5.000 / 10.000 | 5% / 8% |
| Viet LED Components | PCB nhôm | 1.000 | 4% |
| Hanoi Electronic Parts | IC nguồn | 1.000 | 4% |
| Binh Duong Metal Works | Vỏ nhôm, tản nhiệt nhôm | 1.000 | 5% |

Hai bậc của chip 3030 có độ ưu tiên 1 và 2 (Priority của Pricing Rule). Nhờ đó ERPNext áp bậc lớn nhất mà đơn đạt, giống kế hoạch; nếu không,
ERPNext từ chối đơn từ 10.000 chip vì hai quy tắc trùng điều kiện.

### Giao hàng trễ

Mỗi dòng của Đơn mua hàng được giao đúng hẹn với xác suất bằng tỷ lệ đúng hẹn nhập tay của nhà cung cấp. Nếu trễ thì trễ 1–10 ngày, trung bình
khoảng 3–4 ngày. Nếu một lô đang làm cần vật tư mà hàng chưa về, hàng được coi là về đúng ngày lô cần, và vẫn tính là giao trễ.

Từ các Phiếu nhập kho đó, hệ thống đếm số lần giao đúng hẹn trong 365 ngày gần nhất, rồi gộp với số nhập tay, tính như **10 lần giao** (BR-012):
(10 × số nhập tay + 100 × số lần đúng hẹn) / (10 + số lần giao). Trên dữ liệu hiện tại, ở Quý 2/2027:

| Nhà cung cấp | Nhập tay | Đúng hẹn / số lần giao | Ước lượng |
|---|---|---|---|
| Viet LED Components | 95% | 21 / 24 | 89,7% |
| Hanoi Electronic Parts | 98% | 19 / 20 | 96,0% |
| Pearl Opto Import | 80% | chưa giao | 80,0% |
| Saigon Industrial Materials | 93% | 16 / 18 | 90,4% |
| Binh Duong Metal Works | 91% | 18 / 18 | 96,8% |
| Dong Nai Express Supply | 99% | 10 / 10 | 99,5% |

Viet LED và Pearl Opto dưới mức tối thiểu 90%, nên Quý 2/2027 mua linh kiện điện tử của Hanoi, đắt hơn một chút nhưng đúng hẹn.
Việc trễ của từng dòng được rút ngẫu nhiên theo số Đơn mua. Khi các kế hoạch đổi thì số đơn đổi, nên số lần trễ của từng nhà cung cấp cũng đổi:
ở dữ liệu của Feature 011, Binh Duong trễ 3 trong 18 lần.

## 5. Những gì "đã diễn ra" trước ngày demo

Ngày demo là ngày chạy `seed`. Dữ liệu được dựng tương đối theo ngày đó:

| Kế hoạch | Lập ngày | Trạng thái |
|---|---|---|
| Quý đang chạy (Quý 4/2026) | Đầu quý trước | Đã duyệt, các lô đến hôm nay đã làm xong hoặc đang làm |
| Quý kế tiếp (Quý 1/2027) | Đầu quý này | Đã duyệt. Phần lô được san sớm, từ đầu tháng 10, đã làm xong hoặc đang làm |
| Quý sau nữa (Quý 2/2027) | Hôm nay | Nháp, để trình bày |

Để phần giá thành có chênh lệch thật, `seed.py` cố ý tạo các tình huống sau:

| Tình huống | Tần suất | Thể hiện trên trang |
|---|---|---|
| Nhôm (vỏ, tản nhiệt) đắt thêm 18% từ tháng thứ hai của quý đang chạy | Mọi đơn mua sau ngày đó | Nguyên nhân **Giá vật tư** |
| Dùng chip LED 3030 nhiều hơn 4% | 1 trong 5 lô | **Lượng vật tư** |
| Hỏng 1,5–3% số sản phẩm ở khâu kiểm tra điện | 1 trong 6 lô | **Hao hụt** |
| Thời gian làm nhanh hơn chuẩn tới 4% hoặc chậm hơn tới 6% | Mọi lô | **Giờ công và giờ máy** |
| Tăng ca 450.000–550.000 ₫ ghi trên Lệnh sản xuất | 1 trong 7 lô | **Tăng ca và chi phí thêm** |
| Tăng ca 320.000 ₫ ghi thêm trên phiếu hoàn thành, sau khi gửi lệnh | 1 trong 11 lô | **Tăng ca và chi phí thêm** |

## 6. Thông số mặc định của kế hoạch

| Thông số | Mặc định | Ý nghĩa |
|---|---|---|
| Cách tính tồn an toàn | Mức phục vụ 95% | Xác suất tồn kho đủ bù sai số của nhu cầu 14 ngày tới; công thức (5) của bài báo PPC-WLS. Bài báo thử từ 90% đến 97,5% |
| Số ngày bán (cách dự phòng) | 3 | Dùng khi chưa đo được sai số dự báo |
| Kiểm tra vật tư đầu vào / thành phẩm | 2 / 2 ngày | |
| Chu kỳ mua | Hằng tháng | Mỗi vật tư một lần giao mỗi tháng |
| Tỷ lệ đúng hẹn tối thiểu | 90% | Dưới mức này, nhà cung cấp chỉ được chọn khi không nơi nào vừa kịp hạn vừa đạt mức |
| Phụ phí tăng ca | 50% | Trên đơn giá giờ máy. Mức tối thiểu cho ngày thường theo Điều 98 Bộ luật Lao động 2019. Tăng ca tối đa 4 giờ mỗi ngày và 40 giờ mỗi tháng trên mỗi máy (Điều 107) |
| Chi phí lưu kho mỗi năm | 20% | % giá trị hàng: vốn khoảng 8% (lãi vay ngắn hạn), kho bãi và bốc xếp 5%, bảo hiểm 1%, hư hỏng và lỗi thời 6%. Cách tách theo Azzi và cộng sự (2014); các con số là ước đoán của nhóm |
| Độ mạnh của số nhập tay | 10 lần giao | Số nhập tay trên hồ sơ nhà cung cấp được tính như 10 lần giao khi ước lượng tỷ lệ đúng hẹn |

## 7. Giới hạn của dữ liệu

- Số bán sinh từ công thức nên "sạch" hơn thực tế: không có đơn bị hủy, không có trả hàng, không có khách bỏ đi khi hết hàng.
- Đèn công nghiệp được giả lập là thất thường để kiểm tra hệ thống với loại nhu cầu khó. Trên loại này, dự báo của PPC-WLS sai nhiều
  (xem [evidence.md](../specs/012-theory-alignment/evidence.md)).
- Mỗi kiểu nhu cầu chỉ có một sản phẩm, nên phần nhóm của công thức tồn an toàn bằng chính sản phẩm đó.
- Lịch sử mua hàng chỉ bắt đầu từ tháng 9/2026, nên mỗi nhà cung cấp mới có 10–24 lần nhận hàng.
- Giá, thời gian giao và giờ máy là ước đoán hợp lý, chưa được đối chiếu với báo giá thật.
