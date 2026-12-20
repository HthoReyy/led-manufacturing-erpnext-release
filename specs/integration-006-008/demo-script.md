# Kịch bản demo tích hợp 006–008

> Kịch bản xuyên suốt 001–008 nằm ở [integration-001-008/demo-script.md](../integration-001-008/demo-script.md). Bản này là kịch bản ngắn đã nghiệm thu, dùng làm dự phòng.

**Người xem**: hội đồng và chủ dự án · **Thời lượng dự kiến**: 12–15 phút, sẽ chốt sau diễn tập
**Site**: `led-f006-demo.localhost` · **T** là ngày demo

Câu chuyện: hai đơn hàng dùng chung tản nhiệt nhôm. Nhà cung cấp báo trễ, khách thứ hai cần hàng sớm hơn. Nhà máy phát hiện, chọn phương án, duyệt và xử lý xong.

## Dữ liệu đầu kỳ

Tạo bằng chứng từ native, một Production Plan có hai dòng Sales Order, trong các kho dành riêng cho demo.

| | Thành phẩm | Lượng | Tình trạng | Ngày kết thúc | Ngày giao |
|---|---|---:|---|---|---|
| Lệnh A | LED-DOWNLIGHT-9W | 400 | Chưa bắt đầu | T+3 | T+12 |
| Lệnh B | LED-DOWNLIGHT-12W | 320 | Chưa bắt đầu | T+5 | T+8 |
| Lệnh C | LED-DOWNLIGHT-9W | 200 | Đang chạy, đã nhập 80 | T+1 | – |

Tản nhiệt `RM-ALUMINUM-HEAT-SINK`: tồn 500, PO 220 về ngày T+3. Mỗi thành phẩm dùng 1. Vật tư của lệnh C đã ở WIP. Vật tư khác và bán thành phẩm đều đủ. Máy Electrical Test Bench: 8 giờ mỗi ngày, 0,75 phút mỗi sản phẩm.

## Các bước

| # | Người thao tác | Thao tác | Người xem thấy |
|---|---|---|---|
| 0 | Planner | Mở Forecast `LED-FC-00134` và đề xuất mua `LED-PP-00093` của Feature 005 đã lưu | Dữ liệu đã lưu. Nói rõ: "Phần này không nối tự động sang các lệnh sắp xem" |
| 1 | Planner | Mở Sales Order, Production Plan, hai Work Order | Nguồn gốc native của hai lệnh |
| 2 | Planner | Mở Production Control | A **Sẵn sàng**, B **Chờ hàng về**, làm được ngay 100, thiếu 220, dự kiến T+3. C xong 80/200, còn 120 |
| 3 | Planner | Mở Materials của B | Tồn 500, A dùng 400, B còn 100. "Phân tích, chưa giữ chỗ trong kho" |
| 4 | Purchasing, Sales | Trên ERPNext: PO lùi sang T+9; ngày giao của B sớm lên T+4 | Chứng từ native đổi |
| 5 | Production Manager | Mở Planning Dashboard, bấm Check Now | Ba ngoại lệ, ba vai trò phụ trách: B thiếu vật tư (Planner), B có nguy cơ trễ (Production Manager), PO về sau ngày cần (Purchasing) |
| 6 | Planner | Nhận việc, ghi chú, bấm Plan Again | Giữ thứ tự cũ: B xong ngày T+10, trễ 6 ngày |
| 7 | Planner | Đưa B lên trước, Calculate Plan | B đủ vật tư, xong ngày T+1, đúng hạn. A còn 180, thiếu 220, sẵn sàng T+9, vẫn kịp T+12. **Tổng thiếu vẫn 220**: phương án đổi thứ tự, không tạo ra hàng |
| 8 | Planner | Submit for Approval, rồi thử duyệt | Planner không duyệt được |
| 9 | Production Manager | Xem trước–sau, Approve | Đã duyệt. Work Order **chưa đổi**. Dashboard hiện "Phương án chưa thực hiện" |
| 10 | Production Manager | Mở Work Order A và B, sửa ngày; Check Progress; về dashboard bấm Check Now | Phương án "Đã thực hiện". Các ngoại lệ tự đóng vì nguồn đã khớp |
| 11 | Warehouse, Shop Floor, Manager | Trên ERPNext: chuyển vật tư cho B, ghi và submit Job Card, nhập một phần thành phẩm | Tiến độ B tăng, không báo "Cần kiểm tra" |
| 12 | Warehouse | Nhận PO 220 | A Sẵn sàng |
| 13 | Production Manager | Check Now, mở danh sách Resolved | Không còn việc thiếu vật tư; lịch sử nhận việc, ghi chú và giờ đóng còn đủ |

**Kết**: forecast chưa nối liên tục tới thành phẩm; dữ liệu là tổng hợp; phép tính là hỗ trợ quyết định, ERPNext vẫn là nguồn sự thật.

## Số liệu

Các số ở bước 2, 5, 6, 7, 9, 11 và 12 đã chạy trên site cô lập bằng chứng từ native và trên trình duyệt, xem [bằng chứng](evidence.md).

**Đính chính ngày 2026-12-20**: bản đã duyệt ghi B trễ 5 ngày. Số đó bỏ sót thời gian: B cần 8 giờ 20 phút qua ba công đoạn, nên ERPNext đẩy phần cuối sang ngày sau. Số đúng là **6 ngày**, xong ngày T+10.

Ngày kết thúc thật của Work Order do ERPNext đặt khi submit, nên ngày ở bảng đầu kỳ sẽ được Manager chỉnh sau khi submit và kiểm tra lại trước demo.

## Chuẩn bị trong ngày demo

Ảnh đầu kỳ hiện có gắn với ngày 2026-12-20. Vào ngày khác phải dựng lại, vì mọi ngày trong câu chuyện tính từ T:

1. Phục hồi ảnh `masters` của site demo, chạy `feature006_site_suite demo`, rồi `feature006_site_suite forecast`. Đã thử: mất 51 giây, ra đúng số đầu kỳ.
2. Lưu ảnh mới bằng tên khác. Số chứng từ có thể đổi; xem `demo.json` trong runtime.
3. Chờ trang dashboard tải xong hẳn trước khi phục hồi ảnh. Yêu cầu cũ còn chạy làm việc phục hồi chậm thêm vài phút.

Ở bước 0, đề xuất mua hiện "Requirement: Changed" vì site có forecast mới hơn. Đây là cảnh báo đúng của Feature 005.

## Thao tác tay trên form

Bước 4, 11 và 12 làm theo [hướng dẫn thao tác tay](rehearsal/huong-dan-thao-tac-tay.md). Ở bước 11 **không bấm Start Job**; Shop Floor ghi giờ ở tab Time logs.

## Phương án dự phòng

- **Mở lại ngoại lệ** được trình bày bằng ảnh từ kiểm thử 008-AC-06 nếu còn ít thời gian.
- **Job Card hoặc Stock Entry báo lỗi ở bước 11**: chuyển sang lệnh C, đã có sẵn tiến độ một phần.
- **Site hỏng**: dùng ảnh và video của diễn tập 2. Nói rõ đó là bản ghi.
- **Quay lại đầu kỳ**: phục hồi ảnh chụp của chính site demo, cần chủ dự án duyệt trong [phương án site](isolated-site-plan.md).
- Không demo qua 17:00 UTC, tức 00:00 giờ Việt Nam.
