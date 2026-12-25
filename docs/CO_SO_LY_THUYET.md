# Cơ sở lý thuyết

Tài liệu này cho biết mỗi quyết định và phép tính của sản phẩm dựa trên nghiên cứu nào, chỗ nào theo pháp luật, chỗ nào là giả định của nhóm.
Cập nhật ngày 24/12/2026 cùng Feature 012 (nhánh `012-theory-alignment`). Yêu cầu, kiểm thử và kết quả đo nằm trong `specs/012-theory-alignment/`.

## 1. Tiêu chí chọn nguồn

- **Nguồn chính**: bài trên tạp chí hạng Q1 hoặc Q2 của SJR (Scimago), hoặc bài hội nghị hạng A*, A, B của CORE.
- **Nguồn bổ sung**, chỉ dùng khi ghi rõ: sách giáo khoa chuẩn của ngành; Bộ luật Lao động 2019 và Nghị định 145/2020/NĐ-CP.
- **Hạng ghi trong tài liệu** được tra ngày 24/12/2026: SJR 2025 của Scimago (năm mới nhất), và CORE2023 cho hội nghị. Kết quả và cách tra ở mục 7.3.
  Hạng là hạng hiện nay của tạp chí, không phải hạng vào năm bài được đăng. SJR xếp lại hằng năm và theo từng ngành.
- **Bài báo PPC-WLS** của nhóm (Van, Dang, Tran) cho thiết kế cụ thể của phương pháp dự báo, cách đánh giá và công thức tồn an toàn. Nơi công bố
  và hạng của bài do nhóm cập nhật. Các tài liệu Q1 mà bài trích dẫn và sản phẩm dựa vào được liệt kê ở mục 7.2.

Mỗi quyết định có một trong bốn trạng thái:

| Trạng thái | Nghĩa |
|---|---|
| **Theo lý thuyết** | Đã đúng với nguồn từ Feature 010 hoặc 011 |
| **Đã sửa theo lý thuyết** | Lệch so với nguồn; đã sửa trong Feature 012 |
| **Theo pháp luật** | Theo văn bản luật, không phải nghiên cứu |
| **Giả định** | Tham số nghiệp vụ hoặc quy tắc do nhóm đặt, chưa có số đo của doanh nghiệp thật. Người dùng thấy và đổi được trên trang |

## 2. Kết quả rà soát

Bảy quyết định lệch so với nguồn. Feature 012 đã sửa cả bảy:

| # | Trước, ở Feature 011 | Nguồn | Sau, ở Feature 012 |
|---|---|---|---|
| 1 | Tồn an toàn = z × RMSE: giả định sai số phân phối chuẩn, đo trên giai đoạn kiểm chứng | Công thức (5) của bài báo; Prak và cộng sự (2017); Trapero và cộng sự (2019) | Phân vị thực nghiệm của sai số nhu cầu 14 ngày tại 12 thời điểm hiệu chỉnh, co về phân vị của nhóm cùng kiểu nhu cầu với λ = 12/(12 + 24) |
| 2 | So hai phương pháp bằng WAPE theo ngày trên 3 khối 28 ngày | Mục 3.6 của bài báo; Syntetos, Nikolopoulos và Boylan (2010) | Thêm WAPE của nhu cầu 14 ngày, đo tại 11 lần xem xét hằng tuần. Đây là con số mà quyết định đặt hàng dùng |
| 3 | Phân loại kiểu nhu cầu khi có từ 2 ngày có đơn | Mục 3.2 của bài báo; Syntetos, Boylan và Croston (2005) | Cần ít nhất 20 ngày có đơn trong 365 ngày |
| 4 | Lô được làm sớm tối đa 28 ngày, một con số tự đặt; giờ thiếu bị đếm trùng | Holt, Modigliani và Simon (1955); Özdamar và Bozyel (2000); Dixon và Silver (1981) | Làm sớm chừng nào chi phí giữ hàng còn thấp hơn chi phí tăng ca; giờ thiếu được đếm một lần, sau khi san tải xong |
| 5 | Mua lên bậc giá khi tiền hàng thấp hơn, bỏ qua chi phí giữ phần mua thêm | Benton và Park (1996); Munson và Rosenblatt (1998) | So tiền hàng cộng chi phí giữ phần mua thêm cho đến lần cần kế tiếp |
| 6 | Tỷ lệ đúng hẹn: dùng số nhập tay, đủ 10 lần giao thì đổi hẳn sang số đo | Tomlin (2009) | Trung bình hậu nghiệm Beta: số nhập tay được tính như 10 lần giao, rồi cộng dồn các lần giao thật |
| 7 | Tăng ca đến 12 giờ mỗi ngày, không giới hạn theo tháng | Bộ luật Lao động 2019, Điều 107; Nghị định 145/2020/NĐ-CP, Điều 59 | Tối đa nửa ngày làm việc (4 giờ với ngày 8 giờ) và 40 giờ mỗi tháng trên mỗi máy |

Ngoài ra, rà soát tìm thấy ba lỗi làm sai số liệu mà không liên quan đến lý thuyết (mục 5).

Các quyết định còn lại đã theo lý thuyết, theo pháp luật, hoặc là giả định được ghi rõ ở mục 6.

## 3. Đối chiếu từng quyết định

Mã trong ngoặc là mã quy tắc trong spec của Feature 010 (BR-001 đến BR-007), 011 (BR-008 đến BR-015) và 012 (BR-016).
Dòng không có mã là quyết định thiết kế, không phải quy tắc nghiệp vụ.

### 3.1 Bước 1. Dự báo bán

| Quyết định | Cơ sở | Nguồn | Trạng thái |
|---|---|---|---|
| Chỉ hai phương pháp: PPC-WLS là phương pháp chính, Seasonal Naive làm mốc so sánh | Mọi phương pháp phải hơn được mốc ngây thơ theo mùa; M5 dùng các mốc này | Hyndman và Koehler (2006); Makridakis và cộng sự (2022) | Theo lý thuyết |
| PPC-WLS: bốn mô hình LightGBM Poisson gộp (1, 7, 14, 28 ngày), phân cấp thời gian 35 nút, hòa hợp WLS, ràng buộc PPC trong 14 ngày | Phân cấp thời gian; hòa hợp tối ưu; mô hình gộp nhiều chuỗi; LightGBM và cây quyết định trong M5 | Bài báo mục 3.3–3.4; Athanasopoulos và cộng sự (2017); Hyndman và cộng sự (2011); Wickramasuriya và cộng sự (2019); Montero-Manso và Hyndman (2021); Ke và cộng sự (2017); Januschowski và cộng sự (2022) | Theo lý thuyết |
| Thứ tự thời gian: huấn luyện, 12 thời điểm hiệu chỉnh, 84 ngày kiểm chứng, ngày lập. Không bước nào thấy tương lai của nó | Kiểm định ngoài mẫu với điểm gốc dịch dần; tránh rò rỉ dữ liệu | Bài báo mục 3.6; Tashman (2000); Hewamalage và cộng sự (2023) | Theo lý thuyết |
| Sai số chính là WAPE của nhu cầu 14 ngày tại 11 lần xem xét hằng tuần; WAPE theo ngày và theo tuần là thông tin thêm | Đánh giá dự báo theo hệ quả với tồn kho, trên đúng khoảng mà quyết định dùng | Bài báo mục 3.6 ("WAPE và MAE trên P và 28 ngày"); Syntetos, Nikolopoulos và Boylan (2010); Kolassa (2020) | **Đã sửa theo lý thuyết** |
| Kiểu nhu cầu theo ADI và CV², ngưỡng 1,32 và 0,49, cần ít nhất 20 ngày có đơn trong 365 ngày (BR-013) | Phân loại SBC; ngưỡng là xấp xỉ | Syntetos, Boylan và Croston (2005); Kostenko và Hyndman (2006); bài báo mục 3.2 | **Đã sửa theo lý thuyết** (ngưỡng 20 ngày) |
| Hàng thất thường: chỉ cảnh báo, xem theo tuần và theo kỳ, không thêm phương pháp thứ ba | SBC khuyên SBA cho hàng gián đoạn; TSB, ADIDA và cách nhìn cấu trúc chuỗi là các hướng khác | Syntetos, Boylan và Croston (2005); Teunter, Syntetos và Babai (2011); Nikolopoulos và cộng sự (2011); Kourentzes và Athanasopoulos (2021) | Giới hạn đã biết. Chủ dự án quyết định "Giữ cảnh báo" ngày 24/12/2026; hiến chương chỉ cho hai phương pháp |
| Ngày lễ của lịch nhà máy là biến lịch biết trước: tỷ lệ ngày lễ trong khối và trong 21 ngày trước, sau khối | Ngày đặc biệt trong lịch cải thiện dự báo bán theo ngày | Huber và Stuckenschmidt (2020); biến sự kiện của M5 trong bài báo | Theo lý thuyết. Cửa sổ 21 ngày là **giả định** (tích hàng trước Tết, khởi động chậm sau Tết) |
| Điều chỉnh so với bài báo: điểm gốc huấn luyện cách 1 ngày thay vì 7 vì chỉ có 3 chuỗi; không có biến cửa hàng, bang, SNAP; δ cố định 0,05; không làm chính sách chọn lọc của mục 3.6 | Chính sách chọn lọc cần nhóm lớn sản phẩm cùng kiểu nhu cầu | Bài báo mục 3.3 và 3.6 | Điều chỉnh có lý do, ghi trong mã nguồn `engine/forecasting.py` |

### 3.2 Bước 2. Sản lượng

| Quyết định | Cơ sở | Nguồn | Trạng thái |
|---|---|---|---|
| Sản xuất = max(0, làm tròn lên(dự kiến bán + tồn an toàn − tồn đầu kỳ)) (BR-001) | Chính sách đặt đến mức: S = D̂ + SS, q = max{0, S − I − Q} | Công thức (4) của bài báo; Silver, Pyke và Thomas (2017), sách | Theo lý thuyết |
| Tồn an toàn theo mức phục vụ: công thức (5), phân vị thực nghiệm của sai số 14 ngày, co về nhóm cùng kiểu nhu cầu (BR-008) | Sai số dự báo trên cả khoảng bảo vệ, không suy từ sai số một bước; phân vị thực nghiệm khi sai số không chuẩn | Bài báo mục 3.5; Prak, Teunter và Syntetos (2017); Trapero, Cardós và Kourentzes (2019); Hyndman và Fan (1996) | **Đã sửa theo lý thuyết** (mục 4.1) |
| Mức phục vụ mặc định 95% | Bài báo dùng τ = 0,90 cho phương án gốc và thử {0,90; 0,925; 0,95; 0,975} | Bài báo mục 3.5 | Tham số nghiệp vụ, nằm trong khoảng của bài báo |
| Khi chưa có sai số (lịch sử ngắn): tồn an toàn = 3 ngày bán trung bình, và trang báo rõ | Quy tắc kinh nghiệm | Không có | **Giả định** |
| Mỗi tuần bán một lô, làm trong ít nhất 5 ngày làm việc trước tuần đó, trừ thời gian kiểm định (BR-002) | Chu kỳ xem xét R = 7 ngày của bài báo; mỗi kỳ một lô (lot-for-lot) | Bài báo mục 3.1; Silver, Pyke và Thomas (2017), sách | Theo lý thuyết về chu kỳ; 5 ngày làm việc là **giả định** |
| San tải: máy quá tải thì làm sớm phần dư, chừng nào chi phí giữ hàng còn thấp hơn chi phí tăng ca; quét từ ngày cuối về trước (BR-009) | Đánh đổi giữa tồn kho và tăng ca trong hoạch định tổng hợp; bài toán lập lô có giới hạn năng lực với chi phí tăng ca; heuristic dời việc về trước | Holt, Modigliani và Simon (1955); Özdamar và Bozyel (2000); Dixon và Silver (1981); Maes và Van Wassenhove (1988); Karimi, Fatemi Ghomi và Wilson (2003) | **Đã sửa theo lý thuyết** (mục 4.3) |
| Chi phí giữ hàng 20% giá trị mỗi năm | Chi phí giữ hàng gồm vốn, kho bãi, bảo hiểm, hư hỏng, lỗi thời | Azzi và cộng sự (2014) cho phương pháp tính | **Giả định** về con số; cách tách ở `DU_LIEU_DEMO.md` |
| Phụ trội tăng ca 50% | Ngày thường trả ít nhất 150% lương | Bộ luật Lao động 2019, Điều 98 | Theo pháp luật |
| Tồn đầu kỳ = tồn cuối của kế hoạch đã duyệt liền trước, nếu không có thì tồn kho hiện tại; người dùng sửa được, kèm lý do (BR-005) | Kế hoạch cuốn chiếu nối các kỳ với nhau | Sahin, Narayanan và Robinson (2013) | Theo lý thuyết |

### 3.3 Bước 3. Vật tư và nhà cung cấp

| Quyết định | Cơ sở | Nguồn | Trạng thái |
|---|---|---|---|
| Nhu cầu vật tư theo BOM nhiều cấp, trừ tồn có thể dùng (tồn kho + hàng sắp về − nhu cầu còn lại của kỳ trước), lùi thời gian kiểm hàng (BR-003) | Logic MRP: nổ BOM, trừ tồn và lượng sẽ nhận theo lịch, lùi thời gian | Dolgui và Prodhon (2007); Jacobs và cộng sự (2011), sách | Theo lý thuyết |
| Gom nhu cầu một vật tư theo tháng (hoặc tuần) thành một lần giao | Lập lô theo chu kỳ (periodic order quantity) | Silver, Pyke và Thomas (2017), sách | Theo lý thuyết; chu kỳ là **giả định** người dùng chọn |
| Tồn an toàn vật tư lấy từ ô Safety Stock của Item, không tính từ dữ liệu (BR-011) | Rủi ro số lượng thì dùng tồn an toàn; rủi ro thời gian giao thì dùng thời gian đệm (safety lead time) | Whybark và Williams (1976) | **Giả định**; hướng phát triển ở mục 8 |
| Chọn nhà cung cấp: kịp hạn và đủ tin cậy thì tổng tiền thấp nhất; nếu không có thì bên kịp hạn; nếu không có thì bên về sớm nhất (BR-004) | Giá, thời gian giao và chất lượng giao hàng là các tiêu chí được dùng nhiều nhất | Weber, Current và Benton (1991); Ho, Xu và Dey (2010) | Theo lý thuyết về tiêu chí. Cách xếp thứ tự lần lượt (không cộng điểm) là **giả định** để dễ giải thích |
| Ngưỡng tin cậy tối thiểu 90% | Tham số nghiệp vụ | Không có | **Giả định** |
| Tỷ lệ đúng hẹn = trung bình hậu nghiệm Beta của số nhập tay và các lần giao thật (BR-012) | Học dần độ tin cậy của nhà cung cấp bằng cập nhật Bayes | Tomlin (2009) | **Đã sửa theo lý thuyết** (mục 4.5); độ mạnh 10 lần giao là **giả định** |
| Bậc giá từ Pricing Rule; mua lên bậc khi tiền hàng cộng chi phí giữ phần mua thêm thấp hơn (BR-010) | Chiết khấu theo số lượng: so tổng chi phí, có chi phí giữ hàng, tại từng mốc giá | Benton và Park (1996); Munson và Rosenblatt (1998) | **Đã sửa theo lý thuyết** (mục 4.4) |
| Lượng đặt tối thiểu và quy cách đóng gói làm tròn lên | Ràng buộc của nhà cung cấp | ERPNext (Item, Item Price) | Theo dữ liệu gốc |

### 3.4 Bước 4. Điều hành sản xuất

| Quyết định | Cơ sở | Nguồn | Trạng thái |
|---|---|---|---|
| Mô phỏng từng ngày: làm theo hạn sớm nhất (EDD); công đoạn sau chờ công đoạn trước; module LED và bộ nguồn làm song song (BR-006) | Luật điều độ theo hạn; ràng buộc thứ tự công đoạn | Panwalkar và Iskander (1977); Pinedo (2016), sách | Theo lý thuyết |
| Bốn phương án: không làm gì, máy cùng loại, tăng ca, cả hai | Điều độ lại kiểu dự đoán – phản ứng: sửa lịch có sẵn khi có sự cố | Vieira, Herrmann và Lin (2003) | Theo lý thuyết |
| Đề xuất: ít lô lỡ tuần bán nhất, rồi ít ngày trễ nhất, rồi ít tiền nhất | Đánh giá phương án theo hiệu quả và độ ổn định của lịch | Vieira, Herrmann và Lin (2003) | Theo lý thuyết về khung; thứ tự ưu tiên là **giả định**, chủ dự án đã xác nhận (24/12/2026) |
| Tăng ca tối đa nửa ngày làm việc và 40 giờ mỗi tháng trên mỗi máy (BR-016) | Giới hạn giờ làm thêm | Bộ luật Lao động 2019, Điều 107; Nghị định 145/2020/NĐ-CP, Điều 59 | **Đã sửa theo pháp luật** (mục 4.7) |
| Tìm ngày bảo trì: thử từng ngày bắt đầu trong 8 tuần, chọn ngày ít ảnh hưởng nhất | Tìm kiếm bằng mô phỏng | Không có | **Giả định** (heuristic) |

### 3.5 Bước 5. Giá thành lô

| Quyết định | Cơ sở | Nguồn | Trạng thái |
|---|---|---|---|
| Giá chuẩn chốt khi tính kế hoạch; chênh lệch tách thành giá vật tư, lượng vật tư, hao hụt, giờ công và máy, tăng ca và chi phí thêm; tổng các nguyên nhân bằng tổng chênh lệch (BR-007, BR-014) | Giá thành định mức và phân tích chênh lệch | Horngren, Datar và Rajan (2015), sách; Emsley (2001) | Theo lý thuyết |
| Lô vượt chuẩn từ 5% được đưa lên đầu | Quản lý theo ngoại lệ | Không có | **Giả định** |

### 3.6 Kế hoạch đã duyệt và theo dõi trong kỳ

| Quyết định | Cơ sở | Nguồn | Trạng thái |
|---|---|---|---|
| Kế hoạch đã duyệt không đổi. Muốn sửa thì hủy và lập bản sửa đổi; sự cố chỉ dời ngày của lệnh còn nháp | Đóng băng lịch sản xuất chính để giảm xáo trộn | Sridharan, Berry và Udayabhanu (1987); Vieira, Herrmann và Lin (2003) | Theo lý thuyết |
| Theo dõi trong kỳ: so đơn đã nhận với dự báo, dự báo lại phần còn lại, tồn cuối dự kiến, đề xuất cho lô chưa làm, không sửa kế hoạch (BR-015) | Lập lại kế hoạch theo cuốn chiếu | Sahin, Narayanan và Robinson (2013) | Theo lý thuyết. Tín hiệu theo dõi (tracking signal) chưa làm, xem mục 8 |
| Sửa tay tồn đầu kỳ và nhà cung cấp phải ghi lý do, lưu vào lịch sử kế hoạch | Điều chỉnh bằng phán đoán nên được ghi lại cùng lý do để còn rà soát | Fildes và cộng sự (2009) | Theo lý thuyết |

### 3.7 Dữ liệu demo

| Quyết định | Cơ sở | Nguồn | Trạng thái |
|---|---|---|---|
| Nhu cầu tổng hợp có mùa vụ theo tháng, Tết, ngày lễ, nhiễu Poisson–Gamma; hàng đặt riêng theo đợt dự án | Bốn kiểu nhu cầu của SBC; hàng thất thường có cấu trúc gián đoạn | Syntetos, Boylan và Croston (2005); Kourentzes và Athanasopoulos (2021) | **Giả định** (không có doanh nghiệp thật); giải thích ở `DU_LIEU_DEMO.md` |

## 4. Công thức của các phần đã sửa

Các con số ví dụ lấy từ dữ liệu demo hiện tại.

### 4.1 Tồn an toàn (BR-008)

Tại 12 thời điểm hiệu chỉnh o (cách nhau 7 ngày, kết quả đã biết trước giai đoạn kiểm chứng), sai số của nhu cầu 14 ngày là

```text
e(o) = nhu cầu thật của 14 ngày đầu − dự báo của chính phương pháp đó cho 14 ngày này       (P = R + L = 7 + 7)
SS   = max(0; λ × q_τ(e của sản phẩm) + (1 − λ) × q_τ(e của mọi sản phẩm cùng kiểu nhu cầu)),  λ = 12 / (12 + 24) = 1/3
```

τ là mức phục vụ. q_τ là phân vị mẫu kiểu 7 của Hyndman và Fan (1996), mặc định của NumPy và R. Kết quả làm tròn lên số nguyên.
Sai số được lấy riêng cho từng phương pháp: kế hoạch dùng Seasonal Naive thì dùng sai số của Seasonal Naive.

Vì sao không dùng z × σ nữa:

- Prak, Teunter và Syntetos (2017) chỉ ra rằng khi suy độ lệch của nhu cầu trong thời gian chờ từ sai số một bước, sai số các ngày liền nhau tương quan
  với nhau, nên tồn an toàn bị thiếu, có khi đến 30%. Công thức (5) đo thẳng sai số của tổng 14 ngày nên tránh được vấn đề này.
- Sai số của hàng thất thường không có phân phối chuẩn. Trapero, Cardós và Kourentzes (2019) cho thấy cách ước lượng thực nghiệm phù hợp hơn khi đó.
- Mười hai điểm là ít cho phân vị cao. Phần co về nhóm (2/3 trọng số) bù cho điều này, và chính bài báo cũng ghi giới hạn đó.

Ví dụ, Quý 2/2027 với mức 95%:

| Sản phẩm | Phân vị 95% của sản phẩm | Của nhóm | Tồn an toàn 012 | 011 (z × RMSE) |
|---|---|---|---|---|
| Downlight 12W (Dao động) | 38,9 | 38,9 | 39 | 83 |
| Downlight 9W (Đều) | 32,6 | 32,6 | 33 | 56 |
| Industrial Custom (Thất thường) | −18,7 | −18,7 | 0 | 62 |

Trong demo, mỗi kiểu nhu cầu chỉ có một sản phẩm, nên phân vị của nhóm bằng của chính sản phẩm. Khi có nhiều sản phẩm cùng kiểu, phần nhóm mới
có tác dụng: kiểm tra quy mô với 200 sản phẩm có nhóm 79 sản phẩm dao động. Industrial Custom có tồn an toàn 0 vì ở cả 12 thời điểm, nhu cầu 14 ngày
thấp hơn dự báo của PPC-WLS từ 16,8 đến 80,9 đơn vị: bản thân dự báo đã chứa phần dự phòng. Trang ghi rõ điều này.

Với 12 điểm, phân vị 95% nằm giữa hai sai số lớn nhất: q = e₍₁₁₎ + 0,45 × (e₍₁₂₎ − e₍₁₁₎). Downlight 12W có e₍₁₁₎ = 11,1 và e₍₁₂₎ = 72,9,
nên 38,9 do một lần bán vượt lớn quyết định phần lớn. Đây là giới hạn mà bài báo đã ghi; phần co về nhóm chỉ giúp khi nhóm có nhiều sản phẩm.

Feature 011 có tiêu chí SC-006: tồn an toàn của Industrial Custom, tính theo số ngày bán, lớn hơn của hai downlight. Tiêu chí đó dựa trên z × RMSE,
coi sai số đối xứng quanh 0. Theo công thức (5) thì không còn đúng (Quý 2/2027: 0 ngày so với 3,0 và 3,6). Chủ dự án đồng ý bỏ tiêu chí này
ngày 24/12/2026; spec của Feature 012 thay nó.

### 4.2 Sai số 14 ngày

```text
P-WAPE = Σ |nhu cầu 14 ngày − dự báo 14 ngày| / Σ nhu cầu 14 ngày,   tính trên 11 lần xem xét, mỗi tuần một lần, trong 84 ngày kiểm chứng
```

Bài báo đánh giá dự báo bằng WAPE và MAE trên P ngày và trên 28 ngày (mục 3.6). Syntetos, Nikolopoulos và Boylan (2010) lập luận rằng nên đánh giá
dự báo bằng hệ quả của nó lên tồn kho. Quyết định đặt hàng chỉ đọc tổng 14 ngày, nên đây là con số dùng để so hai phương pháp.
WAPE theo ngày và theo tuần vẫn được hiện để tham khảo.

Phép đo khác thì kết luận có thể khác. Ở Quý 4/2026, với Downlight 12W, PPC-WLS tốt hơn theo ngày (48,7% so với 70,4%) và theo tuần (24,4% so với 36,0%),
nhưng kém hơn trên nhu cầu 14 ngày (27,7% so với 20,8%). Kolassa (2020) giải thích vì sao dự báo "tốt nhất" phụ thuộc vào thước đo.
WAPE là thước đo kiểu MAE, nên với hàng thất thường, dự báo thấp gần trung vị có thể trông tốt hơn thực tế.

### 4.3 San tải theo chi phí (BR-009)

Làm sớm d ngày một đơn vị cần cho ngày máy quá tải sẽ tốn chi phí giữ hàng. Làm đúng ngày đó bằng tăng ca thì tốn phần phụ trội. Vì vậy chỉ nên làm sớm khi

```text
d × giá thành chuẩn × chi phí giữ hàng mỗi năm / 365  ≤  phút mỗi đơn vị / 60 × đơn giá giờ máy × phụ trội tăng ca
```

Ví dụ với Downlight 9W trên Final Assembly Bench 1: 19 phút/đơn vị × 60.000 ₫/giờ × 50% = 9.500 ₫ tăng ca; giữ hàng 269.400 ₫ × 20% / 365 = 147,6 ₫ mỗi ngày.
Vậy đơn vị đó được làm sớm tối đa 64 ngày. Trên máy đóng gói, việc ít và rẻ nên chỉ được 14 ngày.

Cùng đánh đổi này là nền của mô hình hoạch định tổng hợp HMMS (Holt, Modigliani và Simon, 1955) và của bài toán lập lô có tăng ca (Özdamar và Bozyel, 2000).
Cách quét từ ngày cuối về trước giống bước dời việc để lịch khả thi trong heuristic của Dixon và Silver (1981). Đây không phải lời giải tối ưu;
các tổng quan (Maes và Van Wassenhove, 1988; Karimi và cộng sự, 2003) coi heuristic là cách làm phổ biến cho bài toán nhiều sản phẩm.

Phần không dời được thì báo là giờ thiếu. Giờ thiếu được đếm **một lần**, sau khi san tải xong. Cách đếm cũ cộng cả phần mà một máy khác cùng ngày
về sau đã dời đi được, nên đếm trùng: Quý 1/2027 từng báo Driver Assembly Bench 1 thiếu 627 giờ.

| Kế hoạch | Giờ thiếu 011 | Giờ thiếu 012 |
|---|---|---|
| Quý 4/2026 | 28,4 | 0 |
| Quý 1/2027 | 137,2 | 57,2 (Driver 1,0; Final Assembly Bench 2 37,7; Electrical Test Bench 2 18,5) |
| Quý 2/2027 | 0 | 0 |

### 4.4 Mua lên bậc giá (BR-010)

Với bậc giá áp cho mọi đơn vị (all-units discount), lý thuyết lượng đặt hàng so tổng chi phí tại từng mốc, có cả chi phí giữ hàng (Benton và Park, 1996;
Munson và Rosenblatt, 1998). Kế hoạch dùng dạng một lần giao:

```text
chi phí(Q) = Q × giá theo bậc(Q) + (Q − lượng cần) × giá theo bậc(Q) × chi phí giữ hàng mỗi năm × số ngày chờ / 365
```

Số ngày chờ tính đến lần cần kế tiếp của vật tư trong kế hoạch, nếu không có thì đến cuối kỳ. Hệ thống mua lên bậc khi chi phí nhỏ hơn.

- Quý 4/2026, tản nhiệt nhôm: cần 966, làm tròn theo quy cách thành 980 × 37.250 = 36.505.000 ₫. Mua 1.000 × 35.387,5 = 35.387.500 ₫, cộng chi phí giữ
  20 cái dư trong 35 ngày là 13.573 ₫. Vẫn rẻ hơn 1,10 triệu ₫ nên mua lên bậc.
- Trường hợp ngược lại, trong test: cần 9.380 chip giá 2.400 ₫, bậc 10.000 chip giá 2.250 ₫. Mua lên bậc tiết kiệm 12.000 ₫, còn giữ 620 chip dư tốn
  764 ₫ mỗi ngày. Chờ 7 ngày thì nên mua lên; chờ 30 ngày thì không.

Quy tắc này thận trọng: nó không tính giá trị của phần dư sau cuối kỳ.

### 4.5 Tỷ lệ đúng hẹn (BR-012)

```text
đúng hẹn = (10 × tỷ lệ nhập tay + 100 × số lần giao đúng hẹn) / (10 + số lần giao)
```

Đây là trung bình hậu nghiệm của phân phối Beta. Tiên nghiệm đặt tâm ở số nhập tay và nặng bằng 10 lần giao. Mỗi phiếu nhập kho trong 365 ngày
là một lần thử đúng hoặc trễ. Tomlin (2009) dùng cách cập nhật Bayes này để học dần độ tin cậy của nhà cung cấp. Cách cũ đổi đột ngột từ số nhập tay
sang số đo khi đủ 10 lần giao; cách mới chuyển dần.

Ví dụ ở Quý 2/2027: Binh Duong nhập tay 91%, giao đúng 18/18 lần, nên (910 + 1.800) / 28 = 96,8%. Viet LED Components nhập tay 95% nhưng chỉ đúng 21/24 lần,
nên (950 + 2.100) / 34 = 89,7%, dưới ngưỡng 90%. Hệ thống không chọn bên này dù giá chip thấp hơn.

### 4.6 Kiểu nhu cầu (BR-013)

ADI = số ngày / số ngày có đơn, và CV² tính trên lượng của các ngày có đơn, trong 365 ngày gần nhất. Có dưới 20 ngày có đơn thì trang ghi "Chưa rõ" và giải thích "quá ít để kết luận",
như điều kiện chọn chuỗi của bài báo (mục 3.2). Bài báo đếm trên 996 ngày đầu của M5; sản phẩm đếm trên một năm để kiểu nhu cầu theo kịp thay đổi gần đây.
Với 2 hay 3 ngày có đơn, CV² gần như ngẫu nhiên.

### 4.7 Giới hạn tăng ca (BR-016)

Bộ luật Lao động 2019, Điều 107, và Nghị định 145/2020/NĐ-CP, Điều 59: giờ làm thêm trong ngày làm việc bình thường không quá 50% số giờ làm việc bình thường,
không quá 40 giờ mỗi tháng, không quá 200 giờ mỗi năm. Ngành linh kiện điện, điện tử được đến 300 giờ mỗi năm, nhưng phải thông báo cho cơ quan lao động.

Mô phỏng ở bước 4 giới hạn tăng ca theo ngày và theo tháng **trên mỗi máy**, coi mỗi máy có tổ vận hành riêng. Nhập quá 4 giờ mỗi ngày thì bị từ chối
và trang nói rõ lý do. Giới hạn theo năm chưa được kiểm, vì hệ thống không lưu giờ tăng ca đã làm của từng người.

## 5. Lỗi phát hiện khi rà soát

| Lỗi | Hậu quả | Sửa |
|---|---|---|
| San tải đếm trùng giờ thiếu | Quý 1/2027 báo Driver Assembly Bench 1 thiếu 627 giờ | Đếm một lần sau khi san tải (mục 4.3) |
| Đơn mua bị chiết khấu hai lần. Ô Ignore Pricing Rule của ERPNext cần quyền permlevel 1. Người tạo đơn không có quyền này thì ERPNext áp Pricing Rule 5% lên giá đã giảm | Đơn mua của Quý 2/2027 thấp hơn kế hoạch 1.840.155 ₫ | Dòng đơn mua ghi giá niêm yết và chiết khấu của bậc. ERPNext áp lại cùng Pricing Rule thì ra đúng giá kế hoạch |
| Hai bậc giá chip 3030 (5.000 và 10.000 cái) không có độ ưu tiên | ERPNext từ chối đơn từ 10.000 chip với người không phải Administrator ("Multiple Price Rules exists") | Dữ liệu demo đặt độ ưu tiên tăng theo mốc, nên ERPNext áp bậc lớn nhất đạt được, giống kế hoạch |

Cách giả lập ghi sổ của dữ liệu demo cũng được sửa: lô của hai quý được ghi theo một thứ tự ngày chung, để ERPNext không phải định giá lại kho.

## 6. Giả định chưa có nguồn đo và giới hạn

Các giả định dưới đây đều hiện trên trang hoặc trong `DU_LIEU_DEMO.md`; người dùng đổi được khi có số thật. Chủ dự án đồng ý các giả định này
ngày 24/12/2026. Chúng vẫn là giả định, không phải số đo, và cần được nói rõ như vậy khi trình bày.

- **Tham số nghiệp vụ**: chi phí giữ hàng 20%/năm; mức phục vụ 95%; ngưỡng đúng hẹn 90%; độ mạnh tiên nghiệm 10 lần giao; kiểm định thành phẩm và
  kiểm hàng 2 ngày; 3 ngày bán khi chưa có sai số; lô ít nhất 5 ngày làm việc; ngưỡng vượt chuẩn 5%; chu kỳ giao tháng.
- **Quy tắc đơn giản thay cho tối ưu**: san tải là heuristic, không giải bài toán lập lô tối ưu; chọn nhà cung cấp theo thứ tự lần lượt; thứ tự đề xuất
  phương án ở bước 4; tìm ngày bảo trì bằng thử lần lượt.
- **Giới hạn đã biết**:
  - 12 thời điểm cho ít thông tin về phân vị cao, nhất là với hàng thất thường.
  - Sai số của các sản phẩm khác cỡ được gộp nguyên giá trị khi tính phân vị của nhóm, như bài báo.
  - San tải chỉ dùng máy ghi trên BOM. Máy cùng loại chỉ dùng ở bước 4.
  - Mua lên bậc không tính giá trị của phần dư sau cuối kỳ.
  - Tồn an toàn vật tư do người nhập.
  - Hàng sắp về được cộng theo tổng lượng, không xét ngày về. Bước 4 mô phỏng giờ máy, chưa dời lô khi vật tư về trễ.
  - Mỗi vật tư và bán thành phẩm dùng một phiên bản BOM trong một kế hoạch. Hai thành phẩm dùng hai phiên bản BOM của cùng một bán thành phẩm thì chưa hỗ trợ.
  - Tồn bán thành phẩm không được trừ, vì lệnh sản xuất làm bán thành phẩm ngay trong lô và không nhập kho.
  - Giá chuẩn là giá mới nhất trong bảng Standard Buying lúc tính; ngày hết hạn của giá này chưa được kiểm.
  - Giới hạn tăng ca theo năm chưa được kiểm.
  - Mọi dữ liệu là tổng hợp, không phải số của doanh nghiệp thật.

## 7. Tài liệu tham khảo

### 7.1 Danh mục

Cột Hạng ghi hạng cao nhất của tạp chí trong SJR 2025 (best quartile), và hạng ở ngành chính khi hai số khác nhau. Chi tiết ở mục 7.3.

| Tài liệu | Hạng | Dùng cho |
|---|---|---|
| Athanasopoulos, G., Hyndman, R. J., Kourentzes, N., & Petropoulos, F. (2017). Forecasting with temporal hierarchies. *European Journal of Operational Research, 262*(1), 60–74. https://doi.org/10.1016/j.ejor.2017.02.046 | Q1 | Phân cấp thời gian |
| Azzi, A., Battini, D., Faccio, M., Persona, A., & Sgarbossa, F. (2014). Inventory holding costs measurement: A multi-case study. *The International Journal of Logistics Management, 25*(1), 109–132. https://doi.org/10.1108/IJLM-01-2012-0004 | Q1 | Chi phí giữ hàng |
| Benton, W. C., & Park, S. (1996). A classification of literature on determining the lot size under quantity discounts. *European Journal of Operational Research, 92*(2), 219–238. https://doi.org/10.1016/0377-2217(95)00315-0 | Q1 | Bậc giá |
| Dixon, P. S., & Silver, E. A. (1981). A heuristic solution procedure for the multi-item, single-level, limited capacity, lot-sizing problem. *Journal of Operations Management, 2*(1), 23–39. https://doi.org/10.1016/0272-6963(81)90033-4 | Q1 | San tải |
| Dolgui, A., & Prodhon, C. (2007). Supply planning under uncertainties in MRP environments: A state of the art. *Annual Reviews in Control, 31*(2), 269–279. https://doi.org/10.1016/j.arcontrol.2007.02.007 | Q1 | MRP |
| Emsley, D. (2001). Redesigning variance analysis for problem solving. *Management Accounting Research, 12*(1), 21–40. https://doi.org/10.1006/mare.2000.0138 | Q1 | Phân tích chênh lệch giá thành |
| Fildes, R., Goodwin, P., Lawrence, M., & Nikolopoulos, K. (2009). Effective forecasting and judgmental adjustments: An empirical evaluation and strategies for improvement in supply-chain planning. *International Journal of Forecasting, 25*(1), 3–23. https://doi.org/10.1016/j.ijforecast.2008.11.010 | Q1 | Ghi lý do sửa tay |
| Hewamalage, H., Ackermann, K., & Bergmeir, C. (2023). Forecast evaluation for data scientists: Common pitfalls and best practices. *Data Mining and Knowledge Discovery, 37*, 788–832. https://doi.org/10.1007/s10618-022-00894-5 | Q1 | Đánh giá dự báo |
| Ho, W., Xu, X., & Dey, P. K. (2010). Multi-criteria decision making approaches for supplier evaluation and selection: A literature review. *European Journal of Operational Research, 202*(1), 16–24. https://doi.org/10.1016/j.ejor.2009.05.009 | Q1 | Chọn nhà cung cấp |
| Holt, C. C., Modigliani, F., & Simon, H. A. (1955). A linear decision rule for production and employment scheduling. *Management Science, 2*(1), 1–30. https://doi.org/10.1287/mnsc.2.1.1 | Q1 | Đánh đổi tồn kho và tăng ca |
| Huber, J., & Stuckenschmidt, H. (2020). Daily retail demand forecasting using machine learning with emphasis on calendric special days. *International Journal of Forecasting, 36*(4), 1420–1438. https://doi.org/10.1016/j.ijforecast.2020.02.005 | Q1 | Biến ngày lễ |
| Hyndman, R. J., Ahmed, R. A., Athanasopoulos, G., & Shang, H. L. (2011). Optimal combination forecasts for hierarchical time series. *Computational Statistics & Data Analysis, 55*(9), 2579–2589. https://doi.org/10.1016/j.csda.2011.03.006 | Q1 | Hòa hợp dự báo |
| Hyndman, R. J., & Fan, Y. (1996). Sample quantiles in statistical packages. *The American Statistician, 50*(4), 361–365. https://doi.org/10.1080/00031305.1996.10473566 | Q1 | Cách tính phân vị |
| Hyndman, R. J., & Koehler, A. B. (2006). Another look at measures of forecast accuracy. *International Journal of Forecasting, 22*(4), 679–688. https://doi.org/10.1016/j.ijforecast.2006.03.001 | Q1 | Thước đo sai số, mốc so sánh |
| Januschowski, T., Wang, Y., Torkkola, K., Erkkilä, T., Hasson, H., & Gasthaus, J. (2022). Forecasting with trees. *International Journal of Forecasting, 38*(4), 1473–1481. https://doi.org/10.1016/j.ijforecast.2021.10.004 | Q1 | Mô hình cây |
| Karimi, B., Fatemi Ghomi, S. M. T., & Wilson, J. M. (2003). The capacitated lot sizing problem: A review of models and algorithms. *Omega, 31*(5), 365–378. https://doi.org/10.1016/S0305-0483(03)00059-8 | Q1 | San tải |
| Ke, G., Meng, Q., Finley, T., Wang, T., Chen, W., Ma, W., Ye, Q., & Liu, T.-Y. (2017). LightGBM: A highly efficient gradient boosting decision tree. *Advances in Neural Information Processing Systems 30*, 3146–3154. | CORE A* (CORE2023) | LightGBM |
| Kolassa, S. (2020). Why the "best" point forecast depends on the error or accuracy measure. *International Journal of Forecasting, 36*(1), 208–211. https://doi.org/10.1016/j.ijforecast.2019.02.017 | Q1 | Chọn thước đo |
| Kostenko, A. V., & Hyndman, R. J. (2006). A note on the categorization of demand patterns. *Journal of the Operational Research Society, 57*(10), 1256–1257. https://doi.org/10.1057/palgrave.jors.2602211 | Q1 (JORS: Q2 ở Management Science and Operations Research) | Ngưỡng ADI, CV² |
| Kourentzes, N., & Athanasopoulos, G. (2021). Elucidate structure in intermittent demand series. *European Journal of Operational Research, 288*(1), 141–152. https://doi.org/10.1016/j.ejor.2020.05.046 | Q1 | Hàng thất thường |
| Maes, J., & Van Wassenhove, L. N. (1988). Multi-item single-level capacitated dynamic lot-sizing heuristics: A general review. *Journal of the Operational Research Society, 39*(11), 991–1004. https://doi.org/10.1057/jors.1988.169 | Q1 (JORS: Q2 ở Management Science and Operations Research) | San tải |
| Makridakis, S., Spiliotis, E., & Assimakopoulos, V. (2022). M5 accuracy competition: Results, findings, and conclusions. *International Journal of Forecasting, 38*(4), 1346–1364. https://doi.org/10.1016/j.ijforecast.2021.11.013 | Q1 | M5, mốc so sánh |
| Montero-Manso, P., & Hyndman, R. J. (2021). Principles and algorithms for forecasting groups of time series: Locality and globality. *International Journal of Forecasting, 37*(4), 1632–1653. https://doi.org/10.1016/j.ijforecast.2021.03.004 | Q1 | Mô hình gộp |
| Munson, C. L., & Rosenblatt, M. J. (1998). Theories and realities of quantity discounts: An exploratory study. *Production and Operations Management, 7*(4), 352–369. https://doi.org/10.1111/j.1937-5956.1998.tb00129.x | Q1 | Bậc giá |
| Nikolopoulos, K., Syntetos, A. A., Boylan, J. E., Petropoulos, F., & Assimakopoulos, V. (2011). An aggregate–disaggregate intermittent demand approach (ADIDA) to forecasting: An empirical proposition and analysis. *Journal of the Operational Research Society, 62*(3), 544–554. https://doi.org/10.1057/jors.2010.32 | Q1 (JORS: Q2 ở Management Science and Operations Research) | Hàng thất thường |
| Özdamar, L., & Bozyel, M. A. (2000). The capacitated lot sizing problem with overtime decisions and setup times. *IIE Transactions, 32*(11), 1043–1057. https://doi.org/10.1080/07408170008967460 | Q1 (nay là IISE Transactions) | Lập lô có tăng ca |
| Panwalkar, S. S., & Iskander, W. (1977). A survey of scheduling rules. *Operations Research, 25*(1), 45–61. https://doi.org/10.1287/opre.25.1.45 | Q1 | Luật EDD |
| Prak, D., Teunter, R., & Syntetos, A. (2017). On the calculation of safety stocks when demand is forecasted. *European Journal of Operational Research, 256*(2), 454–461. https://doi.org/10.1016/j.ejor.2016.06.035 | Q1 | Tồn an toàn |
| Sahin, F., Narayanan, A., & Robinson, E. P. (2013). Rolling horizon planning in supply chains: Review, implications and directions for future research. *International Journal of Production Research, 51*(18), 5413–5436. https://doi.org/10.1080/00207543.2013.775523 | Q1 | Kế hoạch cuốn chiếu |
| Sridharan, V., Berry, W. L., & Udayabhanu, V. (1987). Freezing the master production schedule under rolling planning horizons. *Management Science, 33*(9), 1137–1149. https://doi.org/10.1287/mnsc.33.9.1137 | Q1 | Đóng băng kế hoạch |
| Syntetos, A. A., Boylan, J. E., & Croston, J. D. (2005). On the categorization of demand patterns. *Journal of the Operational Research Society, 56*(5), 495–503. https://doi.org/10.1057/palgrave.jors.2601841 | Q1 (JORS: Q2 ở Management Science and Operations Research) | Kiểu nhu cầu |
| Syntetos, A. A., Nikolopoulos, K., & Boylan, J. E. (2010). Judging the judges through accuracy-implication metrics: The case of inventory forecasting. *International Journal of Forecasting, 26*(1), 134–143. https://doi.org/10.1016/j.ijforecast.2009.05.016 | Q1 | Đánh giá theo hệ quả tồn kho |
| Tashman, L. J. (2000). Out-of-sample tests of forecasting accuracy: An analysis and review. *International Journal of Forecasting, 16*(4), 437–450. https://doi.org/10.1016/S0169-2070(00)00065-0 | Q1 | Điểm gốc dịch dần |
| Teunter, R. H., Syntetos, A. A., & Babai, M. Z. (2011). Intermittent demand: Linking forecasting to inventory obsolescence. *European Journal of Operational Research, 214*(3), 606–615. https://doi.org/10.1016/j.ejor.2011.05.018 | Q1 | Hàng thất thường (TSB) |
| Tomlin, B. (2009). Impact of supply learning when suppliers are unreliable. *Manufacturing & Service Operations Management, 11*(2), 192–209. https://doi.org/10.1287/msom.1070.0206 | Q1 | Tỷ lệ đúng hẹn |
| Trapero, J. R., Cardós, M., & Kourentzes, N. (2019). Empirical safety stock estimation based on kernel and GARCH models. *Omega, 84*, 199–211. https://doi.org/10.1016/j.omega.2018.05.004 | Q1 | Tồn an toàn thực nghiệm |
| Trigg, D. W. (1964). Monitoring a forecasting system. *Operational Research Quarterly, 15*(3), 271–274. https://doi.org/10.1057/jors.1964.48 | Tiền thân của JORS; JORS: Q1, Q2 ở Management Science and Operations Research | Tín hiệu theo dõi (hướng phát triển) |
| Vieira, G. E., Herrmann, J. W., & Lin, E. (2003). Rescheduling manufacturing systems: A framework of strategies, policies, and methods. *Journal of Scheduling, 6*(1), 39–62. https://doi.org/10.1023/A:1022235519958 | Q1 chỉ ở Engineering (miscellaneous); Q2 ở Management Science and Operations Research | Phương án khi có sự cố |
| Weber, C. A., Current, J. R., & Benton, W. C. (1991). Vendor selection criteria and methods. *European Journal of Operational Research, 50*(1), 2–18. https://doi.org/10.1016/0377-2217(91)90033-R | Q1 | Tiêu chí chọn nhà cung cấp |
| Whybark, D. C., & Williams, J. G. (1976). Material requirements planning under uncertainty. *Decision Sciences, 7*(4), 595–606. https://doi.org/10.1111/j.1540-5915.1976.tb00704.x | Q1 | Tồn an toàn hay thời gian đệm cho vật tư |
| Wickramasuriya, S. L., Athanasopoulos, G., & Hyndman, R. J. (2019). Optimal forecast reconciliation for hierarchical and grouped time series through trace minimization. *Journal of the American Statistical Association, 114*(526), 804–819. https://doi.org/10.1080/01621459.2018.1448825 | Q1 | Hòa hợp dự báo |

**Sách và văn bản pháp luật** (nguồn bổ sung):

- Horngren, C. T., Datar, S. M., & Rajan, M. V. (2015). *Cost accounting: A managerial emphasis* (15th ed.). Pearson.
- Jacobs, F. R., Berry, W. L., Whybark, D. C., & Vollmann, T. E. (2011). *Manufacturing planning and control for supply chain management* (6th ed.). McGraw-Hill.
- Pinedo, M. L. (2016). *Scheduling: Theory, algorithms, and systems* (5th ed.). Springer.
- Silver, E. A., Pyke, D. F., & Thomas, D. J. (2017). *Inventory and production management in supply chains* (4th ed.). CRC Press.
- Quốc hội. (2019). *Bộ luật Lao động* số 45/2019/QH14, Điều 98 và Điều 107.
- Chính phủ. (2020). *Nghị định 145/2020/NĐ-CP* quy định chi tiết và hướng dẫn thi hành một số điều của Bộ luật Lao động về điều kiện lao động và quan hệ lao động, Điều 59.

Danh mục này có sẵn ở dạng BibTeX để đưa vào Zotero, Mendeley hoặc LaTeX: [THAM_KHAO.bib](THAM_KHAO.bib).
DOI, tập, số và trang của các bài trong đó được đối chiếu với Crossref ngày 24/12/2026.

### 7.2 Tài liệu của bài báo PPC-WLS mà sản phẩm dựa vào

Bài báo trích dẫn 18 tài liệu. Sản phẩm dựa vào các tài liệu sau, đều đã có ở mục 7.1 hoặc dưới đây: [3] Athanasopoulos và cộng sự (2017), EJOR;
[4] Babai, Boylan và Rostami-Tabar (2022), IJPR; [5] Hewamalage và cộng sự (2023), DMKD; [6] Hyndman và cộng sự (2011), CSDA; [7] Jia, Schrotenboer và Chen (2025),
Transportation Science; [8] Ke và cộng sự (2017), NeurIPS; [9] Makridakis và cộng sự (2022), IJF; [15] Syntetos, Boylan và Croston (2005), JORS;
[17] Wickramasuriya và cộng sự (2019), JASA. Theo SJR 2025, hạng cao nhất của các tạp chí này đều là Q1; JORS là Q2 ở ngành Management Science and
Operations Research. NeurIPS là CORE A* (CORE2023).

- Babai, M. Z., Boylan, J. E., & Rostami-Tabar, B. (2022). Demand forecasting in supply chains: A review of aggregation and hierarchical approaches.
  *International Journal of Production Research, 60*(1), 324–348. https://doi.org/10.1080/00207543.2021.2005268 (Q1)
- Jia, M., Schrotenboer, A. H., & Chen, F. (2025). Scenario predict-then-optimize for data-driven online inventory routing. *Transportation Science, 59*(5),
  1032–1056. https://doi.org/10.1287/trsc.2024.0613 (Q1)

Các tài liệu còn lại của bài báo ([1], [2], [10]–[14], [16], [18]) nói về bài toán gần đó: hàng gián đoạn, phụ tùng, sản phẩm mới. Sản phẩm không dựa vào
chúng cho quyết định nào.

### 7.3 Kết quả tra hạng (24/12/2026)

scimagojr.com chặn truy cập tự động, nên số SJR được đọc qua bản trang Scimago mà công cụ tìm kiếm đã lưu. Mỗi dòng có liên kết đến trang của
tạp chí; nhóm nên mở lại một lần trên trình duyệt để xác nhận. Hạng CORE đọc trực tiếp trên portal.core.edu.au.

| Tạp chí | SJR 2025 | Hạng cao nhất | Ghi chú |
|---|---|---|---|
| [European Journal of Operational Research](https://www.scimagojr.com/journalsearch.php?q=22489&tip=sid) | 2,373 | Q1 | Q1 ở cả năm ngành |
| [International Journal of Forecasting](https://www.scimagojr.com/journalsearch.php?q=22706&tip=sid) | 2,272 | Q1 |  |
| [Journal of the Operational Research Society](https://www.scimagojr.com/journalsearch.php?q=22236&tip=sid) | 0,831 | Q1 | Q1 ở Modeling and Simulation, Management Information Systems; **Q2** ở Management Science and Operations Research (Q1 năm 2022–2024), Strategy and Management, Statistics, Probability and Uncertainty |
| [Journal of Scheduling](https://www.scimagojr.com/journalsearch.php?q=19294&tip=sid) | 0,671 | Q1 | Q1 chỉ ở Engineering (miscellaneous); **Q2** ở Management Science and Operations Research (2020–2025), Artificial Intelligence, Software |
| [Management Science](https://www.scimagojr.com/journalsearch.php?q=21307&tip=sid) | 6,428 | Q1 | Hạng 1/231 ở Management Science and Operations Research |
| [Operations Research](https://www.scimagojr.com/journalsearch.php?q=22238&tip=sid) | 3,759 | Q1 |  |
| [Manufacturing & Service Operations Management](https://www.scimagojr.com/journalsearch.php?q=21789&tip=sid) | 4,661 | Q1 |  |
| [Production and Operations Management](https://www.scimagojr.com/journalsearch.php?q=22405&tip=sid) | 3,612 | Q1 |  |
| [Journal of Operations Management](https://www.scimagojr.com/journalsearch.php?q=19169&tip=sid) | 5,334 | Q1 |  |
| [International Journal of Production Research](https://www.scimagojr.com/journalsearch.php?q=27656&tip=sid) | 2,215 | Q1 |  |
| [IISE Transactions (trước là IIE Transactions)](https://www.scimagojr.com/journalsearch.php?q=21100794597&tip=sid) | 0,893 | Q1 | Hạng là của tên mới |
| [Omega](https://www.scimagojr.com/journalsearch.php?q=21915&tip=sid) | 2,428 | Q1 |  |
| [Decision Sciences](https://www.scimagojr.com/journalsearch.php?q=21926&tip=sid) | 1,204 | Q1 |  |
| [Annual Reviews in Control](https://www.scimagojr.com/journalsearch.php?q=27843&tip=sid) | 3,687 | Q1 |  |
| [The International Journal of Logistics Management](https://www.scimagojr.com/journalsearch.php?q=19700201449&tip=sid) | 2,113 | Q1 |  |
| [Management Accounting Research](https://www.scimagojr.com/journalsearch.php?q=12277&tip=sid) | 1,625 | Q1 |  |
| [Transportation Science](https://www.scimagojr.com/journalsearch.php?q=20910&tip=sid) | 2,371 | Q1 |  |
| [Journal of the American Statistical Association](https://www.scimagojr.com/journalsearch.php?q=12094&tip=sid) | 3,790 | Q1 |  |
| [The American Statistician](https://www.scimagojr.com/journalsearch.php?q=13631&tip=sid) | 0,867 | Q1 |  |
| [Computational Statistics & Data Analysis](https://www.scimagojr.com/journalsearch.php?q=28461&tip=sid) | 0,926 | Q1 |  |
| [Data Mining and Knowledge Discovery](https://www.scimagojr.com/journalsearch.php?q=13579&tip=sid) | 1,200 | Q1 |  |
| NeurIPS (Advances in Neural Information Processing Systems) | – | CORE A* | [CORE2023](https://portal.core.edu.au/conf-ranks/?search=Neural+Information+Processing&by=all&source=CORE2023), cũng A* ở CORE2021 và CORE2018 |

Hai tạp chí chỉ đạt Q1 ở ngành phụ: JORS và Journal of Scheduling. Nếu khoa tính hạng theo ngành Management Science and Operations Research
thì hai tạp chí này là Q2. Q2 vẫn thỏa tiêu chí ở mục 1. Operational Research Quarterly (Trigg, 1964) là tên cũ của JORS, không có hạng riêng.

## 8. Hướng phát triển có cơ sở lý thuyết

- **Hàng thất thường**: thêm SBA hoặc TSB (Syntetos, Boylan và Croston, 2005; Teunter, Syntetos và Babai, 2011), hoặc gộp rồi tách như ADIDA
  (Nikolopoulos và cộng sự, 2011). Việc này cần sửa hiến chương, vì hiến chương hiện chỉ cho hai phương pháp.
- **Thời gian đệm cho vật tư**: khi rủi ro chủ yếu là giao trễ, Whybark và Williams (1976) cho thấy đặt sớm hơn vài ngày tốt hơn giữ thêm tồn.
  Số ngày đệm có thể tính từ phân phối số ngày trễ của từng nhà cung cấp.
- **Tín hiệu theo dõi** cho kỳ đang chạy (Trigg, 1964): báo khi sai số cộng dồn lệch hẳn về một phía.
- **Chính sách chọn lọc** của bài báo (mục 3.6) khi có nhiều sản phẩm cùng kiểu nhu cầu.
- **Lập lô tối ưu** bằng quy hoạch nguyên hỗn hợp thay cho heuristic (Karimi và cộng sự, 2003), nếu quy mô cho phép.
