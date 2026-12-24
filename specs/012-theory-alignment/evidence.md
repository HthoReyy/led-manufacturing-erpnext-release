# Bằng chứng kiểm tra

**Ngày**: 2026-12-24. **Môi trường**: Frappe 16.56.0, ERPNext 16.54.0, Python 3.14.2, site cô lập `led-plan-demo.localhost`, dữ liệu tổng hợp
`SYN-SO-20270101-v2`, nạp lại bằng `seed.py` của Feature 012. Ngày demo: 24-12-2026. Nhánh `012-theory-alignment`, tạo từ `011-planning-depth`
(`c7dd6e9`). Commit cục bộ ngày 2026-12-24 theo yêu cầu của chủ dự án, chưa push. Mọi lệnh dưới đây chạy trên mã của commit này.

## Lệnh và kết quả

| Kiểm tra | Lệnh | Kết quả |
|---|---|---|
| Thuật toán | `python -m unittest led_planning.tests.test_engine` | 51/51 đạt (Feature 011: 44) |
| Tích hợp, quyền, giá thành | `python scripts/demo_site.py test` | 25/25 đạt, mỗi test tự hoàn tác (Feature 011: 24) |
| Trọn luồng bằng chuột, ba người dùng | `python specs/012-theory-alignment/browser/journey.py THƯ_MỤC` | 15/15 bước, không có lỗi JavaScript, 34 giây; sau sửa lỗi ngày 24/12 (mục dưới): 16/16 |
| NFR-001 quy mô | `python specs/012-theory-alignment/checks/scale.py` | 49,5 giây cho 200 sản phẩm × 91 ngày (giới hạn 120) |
| NFR-002 nâng cấp | `checks/upgrade.py` trên dữ liệu Feature 011, trước và sau `migrate` | Đạt, xem dưới |
| NFR-003 đồng thời | `python specs/012-theory-alignment/checks/concurrency.py` | Đạt, xem dưới |
| SC-010 giá đơn mua | Duyệt Quý 2/2027, tạo đơn mua với từng vai trò, rồi hoàn tác | Đạt, xem dưới |
| Nạp lại dữ liệu | `restore history` rồi `seed` | Đạt, khoảng 1 phút; không còn chứng từ Repost Item Valuation chờ xử lý |

Unit test mới hoặc viết lại: sai số hiệu chỉnh không thấy giai đoạn kiểm chứng; sai số 14 ngày là WAPE của các lần xem xét hằng tuần; công thức (5)
co phân vị của sản phẩm về nhóm; dự báo đã cao hơn nhu cầu thì tồn an toàn 0; sai số của Seasonal Naive chỉ lấy ở 12 thời điểm hiệu chỉnh; lô chỉ
làm sớm trong số ngày mà chi phí giữ hàng cho phép; giờ thiếu chỉ tính phần việc còn lại ở cuối; số ngày làm sớm so tăng ca với giữ hàng; chi phí
giữ phần mua thêm có thể lớn hơn lợi của bậc giá; tăng ca trong giới hạn luật theo ngày và theo tháng.

Test mới và sửa trên site: người tạo đơn không có quyền permlevel 1 nhận đúng bậc giá của kế hoạch (chip 3030 với 4.000, 6.000 và 12.000 cái);
mỗi dòng đơn mua có số lượng, giá và giá niêm yết của kế hoạch; tăng ca 4,5 giờ trên máy 8 giờ bị từ chối, 4 giờ thì được; lô đã làm xong
không bị dời ngày.

Hành trình trình duyệt kiểm thêm các chữ trên trang: "nhu cầu 14 ngày; theo ngày", "theo công thức (5) của bài báo PPC-WLS",
"Tồn an toàn cho mức phục vụ 98%", "Phân vị 98%", "chi phí giữ hàng (20%/năm)", "tính như 10 lần giao hàng", "chi phí giữ phần mua thêm".
Mười ảnh trong `docs/images/` lấy từ lần chạy này. Ảnh `13-responses.png` có dòng giới hạn tăng ca dưới ô giờ tăng ca.

## Yêu cầu phi chức năng

**NFR-001.** 200 sản phẩm (79 dao động, 61 đều, 58 thất thường, 1 gián đoạn, 1 chưa rõ), 2.600 lô, 160 dòng vật tư. Dữ liệu 0,3 giây; dự báo
PPC-WLS kèm sai số của cả hai phương pháp 48,8 giây; lô 0,0 giây; san tải 0,3 giây (làm sớm 24.088 đơn vị, không thiếu giờ); vật tư 0,0 giây.
Tổng 49,5 giây, chậm hơn Feature 011 (37,2 giây), chủ yếu ở phần dự báo (011: 36,6 giây). Nhóm 79 sản phẩm dao động dùng được phần nhóm của
công thức (5). Chưa đo phần đọc Sales Order và ghi bảng con của 200 sản phẩm vào ERPNext.

**NFR-002.** Trên bản sao dữ liệu Feature 011 (`before012`, 3 kế hoạch: 1 đang chạy, 1 đã duyệt, 1 nháp) chạy `migrate`:

- trước `migrate` chưa có cột `holding_rate`; `migrate` chạy patch `v012_holding_rate`, không lỗi, 6 giây;
- `PLANS 3 CHANGED []`: tổng của kế hoạch, từng sản phẩm, từng lô, từng vật tư không đổi; cả ba kế hoạch có chi phí giữ hàng 20%;
- ba người dùng mở được cả ba kế hoạch, xem Điều hành sản xuất và Giá thành không có thông báo lỗi; năm nguyên nhân cộng đúng ở 41, 39 và 38 lô;
- kế hoạch nháp tính lại được theo quy tắc mới: 2.299 đơn vị (011 lưu 2.428), rồi được hoàn tác. Trên dữ liệu demo nạp lại thì là 2.370,
  vì hai quý trước làm số lượng khác nên tồn đầu kỳ khác.

Dữ liệu demo được trả lại sau đó.

**NFR-003.** Duyệt Quý 2/2027, rồi bốn tiến trình cùng bắt đầu: hai tạo Lệnh sản xuất, hai tạo Đơn mua hàng. Kết quả 39 và 0 Lệnh sản xuất,
17 và 0 Đơn mua hàng. Số chứng từ mới đúng bằng số lô (39) và số Đơn mua mà kế hoạch liên kết (17); mọi dòng vật tư cần mua đều có đơn.
Dòng chip 5050 có tồn đủ nên không cần đơn. Dữ liệu demo được trả lại sau đó.

**Đính chính (Feature 013).** Phép thử này chưa đủ: mỗi tiến trình khóa kế hoạch trước khi đọc bất cứ gì. Nếu yêu cầu đã đọc dữ liệu trước khi khóa thì vẫn tạo trùng cả
17 Đơn mua hàng và 39 Lệnh sản xuất. Lỗi được sửa và thử lại ở [Feature 013](../013-team-release/evidence.md).

**NFR-005.** Trang hiện công thức (5) với từng số (phân vị của sản phẩm, của nhóm, trọng số, số thời điểm), sai số 14 ngày của cả hai phương pháp,
chi phí giữ hàng khi so nhà cung cấp, cách tính tỷ lệ đúng hẹn ("nhập tay a%, k/n lần giao đúng hạn") và giới hạn tăng ca. Xem các chữ mà hành trình
kiểm ở trên.

## Tiêu chí thành công

| Tiêu chí | Kết quả |
|---|---|
| SC-009 mọi quy tắc có nguồn hoặc nhãn giả định | Đạt. Mục 3 của `docs/CO_SO_LY_THUYET.md` ghi mã BR-001 đến BR-016 cạnh từng quyết định, kèm nguồn và trạng thái |
| SC-010 tổng đơn mua nháp bằng tiền mua của kế hoạch | Đạt với cả hai vai trò, xem dưới |
| SC-011 bằng chứng NFR-001 đến NFR-003 | Đạt, mục trên |

**SC-010.** Quý 2/2027, 17 đơn mua nháp, mỗi lần một vai trò, rồi hoàn tác:

| Người tạo | Quyền permlevel 1 của Purchase Order | Ignore Pricing Rule trên đơn | Tổng tiền hàng | Tiền mua của kế hoạch |
|---|---|---|---|---|
| `muahang@led.example` | Có | Giữ 1 | 531.333.000 ₫ | 531.333.000 ₫ |
| `quanly@led.example` | Không | Frappe đặt lại 0, ERPNext áp quy tắc giá | 531.333.000 ₫ | 531.333.000 ₫ |

Với người quản lý, ERPNext áp quy tắc 5% của tản nhiệt nhôm lên giá niêm yết 37.250 ₫, ra 35.387,5 ₫, đúng giá bậc của kế hoạch. Test
`test_approval_creates_each_draft_once` cũng kiểm tổng này với người quản lý.

## Số liệu trước và sau

Cùng lịch sử bán và cùng dự báo, nên dự báo và WAPE theo ngày, theo tuần không đổi so với `specs/011-planning-depth/evidence.md`.

| Kế hoạch | Sản lượng | Tiền mua | Làm sớm | Giờ thiếu lúc lập |
|---|---|---|---|---|
| Quý 4/2026 | 2.787 (011: 2.873) | 646.139.000 ₫ (665.203.250 ₫) | 277 (293) | 0 (28,4) |
| Quý 1/2027 | 2.647 (2.632) | 585.558.000 ₫ (584.002.500 ₫) | 323 (199) | 57,2: Final Assembly Bench 2 37,7; Electrical Test Bench 2 18,5; Driver Assembly Bench 1 1,0 (137,2) |
| Quý 2/2027, nháp | 2.370 (2.428) | 531.333.000 ₫ (560.045.000 ₫) | 45 (63) | 0 (0) |

Giờ thiếu của Quý 1/2027 giảm do ba thay đổi cùng lúc: làm sớm được xa hơn 28 ngày, giờ thiếu đếm một lần, và Quý 4 làm ít hơn. Chưa tách riêng
phần của từng thay đổi.

Số ngày làm sớm tối đa (BR-009, chi phí giữ hàng 20%, phụ trội 50%):

| Sản phẩm | Module LED | Bộ nguồn | Lắp ráp cuối | Kiểm điện | Đóng gói |
|---|---|---|---|---|---|
| Downlight 9W | 27 | 27 | 64 | 56 | 14 |
| Downlight 12W | 27 | 27 | 61 | 57 | 14 |
| Industrial Custom | 33 | 20 | 82 | 74 | 18 |

Ví dụ Downlight 9W ở máy lắp ráp cuối: tăng ca 19 phút × 60.000 ₫/giờ × 50% = 9.500 ₫ một đơn vị; giữ một đơn vị giá chuẩn 269.400 ₫ tốn
269.400 × 20% / 365 = 147,6 ₫ một ngày; 9.500 / 147,6 = 64 ngày.

**Tồn an toàn và sai số 14 ngày** (mức phục vụ 95%; số ngày bán = tồn an toàn / dự báo trung bình một ngày):

| Kế hoạch | Sản phẩm | Kiểu nhu cầu | Tồn an toàn 012 (011) | Số ngày bán 012 (011) | WAPE 14 ngày PPC-WLS / Naive |
|---|---|---|---|---|---|
| Quý 4/2026 | Downlight 9W | Đều | 42 (66) | 3,3 (5,2) | **17,0%** / 26,5% |
| | Downlight 12W | Dao động | 57 (93) | 5,8 (9,5) | 27,7% / **20,8%** |
| | Industrial Custom | Thất thường | 40 (66) | 5,3 (8,7) | 213,5% / **150,0%** |
| Quý 1/2027 | Downlight 9W | Đều | 52 (46) | 4,4 (3,9) | **16,4%** / 18,7% |
| | Downlight 12W | Dao động | 63 (51) | 5,2 (4,2) | 20,3% / **18,8%** |
| | Industrial Custom | Thất thường | 10 (99) | 1,7 (17,1) | 191,2% / **101,6%** |
| Quý 2/2027 | Downlight 9W | Đều | 33 (56) | 3,0 (5,1) | **15,8%** / 21,9% |
| | Downlight 12W | Dao động | 39 (83) | 3,6 (7,7) | **22,3%** / 24,7% |
| | Industrial Custom | Thất thường | 0 (62) | 0 (12,7) | 135,0% / **104,4%** |

Theo đúng thước đo của bài báo (WAPE trên P = 14 ngày), PPC-WLS tốt hơn Seasonal Naive ở 4 trong 6 trường hợp downlight: cả ba lần với 9W,
một trong ba lần với 12W. Với Industrial Custom, Seasonal Naive tốt hơn ở cả ba kế hoạch, như Feature 011 đã thấy theo ngày và theo tuần.

Sai số 14 ngày tại 12 thời điểm hiệu chỉnh của Quý 2/2027 (nhu cầu − dự báo, đã xếp):

| Sản phẩm | Sai số | Phân vị 95% |
|---|---|---|
| Downlight 12W | −35,2; −33,8; −26,9; −23,6; −19,4; −18,6; −17,7; −2,3; −0,9; 9,5; 11,1; 72,9 | 38,9 |
| Downlight 9W | −45,9; −34,2; −33,8; −29,9; −26,1; −16,8; −11,5; 6,8; 8,9; 12,4; 12,4; 57,2 | 32,6 |
| Industrial Custom | −80,9; −59,2; −43,8; −42,9; −39,0; −36,1; −33,1; −32,0; −26,2; −24,6; −20,2; −16,8 | −18,7 |

Cả 12 sai số của Industrial Custom đều âm: dự báo luôn cao hơn nhu cầu, nên công thức (5) cho tồn an toàn 0. Với downlight, phân vị 95% của
12 điểm nằm giữa hai sai số lớn nhất, nên một lần bán vượt lớn quyết định phần lớn tồn an toàn (12W: 11,1 + 0,45 × (72,9 − 11,1) = 38,9).

**Mua hàng.** Quý 4/2026 mua tản nhiệt nhôm lên bậc 1.000: cần 966, làm tròn theo quy cách 20 là 980 × 37.250 = 36.505.000 ₫; mua 1.000 ×
35.387,5 = 35.387.500 ₫ cộng 13.573 ₫ chi phí giữ 20 cái thêm trong 35 ngày, vẫn rẻ hơn.

Tỷ lệ đúng hẹn ở Quý 2/2027 (BR-012):

| Nhà cung cấp | Nhập tay | Đúng hẹn / số lần giao | Ước lượng | Quy tắc 011 trên cùng dữ liệu |
|---|---|---|---|---|
| Viet LED Components | 95% | 21 / 24 | 89,7% | 87,5% |
| Hanoi Electronic Parts | 98% | 19 / 20 | 96,0% | 95,0% |
| Pearl Opto Import | 80% | chưa giao | 80,0% | 80% (nhập tay) |
| Saigon Industrial Materials | 93% | 16 / 18 | 90,4% | 88,9% |
| Binh Duong Metal Works | 91% | 18 / 18 | 96,8% | 100% |
| Dong Nai Express Supply | 99% | 10 / 10 | 99,5% | 100% |

Quý 2/2027 mua linh kiện điện tử của Hanoi, vật tư nhôm và thùng carton của Binh Duong, nhựa, dây và keo tản nhiệt của Saigon. Feature 011 mua nhôm
của Dong Nai vì Binh Duong đo được 83,3%. Phần lớn khác biệt này do dữ liệu nạp lại, không do quy tắc: việc trễ được rút ngẫu nhiên theo số Đơn mua,
và số đơn đổi khi nạp lại (dữ liệu 011: Binh Duong trễ 3 trong 18 lần; dữ liệu 012: 0 trong 18). Quy tắc mới đổi quyết định ở Saigon: 90,4% thay
vì 88,9%, nên được chọn. Saigon sát ngưỡng 90%; thêm một lần trễ nữa thì còn (930 + 1.600) / 29 = 87,2%.

## Lỗi tìm thấy khi rà soát và đã sửa

| Lỗi | Hậu quả | Cách sửa |
|---|---|---|
| Giờ thiếu bị đếm trùng trong san tải | Khi thử giới hạn theo chi phí, Quý 1/2027 báo Driver Assembly Bench 1 thiếu 627 giờ | Giờ thiếu tính một lần, sau khi san tải xong |
| Người tạo đơn không có quyền permlevel 1 thì Frappe đặt lại Ignore Pricing Rule, ERPNext trừ chiết khấu lần nữa | Đơn mua nháp của Quý 2/2027 thấp hơn kế hoạch 1.840.155 ₫ (1.040 tản nhiệt giá 33.618,12 thay vì 35.387,5 ₫) | Dòng đơn mua ghi giá niêm yết và chiết khấu; test với người quản lý |
| Hai bậc giá chip 3030 không có độ ưu tiên | ERPNext từ chối đơn từ 10.000 chip ("Multiple Price Rules exists with same criteria") với người không có quyền đó | `seed.py` đặt độ ưu tiên 1 và 2 theo mốc số lượng |
| `seed.py` ghi sổ lô làm sớm của Quý 1 sau lô Quý 4 | 24 chứng từ Repost Item Valuation chờ xử lý | Ghi sổ lô của hai quý theo một thứ tự ngày |
| Tăng ca nhập được đến 12 giờ mỗi ngày | Trái Điều 107 Bộ luật Lao động 2019 | BR-016: tối đa nửa ngày làm việc và 40 giờ mỗi tháng trên mỗi máy |
| `seed.py` tăng giá nhôm bằng cách ghi giá niêm yết bằng giá đã chiết khấu | Đơn mua lịch sử mất chiết khấu của bậc | Tăng giá niêm yết 18%, giữ chiết khấu |

**Sửa sau khi chủ dự án kiểm tra (24/12/2026).** Chủ dự án mở bước 3 của Quý 1/2027 và không thấy nút tạo đơn mua. Lý do: cả 79 dòng vật tư
đã có đơn (27 Đơn mua hàng: 14 đã gửi, 13 nháp), nên nút bị ẩn để không tạo trùng, nhưng trang không nói gì. Người không có quyền tạo đơn cũng chỉ thấy
chỗ trống. Bây giờ bước 2 và bước 3 ghi lý do: chưa duyệt, mọi lô hoặc mọi lần giao đã có đơn, hoặc người dùng không có quyền tạo. Hành trình trình duyệt
kiểm ba trường hợp: người mua hàng ở bước 2 thấy "Chỉ người lập kế hoạch và quản lý tạo được Lệnh sản xuất."; sau khi tạo đơn mua thấy "Mọi lần giao
đã có Đơn mua hàng."; quản lý sau khi tạo lệnh thấy "Mọi lô đã có Lệnh sản xuất." Kết quả 16/16 bước, không có lỗi JavaScript. Trường hợp người lập
kế hoạch ở bước 3 dùng cùng một hàm nhưng chưa được kiểm trên trình duyệt.

## Đối chiếu với spec

FR-022 đến FR-027, BR-008, BR-009, BR-010, BR-012, BR-013 định nghĩa lại, BR-016, NFR-001 đến NFR-003 và NFR-005 đều đã có trong sản phẩm.
Thay đổi so với bản đã duyệt trước đó:

- **SC-006 của Feature 011 không còn đúng** và được thay bằng kịch bản 3 của User Story 13. Tồn an toàn của Industrial Custom tính theo số ngày bán
  không còn lớn hơn của downlight ở kế hoạch nào (011: 2 trong 3), vì dự báo của nó đã cao hơn nhu cầu. Chủ dự án đồng ý ngày 2026-12-24:
  "Đồng ý bỏ SC-006, commit vào nhánh 012 đi".
- Giới hạn 28 ngày làm sớm của Feature 011 được thay bằng số ngày theo chi phí (bảng trên).
- NFR-002 dùng bản sao `checks/upgrade.py` của 012: thêm kiểm tra cột và giá trị `holding_rate`.

## Chưa kiểm tra và giới hạn

- Giới hạn tăng ca theo năm (200 giờ; 300 giờ với ngành điện tử khi báo Sở Lao động) chưa có. Một quý tối đa 120 giờ trên mỗi máy, nên nhiều quý
  liền có thể vượt giới hạn năm.
- Luật giới hạn giờ của người lao động; sản phẩm giới hạn theo máy, coi mỗi máy có tổ vận hành riêng.
- Chính sách chọn lọc của bài báo (chọn τ cho từng sản phẩm, co theo w = D/(D + 20)) không làm; người lập kế hoạch chọn mức phục vụ.
- Mười hai thời điểm cho ít thông tin về phân vị cao. Trong demo mỗi kiểu nhu cầu chỉ có một sản phẩm, nên phần nhóm chỉ được thử ở unit test
  và ở kiểm tra quy mô.
- Chi phí giữ hàng 20%, độ mạnh 10 lần giao của số nhập tay, ngưỡng đúng hẹn 90% là giả định của nhóm.
- Hạng tạp chí được tra ngày 24/12/2026 (mục 7.3 của `docs/CO_SO_LY_THUYET.md`): 21 tạp chí đều có hạng cao nhất Q1 trong SJR 2025; JORS và
  Journal of Scheduling là Q2 ở ngành Management Science and Operations Research; NeurIPS là CORE A* (CORE2023). scimagojr.com chặn truy cập
  tự động (HTTP 403), nên số SJR được đọc qua bản trang đã lưu của công cụ tìm kiếm, chưa mở trực tiếp; CORE được đọc trực tiếp (CHK202).
  Nơi đăng và hạng của bài báo PPC-WLS chưa biết, nên tài liệu không ghi hạng cho nó.
- Chưa thử nâng cấp từ dữ liệu của các bản 001 đến 009, kể cả `lmd.localhost`. Chưa đo thời gian đọc và ghi ERPNext của kế hoạch 200 sản phẩm.
- Dữ liệu demo ghi giờ làm của các ngày đã qua mà không giới hạn giờ máy, như Feature 011.
- Hai kế hoạch đã duyệt được `seed.py` tính trước khi có giới hạn tăng ca. Giới hạn này chỉ tác động khi có tăng ca, và dữ liệu demo không có sự cố
  sản xuất nào, nên số đã lưu không đổi. Tính lại kế hoạch nháp bằng mã cuối cho đúng các số đã lưu.
