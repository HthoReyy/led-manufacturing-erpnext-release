# Kịch bản trình diễn tích hợp 001–009

**Người xem**: hội đồng, có người không chuyên ERP · **Site**: `led-int009-demo.localhost`, chỉ mở ở `127.0.0.1:18510` · **Dữ liệu**: tổng hợp
**Thời lượng**: khoảng 18–20 phút. Đây là ước tính cộng từ hai kịch bản cũ; **chưa có người diễn tập**.

**Câu chuyện**: dự báo và hai đơn hàng cùng cần một loại tản nhiệt nhôm. Nhà máy lập kế hoạch, duyệt mua, nhận một phần hàng. Nhà cung cấp trễ, khách thứ hai
cần sớm hơn, nhà máy đổi thứ tự sản xuất. Cuối cùng người quản lý hỏi: lô này tốn bao nhiêu, và có kết luận được chưa?

## Phần 1 – Từ dự báo đến theo dõi sản xuất (12–15 phút)

Dùng nguyên [kịch bản 001–008](../integration-001-008/demo-script.md), bảng "Kịch bản". Ba điểm khác trên site này:

- Số cần mua đổi theo ngày, vì dự báo đổi theo ngày. Ngày 2026-12-21 là **770** trong 6 dòng, không phải 776. Đọc số trên màn hình.
- Lệnh chạy là `led_planning.tests.integrated_009_site`, không phải `integrated_journey_site`.
- Bộ thao tác tự động là `specs/integration-001-009/browser/journey.py plan-to-production`.

## Phần 2 – Giá thành (5 phút)

| Cảnh | Ai | Thao tác | Nói |
|---|---|---|---|
| 1 | Manager | Production Control → **Materials** của lệnh B → **Giá thành sản xuất** | "Đây là chính lệnh B vừa theo dõi. Mới nhập 100 trên 320 đèn" |
| 2 | Manager | Chỉ dòng **Chưa kết luận** và danh sách lý do | "7.271 đồng một đèn rất thấp, nhưng không phải tiết kiệm. Tồn đầu kỳ của dữ liệu mẫu ghi giá tượng trưng và kho sản xuất dùng chung. Hệ thống nói thẳng là chưa kết luận được" |
| 3 | Manager | Nhập `MFG-WO-2026-00006` ở ô Đơn hàng công việc | "Đây là một lô khác, 50 đèn, tự mua vật tư riêng. Lô này đủ dữ liệu để so" |
| 4–7 | Manager | Cảnh 3 đến 6 của [kịch bản 009](../009-production-cost-explanation/demo-script.md) | Định mức, chênh lệch +176.200, chứng từ, phiếu kho gốc |

## Câu phải nói đúng

- "Đơn hàng nối kế hoạch mua với lệnh sản xuất. Dự báo **không** nối thẳng sang lệnh."
- "Tồn kho là chung. Không nói được chiếc tản nhiệt nào của phiếu nhận nào đã vào lệnh nào."
- "Lệnh B đi trọn từ dự báo đến giá thành, nhưng giá thành của nó **chưa kết luận được**. Lô 50 đèn kết luận được, nhưng **không** xuất phát từ dự báo."
- "Đây là giá trị đã ghi nhận cộng phần ước tính, chưa phải giá thành thực tế đầy đủ."
- "Phát hành chỉ bật trên site cô lập này và tắt ngay sau khi tạo yêu cầu mua."

## Chuẩn bị trong ngày trình diễn

Kế hoạch phát hành phải lập trong ngày, nên dựng lại đúng ngày trình diễn. Không chạy qua 17:00 UTC (00:00 giờ Việt Nam). Từ gốc worktree, với
`PYTHONPATH=$PWD/custom_apps/led_planning` và Python của Bench:

```bash
site="python scripts/integrated_isolated/provision.py"; phase="python -m led_planning.tests.integrated_009_site"
$site start                        # Redis riêng của site; đã tắt sau lượt kiểm thử
$site restore masters              # đã migrate, chưa có lệnh sản xuất
$phase base                        # dự báo, đơn hàng, tồn đầu kỳ, lệnh C, báo giá theo ngày hôm nay
$site save opening-NGAY            # tên mới cho mỗi ngày
$phase certify                     # phải có "failed": 0; khoảng 2 phút
$site restore opening-NGAY         # chứng nhận có tạo dữ liệu thử
python specs/integration-001-009/browser/serve-isolated.py
```

Trong buổi diễn: `$phase enable` trước khi phát hành, `$phase disable` ngay sau khi có 6 yêu cầu mua, kể cả khi hỏng giữa chừng. Trước phần 2 chạy
`$phase baselines`, `$phase batch`, `$phase language`; ba lệnh này mất vài giây.

**Dự phòng**: `$site restore demo` đưa site về trạng thái cuối của lượt chạy ngày 2026-12-21, đủ cho phần 2 và cho việc xem lại chứng từ của phần 1.
Nói rõ đó là trạng thái đã lưu. Nếu site hỏng, dùng [ảnh](browser/screenshots/)  và nói rõ đó là bản ghi.
