# Dùng tài liệu nào để viết báo cáo

Dành cho thành viên nhóm viết báo cáo khóa luận. Trang này cho biết mỗi chương lấy nội dung ở đâu, số liệu nào được dùng, và những điều phải nói đúng.

Cách chia chương dưới đây là **đề xuất**. Hãy theo mẫu của khoa và ý kiến giảng viên hướng dẫn.

## 1. Chương nào, nguồn nào

| Chương | Nội dung chính | Lấy từ |
|---|---|---|
| 1. Giới thiệu | Bài toán, mục tiêu, phạm vi, đối tượng dùng | [README](../README.md); mục mở đầu và phạm vi của [spec 010](../specs/010-quarterly-production-planning/spec.md) |
| 2. Cơ sở lý thuyết và công trình liên quan | Dự báo phân cấp thời gian, tồn an toàn, MRP, lập lô có giới hạn máy, chọn nhà cung cấp, điều độ lại, giá thành định mức | [CO_SO_LY_THUYET.md](CO_SO_LY_THUYET.md) mục 3 (quyết định và nguồn), 4 (công thức), 7 (tài liệu và hạng); bài báo PPC-WLS của nhóm |
| 3. Phân tích yêu cầu | Vai trò, quy trình, yêu cầu chức năng và phi chức năng, quy tắc nghiệp vụ | [11 sơ đồ BPMN](bpmn/README.md); use case, ngữ cảnh, DFD ở [SO_DO.md](SO_DO.md) phần A; mã FR, BR, NFR, SC trong spec [010](../specs/010-quarterly-production-planning/spec.md), [011](../specs/011-planning-depth/spec.md), [012](../specs/012-theory-alignment/spec.md) |
| 4. Thiết kế | Kiến trúc, dữ liệu, trình tự tính, vòng đời, phân quyền, quyết định thiết kế | [THIET_KE_HE_THONG.md](THIET_KE_HE_THONG.md); sơ đồ hoạt động, trình tự, trạng thái, ERD danh mục và ERD chứng từ ở [SO_DO.md](SO_DO.md) |
| 5. Hiện thực | Từng bước trên trang, ảnh màn hình, chứng từ được sinh ra, cấu trúc mã, triển khai | [HUONG_DAN_SU_DUNG.md](HUONG_DAN_SU_DUNG.md), 40 ảnh có đánh số trong [images/huong-dan/](images/huong-dan), [CAI_DAT.md](CAI_DAT.md), `custom_apps/led_planning/` |
| 6. Thực nghiệm và đánh giá | Dữ liệu tổng hợp, sai số dự báo, kết quả kế hoạch, kiểm thử, hiệu năng | [DU_LIEU_DEMO.md](DU_LIEU_DEMO.md); `evidence.md` của [010](../specs/010-quarterly-production-planning/evidence.md), [011](../specs/011-planning-depth/evidence.md), [012](../specs/012-theory-alignment/evidence.md), [013](../specs/013-team-release/evidence.md), [014](../specs/014-guide-and-diagrams/evidence.md); mục 2 và 3 dưới đây |
| 7. Kết luận | Kết quả, hạn chế, hướng phát triển | [CO_SO_LY_THUYET.md](CO_SO_LY_THUYET.md) mục 6 và 8; mục "Chưa kiểm tra và giới hạn" của các `evidence.md` |
| Tài liệu tham khảo | 43 bài báo và bài hội nghị, 4 sách, 2 văn bản luật | [THAM_KHAO.bib](THAM_KHAO.bib) |
| Phụ lục | Hướng dẫn cài đặt, hướng dẫn sử dụng, toàn bộ BPMN và sơ đồ | [CAI_DAT.md](CAI_DAT.md), [HUONG_DAN_SU_DUNG.md](HUONG_DAN_SU_DUNG.md), [bpmn/](bpmn/README.md), [SO_DO.md](SO_DO.md) |

**Hình:** mọi sơ đồ có sẵn `.svg` và `.png`, không cần chụp màn hình: 11 sơ đồ BPMN trong [bpmn/](bpmn/README.md), 36 sơ đồ còn lại trong [so-do/](so-do). Word dùng `.png`, LaTeX dùng `.svg` (đổi sang PDF).
Bảng "Chọn sơ đồ cho từng chương" ở đầu [SO_DO.md](SO_DO.md) gợi ý sơ đồ nào vào chương nào. Không cần đưa hết vào báo cáo: chọn sơ đồ trả lời được câu hỏi của đoạn đang viết, phần còn lại để ở phụ lục.
Ảnh màn hình chụp ngày 25/12/2026 trên dữ liệu nạp ngày 24/12/2026. Mô phỏng sự cố tính từ ngày xem, nên ảnh bốn phương án có số khác bảng máy hỏng ở mục 2 (xem ngày 24/12/2026).
Trong báo cáo chỉ dùng một trong hai.

**Tài liệu tham khảo:** trong Zotero chọn File → Import → `THAM_KHAO.bib`. Với LaTeX, dùng `\bibliography{THAM_KHAO}`. Chỉ trích tài liệu mà người viết đã đọc phần liên quan.
Danh mục chưa có bài báo PPC-WLS; nhóm tự thêm.

**Bài báo PPC-WLS** không nằm trong repo vì repo đang công khai. Chủ dự án gửi riêng cho nhóm. Chưa biết nơi công bố và hạng, nên không ghi hạng cho bài này.

## 2. Số liệu dùng được

Mọi số dưới đây lấy từ dữ liệu demo nạp ngày **24/12/2026** và bằng chứng của Feature 012. Bản demo trên máy bạn nạp vào ngày khác nên số có thể khác.
Trong một báo cáo chỉ dùng **một** lần nạp, và ghi ngày nạp cạnh bảng số.

### Kế hoạch

| | Quý 4/2026, đang chạy | Quý 1/2027, đã duyệt | Quý 2/2027, nháp |
|---|---|---|---|
| Dự kiến bán | 2.772 | 2.660 | 2.423 |
| Cần sản xuất | 2.787 | 2.647 | 2.370 |
| Số lô | 41 | 39 | 39 |
| Tiền mua vật tư | 646.139.000 ₫ | 585.558.000 ₫ | 531.333.000 ₫ |
| Giá thành chuẩn của sản lượng | 810.973.800 ₫ | 753.595.800 ₫ | 673.890.000 ₫ |
| Làm sớm do san tải | 277 | 323 | 45 |
| Giờ máy thiếu khi lập | 0 | 57,2 | 0 |

### Sai số dự báo của nhu cầu 14 ngày (WAPE, càng thấp càng tốt)

| Sản phẩm (kiểu nhu cầu) | Kế hoạch | PPC-WLS | Seasonal Naive |
|---|---|---|---|
| Downlight 9W (đều) | Quý 4/2026 | **17,0%** | 26,5% |
| | Quý 1/2027 | **16,4%** | 18,7% |
| | Quý 2/2027 | **15,8%** | 21,9% |
| Downlight 12W (dao động) | Quý 4/2026 | 27,7% | **20,8%** |
| | Quý 1/2027 | 20,3% | **18,8%** |
| | Quý 2/2027 | **22,3%** | 24,7% |
| Industrial Custom (thất thường) | Quý 4/2026 | 213,5% | **150,0%** |
| | Quý 1/2027 | 191,2% | **101,6%** |
| | Quý 2/2027 | 135,0% | **104,4%** |

Cách đọc đúng: PPC-WLS tốt hơn ở 4 trong 6 trường hợp downlight, kém hơn ở cả ba trường hợp thất thường. Sai số theo ngày và theo tuần nằm trong
[evidence của Feature 011](../specs/011-planning-depth/evidence.md).

### Máy Final Assembly Bench 1 hỏng 7 ngày, Quý 1/2027

| Phương án (tăng ca 2 giờ mỗi ngày) | Lô trễ | Lô lỡ tuần bán | Giờ tăng ca | Tốn thêm |
|---|---|---|---|---|
| Không làm gì | 2 | 1 | 0 | 0 ₫ |
| Máy cùng loại | 1 | 1 | 0 | 0 ₫ |
| Tăng ca | 1 | 1 | 12,0 | 360.000 ₫ |
| **Cả hai (đề xuất)** | **0** | **0** | 10,8 | 324.500 ₫ |

### Quý 4/2026 đến hết ngày 24/12/2026

| Sản phẩm | Dự báo đến nay | Đã đặt | Chênh lệch | Đề xuất |
|---|---|---|---|---|
| Downlight 9W | 1.084 | 1.225 | +13,0% | Làm thêm 166 |
| Downlight 12W | 839 | 1.101 | +31,3% | Làm thêm 316 |
| Industrial Custom | 648 | 151 | −76,7% | Làm bớt 524 |

Giá thành: 5 trong 41 lô vượt chuẩn từ 5%. Nguyên nhân chính: giá vật tư (3 lô), tăng ca (1), giờ công và giờ máy (1).

### Kiểm thử

| Loại | Kết quả |
|---|---|
| Thuật toán, không cần ERPNext | 52/52 |
| Tích hợp trên ERPNext: số liệu, quyền, chứng từ, giá thành | 25/25 |
| Trọn luồng trên trình duyệt, ba người dùng | 16/16 |
| Quy mô: 200 sản phẩm × 91 ngày | 49,5 giây (giới hạn 120) |
| Hai người cùng tạo đơn | Không trùng đơn |

## 3. Những điều phải nói đúng

- **Dữ liệu là tổng hợp.** Không viết "dữ liệu của doanh nghiệp" hay "khảo sát thực tế". Không suy ra doanh nghiệp tiết kiệm được bao nhiêu.
- **Tình huống giá thành được cài sẵn.** Giá nhôm tăng 18%, dùng chip nhiều hơn 4%, hao hụt, tăng ca là do dữ liệu demo cố ý tạo ra ([danh sách](DU_LIEU_DEMO.md#5-những-gì-đã-diễn-ra-trước-ngày-demo)).
  Kết quả đúng cần nêu là hệ thống **tìm lại được** các nguyên nhân đó.
- **PPC-WLS không phải lúc nào cũng tốt hơn.** Trình bày cả hai phương pháp, cả những trường hợp kém hơn. Kết quả trên ba sản phẩm giả lập không thay cho thực nghiệm M5 trong bài báo.
- **San tải và chọn nhà cung cấp là quy tắc**, không phải lời giải tối ưu.
- **Con số giả định phải ghi là giả định**: mức phục vụ 95%, chi phí giữ hàng 20%, ngưỡng đúng hẹn 90%, 10 lần giao, và các số ở mục 6 của [CO_SO_LY_THUYET.md](CO_SO_LY_THUYET.md).
- **Không lấy kết quả trong `archive/`** làm kết quả của sản phẩm hiện tại. Đó là sản phẩm và thí nghiệm cũ.
- **Phạm vi**: không có bán hàng, giao hàng, chăm sóc khách hàng, lương, và không tự gửi đơn.

## 4. Việc nhóm còn phải làm

- [ ] Thống nhất bố cục chương với giảng viên hướng dẫn.
- [ ] Viết phần thực nghiệm của bài báo PPC-WLS và nối với sản phẩm: sản phẩm dùng phần nào, bỏ phần nào (mục 3.1 của [CO_SO_LY_THUYET.md](CO_SO_LY_THUYET.md)).
- [ ] Mở lại các trang Scimago ở mục 7.3 của [CO_SO_LY_THUYET.md](CO_SO_LY_THUYET.md) trên trình duyệt để xác nhận hạng.
- [ ] Chọn một ngày nạp dữ liệu cho báo cáo và chụp lại ảnh nếu đổi ngày.
- [ ] Chạy thử [kịch bản demo](KICH_BAN_DEMO.md) và bấm giờ.
