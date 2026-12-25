# Hoạch định sản xuất đèn LED trên ERPNext v16

Sản phẩm khóa luận tốt nghiệp. App `led_planning` giúp một xưởng đèn LED lập kế hoạch cho một quý bán sắp tới ngay trong ERPNext, và trả lời năm câu hỏi:

| Bước | Câu hỏi |
|---|---|
| 1. Dự báo bán | Mỗi ngày bán bao nhiêu, cả kỳ bán bao nhiêu? |
| 2. Sản lượng | Cần sản xuất bao nhiêu, ngày nào làm bao nhiêu? |
| 3. Vật tư và nhà cung cấp | Mua gì, bao nhiêu, của ai, đặt ngày nào? |
| 4. Điều hành sản xuất | Máy hỏng, bảo trì hay thiếu người thì hàng có trễ không, nên đổi máy hay tăng ca? |
| 5. Giá thành lô | Lô này tốn bao nhiêu so với chuẩn, chênh lệch do đâu? |

![Trang Tổng quan](docs/images/1-overview.png)

> Dự án không có doanh nghiệp thật để khảo sát. Mọi giá, thời gian, nhà cung cấp và nhu cầu trong bản demo là **số liệu tổng hợp**, xem [DU_LIEU_DEMO.md](docs/DU_LIEU_DEMO.md).

## Chạy thử trên máy của bạn

Cần [Docker Desktop](https://www.docker.com/products/docker-desktop/) và [Git](https://git-scm.com/downloads). Chạy được trên Windows, macOS và Linux.

```sh
git clone https://github.com/HthoReyy/led-manufacturing-erpnext-release.git
cd led-manufacturing-erpnext-release
docker compose up -d
docker compose logs -f app      # đợi dòng "Sẵn sàng", rồi bấm Ctrl+C
```

Mở <http://localhost:18511> và chọn **Bảng kế hoạch**. Dữ liệu demo đã có sẵn: ba năm lịch sử bán, một quý đang chạy, một quý đã duyệt và một quý còn nháp.

| Tài khoản | Vai trò | Mật khẩu |
|---|---|---|
| `kehoach@led.example` | Lập kế hoạch | `LedPlan@2026` |
| `quanly@led.example` | Duyệt, điều hành | `LedPlan@2026` |
| `muahang@led.example` | Mua hàng | `LedPlan@2026` |

Lần đầu mất khoảng 10 đến 20 phút, các lần sau mở ngay. Các lệnh hằng ngày, cách xử lý lỗi và cách cài trên một Bench có sẵn: [CAI_DAT.md](docs/CAI_DAT.md).

## Đọc gì trước

| Bạn cần | Mở |
|---|---|
| Cài và chạy bản demo | [Cài đặt](docs/CAI_DAT.md) |
| Hiểu sản phẩm làm được gì, đọc từng màn hình, thao tác và chứng từ | [Hướng dẫn sử dụng](docs/HUONG_DAN_SU_DUNG.md) |
| Viết báo cáo khóa luận | [Dùng tài liệu nào để viết báo cáo](docs/BAO_CAO.md): chương nào lấy ở đâu, số liệu dùng được, điều phải nói đúng |
| Trình bày trước hội đồng | [Kịch bản demo](docs/KICH_BAN_DEMO.md): 12 phút, câu hỏi thường gặp, phương án dự phòng |
| Quy trình nghiệp vụ | [11 sơ đồ BPMN 2.0](docs/bpmn/README.md) |
| Kiến trúc, dữ liệu, phân quyền | [Thiết kế hệ thống](docs/THIET_KE_HE_THONG.md) |
| Sơ đồ use case, DFD, hoạt động, trình tự, trạng thái, ERD | [31 sơ đồ phân tích và thiết kế](docs/SO_DO.md), ảnh sẵn trong [docs/so-do/](docs/so-do) |
| Nguồn của từng công thức và quyết định | [Cơ sở lý thuyết](docs/CO_SO_LY_THUYET.md), [tài liệu tham khảo dạng BibTeX](docs/THAM_KHAO.bib) |
| Dữ liệu demo từ đâu ra | [Dữ liệu demo và các giả định](docs/DU_LIEU_DEMO.md) |
| Yêu cầu, kiểm thử, kết quả đo | `spec.md` và `evidence.md` trong [specs/](specs) |

![Sơ đồ tổng quan](docs/bpmn/QT-00_tong_quan.svg)

## Điểm chính

- **Dự báo** bằng PPC-WLS, làm theo bài báo của nhóm: bốn mô hình LightGBM cho khối 1, 7, 14 và 28 ngày, rồi điều hòa để các mức thời gian khớp nhau. Seasonal Naive là mốc so sánh.
  Mỗi kế hoạch cho thấy sai số của cả hai, kể cả khi PPC-WLS kém hơn.
- **Tồn an toàn** tính từ sai số dự báo đo được của 14 ngày, theo mức phục vụ.
- **Lô sản xuất** được san theo giờ máy: làm sớm chừng nào giữ hàng còn rẻ hơn tăng ca; thiếu giờ thì báo rõ máy nào, bao nhiêu.
- **Nhà cung cấp** được chọn theo giá bậc, hạn giao và tỷ lệ đúng hẹn đo từ Phiếu nhập kho.
- **Khi có sự cố**, bốn phương án được mô phỏng và so sánh, trong giới hạn tăng ca của Bộ luật Lao động.
- **Giá thành** thực tế so với chuẩn, tách thành năm nguyên nhân cộng lại đúng bằng chênh lệch.
- **Con người quyết định**: chỉ quản lý duyệt được; đơn mua và lệnh sản xuất luôn là bản nháp trong ERPNext.

Ngoài phạm vi: bán hàng, giao hàng, chăm sóc khách hàng. Đơn bán hàng chỉ là lịch sử để dự báo.

## Cấu trúc thư mục

| Thư mục | Nội dung |
|---|---|
| `custom_apps/led_planning/` | App ERPNext: `engine/` tính thuần, `services/` đọc ghi ERPNext, trang và DocType, dữ liệu demo, kiểm thử |
| `docs/` | Tài liệu cho người dùng, người viết báo cáo và người trình bày; `docs/bpmn/` là sơ đồ quy trình, `docs/so-do/` là ảnh các sơ đồ còn lại |
| `scripts/` | `demo_site.py` tạo và quản lý bản demo; `bpmn/` sinh sơ đồ BPMN; `diagrams.py` xuất ảnh các sơ đồ Mermaid |
| `compose.yaml`, `docker/` | Bản demo chạy bằng Docker |
| `specs/` | Yêu cầu, thiết kế, công việc và bằng chứng của Feature 010 đến 014 |
| `archive/` | [Quy trình ERPNext gốc và thí nghiệm cũ](archive/README.md), để tham khảo, không dùng làm kết quả hiện tại |

## Kiểm thử

```sh
docker compose exec app demo test engine     # thuật toán
docker compose exec app demo test            # trên ERPNext, tự hoàn tác
```

Mỗi khi `main` thay đổi, [GitHub Actions](https://github.com/HthoReyy/led-manufacturing-erpnext-release/actions) dựng bản demo từ đầu trên một máy sạch rồi chạy hai nhóm kiểm thử này.
Hành trình trên trình duyệt và các phép đo quy mô, đồng thời chạy trên máy phát triển, xem `evidence.md` trong `specs/`.
