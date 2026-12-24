# Bằng chứng kiểm tra

**Ngày**: 2026-12-24. **Môi trường**: Frappe 16.56, ERPNext 16.54, Python 3.14.2, site cô lập `led-plan-demo.localhost`, dữ liệu tổng hợp
`SYN-SO-20270101-v2`. Ngày demo: 24-12-2026. Chưa có commit nào; mọi thay đổi nằm trong nhánh làm việc `011-planning-depth`.

## Lệnh và kết quả

| Kiểm tra | Lệnh | Kết quả |
|---|---|---|
| Thuật toán | `python -m unittest led_planning.tests.test_engine` | 44/44 đạt (Feature 010: 27) |
| Tích hợp, quyền, giá thành | `python scripts/demo_site.py test` | 24/24 đạt, mỗi test tự hoàn tác (Feature 010: 17) |
| Trọn luồng bằng chuột, ba người dùng | `python specs/011-planning-depth/browser/journey.py THƯ_MỤC` | 15/15 bước, không có lỗi JavaScript |
| NFR-001 quy mô | `python specs/011-planning-depth/checks/scale.py` | 37,2 giây cho 200 sản phẩm × 91 ngày (giới hạn 120) |
| NFR-002 nâng cấp | `checks/upgrade.py` trước và sau `migrate` | Đạt, xem dưới |
| NFR-003 đồng thời | `python specs/011-planning-depth/checks/concurrency.py` | Đạt, xem dưới |
| Nạp lại dữ liệu | `restore history` rồi `seed` | Đạt, khoảng 1 phút; không còn chứng từ Repost Item Valuation chờ xử lý |

Test mới trên site: tồn an toàn theo cách tính của kế hoạch; lô sau san tải không vượt giờ máy ngày nào; vật tư giữ tồn an toàn, giá theo bậc và
tỷ lệ đúng hẹn đo được; hao hụt và chi phí thêm đọc đúng từ Stock Entry; theo dõi trong kỳ đúng với Sales Order và không sửa kế hoạch; lý do sửa tay
nằm trong dòng thời gian; quyền của hai hàm mới.

## Yêu cầu phi chức năng

**NFR-001.** 140 sản phẩm bán đều và 60 sản phẩm theo dự án, 1.096 ngày lịch sử, 2.600 lô, 12 máy, 40 vật tư. Dự báo PPC-WLS kèm sai số của cả
hai phương pháp 36,6 giây; lô 0,0 giây; san tải 0,3 giây; vật tư 0,0 giây. Khi máy quá nhỏ (33.000 giờ thiếu), san tải mất 5,9 giây, tổng 43,5 giây.
Chưa đo phần đọc Sales Order và ghi bảng con của 200 sản phẩm vào ERPNext.

**NFR-002.** Trên bản sao dữ liệu Feature 010 (3 kế hoạch: 1 đang chạy, 1 đã duyệt, 1 nháp; 42/39/39 lô) chạy `migrate`:

- không lỗi; patch đặt cả ba kế hoạch về cách tính tồn an toàn "số ngày bán";
- `PLANS 3 CHANGED []`: tổng của kế hoạch, từng sản phẩm, từng lô, từng vật tư không đổi;
- ba người dùng mở được cả ba kế hoạch, xem Điều hành sản xuất và Giá thành không có thông báo lỗi; năm nguyên nhân cộng đúng;
- kế hoạch nháp tính lại được (2.639 so với 2.654 trước đó, khác vì dự báo và quy tắc mới), rồi được hoàn tác.

Lần chạy này làm trước khi thêm giới hạn 28 ngày của san tải. Giới hạn đó không đổi DocType hay patch.
Bản sao dữ liệu cũ: `verification/plan010-runtime-backup-20261224-112421/` (ngoài Git).

**NFR-003.** Duyệt Quý 2/2027, rồi bốn tiến trình cùng bắt đầu trong một giây: hai tiến trình tạo Lệnh sản xuất, hai tạo Đơn mua hàng.
Kết quả 38 và 0 Lệnh sản xuất, 17 và 0 Đơn mua hàng; tổng số chứng từ mới đúng bằng số lô và số đơn được liên kết. Khóa dòng của kế hoạch
(`SELECT … FOR UPDATE`) làm tiến trình thứ hai chờ, rồi không còn gì để tạo. Dữ liệu demo được trả lại sau đó.

**NFR-004, NFR-005.** Lý do của tồn đầu kỳ và nhà cung cấp nằm trong dòng thời gian (test và ảnh `docs/images/24-timeline.png`). Mỗi số mới có cách
tính trên trang: z × σ của tồn an toàn, ADI và CV² của kiểu nhu cầu, "đo được, N lần nhận hàng" hay "nhập tay", bậc giá và giá niêm yết, công thức tồn cuối kỳ.

## Tiêu chí thành công

| Tiêu chí | Kết quả |
|---|---|
| SC-005 không lô trễ hoặc báo giờ thiếu | Đạt. Mô phỏng hôm nay: 0 lô trễ ở cả ba kế hoạch. Quý 4/2026 báo thiếu 28,4 giờ, Quý 1/2027 thiếu 137,2 giờ lúc lập kế hoạch |
| SC-006 tồn an toàn của Industrial lớn hơn tính theo ngày bán | **Đạt 2 trong 3**. Quý 1/2027: 17,1 ngày so với 3,9 và 4,2. Quý 2/2027: 12,7 so với 5,1 và 7,7. Quý 4/2026: 8,7 ngày, thấp hơn 12W (9,5 ngày) |
| SC-007 năm nguyên nhân cộng đúng | Đạt. 41 lô của Quý 4/2026, sai lệch lớn nhất 5 × 10⁻¹⁰ ₫ |
| SC-008 bằng chứng NFR-001 đến 003 | Đạt, mục trên |

Giờ thiếu của Quý 1/2027 nằm hết ở các ngày trước 24/12: lô làm sớm trước Tết chồng với lô Quý 4 trên Final Assembly Bench 2 và Electrical Test Bench 2.
Dữ liệu demo coi các ngày đó đã làm xong (`seed.py` ghi giờ làm không giới hạn giờ máy), nên mô phỏng từ hôm nay không còn phần tồn đọng.

## Sai số dự báo (WAPE, 84 ngày gần nhất đã biết của mỗi kế hoạch)

| Kế hoạch | Sản phẩm | Kiểu nhu cầu (ADI; CV²) | Theo ngày PPC-WLS / Naive | Theo tuần PPC-WLS / Naive |
|---|---|---|---|---|
| Quý 4/2026 | Downlight 9W | Đều (1,05; 0,48) | **41,6%** / 59,7% | **19,9%** / 34,9% |
| | Downlight 12W | Dao động (1,07; 0,79) | **48,7%** / 70,4% | **24,4%** / 36,0% |
| | Industrial Custom | Thất thường (6,40; 0,68) | 351,8% / **213,0%** | 259,3% / **145,7%** |
| Quý 1/2027 | Downlight 9W | Đều (1,05; 0,47) | **44,9%** / 60,8% | **21,5%** / 24,6% |
| | Downlight 12W | Dao động (1,08; 0,72) | **50,1%** / 70,8% | 24,1% / **15,7%** |
| | Industrial Custom | Thất thường (7,45; 0,62) | 354,7% / **252,0%** | 223,1% / **148,0%** |
| Quý 2/2027 | Downlight 9W | Đều (1,04; 0,43) | **44,6%** / 56,2% | **19,7%** / 22,6% |
| | Downlight 12W | Dao động (1,09; 0,62) | 44,6% / **43,1%** | **26,4%** / 27,3% |
| | Industrial Custom | Thất thường (7,02; 0,64) | 257,7% / **109,3%** | 141,3% / **100,0%** |

Sai số cao hơn nhiều so với Feature 010 (1–10% cho downlight), vì dữ liệu mới có nhiễu, Tết và đơn lớn như thực tế. Với downlight, PPC-WLS
tốt hơn ở 5 trong 6 trường hợp, cả theo ngày lẫn theo tuần. Sai số theo tuần bằng khoảng một nửa theo ngày.

**Phát hiện: PPC-WLS kém với hàng thất thường.** Với Industrial Custom, Seasonal Naive tốt hơn ở cả ba kế hoạch. PPC-WLS dự báo cao hơn số bán
giả lập của cả quý (bộ sinh dữ liệu có sẵn đến 30/06/2027, hệ thống chưa thấy phần tương lai): Quý 4/2026 702 so với 206 (3,4 lần), Quý 1/2027
525 so với 266 (2,0 lần), Quý 2/2027 443 so với 340 (1,3 lần). Theo dõi trong kỳ cũng thấy: đến 23/12 dự báo 639, thực tế đặt 151 (−76%).
Seasonal Naive thì cho 0 ở nhiều tuần. Hiến pháp chỉ cho hai phương pháp,
nên việc thêm cách khác (ví dụ trung bình theo tỷ lệ đơn kiểu SBA) hoặc chuyển loại hàng này sang làm theo đơn là quyết định của chủ dự án.
**Quyết định ngày 2026-12-24**: chủ dự án viết "Giữ cảnh báo". Hai phương pháp giữ nguyên; trang cảnh báo hàng gián đoạn và thất thường, và
hướng dẫn lập kế hoạch theo tổng tuần, tổng kỳ.

## Tồn an toàn, san tải, mua hàng

| Kế hoạch | Tồn an toàn 9W / 12W / Industrial | Làm sớm | Giờ thiếu | Mua hàng |
|---|---|---|---|---|
| Quý 4/2026 | 66 / 93 / 66 | 293 đơn vị | 28,4 giờ | 665.203.250 ₫; vỏ nhôm mua lên bậc 1.000 (38.712,5 ₫ thay 40.750 ₫); bù tồn an toàn cho 12 vật tư |
| Quý 1/2027 | 46 / 51 / 99 | 199 | 137,2 | 584.002.500 ₫ |
| Quý 2/2027 | 56 / 83 / 62 | 63 | 0 | 560.045.000 ₫; tỷ lệ đúng hẹn đo được cho Viet LED (91,3%) và Hanoi (100%); vật tư nhôm mua của Dong Nai vì Binh Duong (83,3%) và Saigon (88,9%) đo được dưới 90% |

Tỷ lệ đúng hẹn đo được trên 365 ngày đến 24/12: Viet LED 91,3% (23 lần nhận), Saigon 88,9% (18), Binh Duong 83,3% (18), Hanoi 100% (11).
Hai kế hoạch đã duyệt lập ngày 01/07 và 01/10, khi chưa có đủ 10 lần nhận hàng, nên dùng số nhập tay.

## Lỗi tìm thấy khi kiểm tra và đã sửa

| Lỗi | Cách sửa |
|---|---|
| Lô sau san tải là bản sao, nên sản lượng từng ngày không theo lịch đã san | San tải sửa thẳng đối tượng lô |
| `lines` là từ khóa của MariaDB | Đổi tên cột tạm |
| Hai phiếu nhập cùng một phút làm ERPNext xếp hàng định giá lại kho | Mỗi phiếu một phút riêng, đếm chung cho mọi lần nhập |
| Lô Quý 1 được san trước hôm nay nhưng dữ liệu demo không bắt đầu chúng; mô phỏng dồn một tháng việc vào hôm nay, 25 lô trễ ở Quý 1 và 18 ở Quý 2 | `seed.py` bắt đầu cả lô quý sau đã đến ngày làm |
| Hàng giao trễ bị kéo về ngày đầu tiên được xét, nên mọi nhà cung cấp đo được 100% | Hàng về vào ngày hẹn cộng số ngày trễ; trễ tính cho từng dòng; dòng chưa đến hạn thì để mở |
| Bảng "Kỳ này đến nay" quá rộng, cột đề xuất bị khuất | Tiêu đề cột được xuống dòng |
| Test ngày lễ đầu tiên dùng chu kỳ đều, mô hình học được mà không cần lịch | Khoảng cách ngày lễ không đều |

## Đối chiếu với spec

FR-012 đến FR-021, BR-008 đến BR-015, NFR-001 đến NFR-005 đều đã có trong sản phẩm. Thay đổi so với bản duyệt:

- BR-009 thêm giới hạn: một lô không làm sớm hơn 28 ngày trước ngày làm đầu tiên của nó. Phần còn lại báo là giờ thiếu. Cần chủ dự án xem khi nghiệm thu.
- NFR-002 được viết lại cho đúng: tính lại kế hoạch nháp cũ cho số mới; số đã lưu không đổi.
- Đổi cách tính tồn an toàn không có ô lý do; thay đổi này nằm trong lịch sử phiên bản của Frappe (NFR-004).

## Chưa kiểm tra và giới hạn

- Chưa thử nâng cấp từ dữ liệu của các bản 001 đến 009, kể cả `lmd.localhost`.
- Chưa đo thời gian đọc và ghi ERPNext của kế hoạch 200 sản phẩm.
- Tồn an toàn theo mức phục vụ giả định sai số phân phối chuẩn; với hàng thất thường chỉ là ước lượng thô.
- San tải chỉ dùng máy ghi trên BOM. Lượng đặt tối thiểu áp cho từng đợt: Quý 2/2027 đặt chip 3030 hai lần 2.000 cái (cần 555 và 97) vì nhu cầu
  rơi vào hai tháng; phần dư được dùng cho tháng sau.
- Dữ liệu demo ghi giờ làm của các ngày đã qua mà không giới hạn giờ máy, cũng không ghi chi phí tăng ca ngầm đó.
- Mỗi nhà cung cấp mới có 11–23 lần nhận hàng; tỷ lệ đo được còn dao động nhiều.
- Theo dõi trong kỳ coi đơn đã đặt là đã bán, vì hệ thống không theo dõi giao hàng.
