# Bằng chứng kiểm tra

**Ngày**: 2026-12-25. Từ `a8ba27c`. Site `led-plan-demo.localhost`.

## Tái hiện trước khi sửa

Chạy trên dữ liệu demo rồi hoàn tác.

| Yêu cầu | Trước khi sửa | Kiểm thử  |
|---|---|---|
| FR-038 | Kế hoạch đã đóng vẫn tạo đơn mua, lệnh sản xuất và áp dụng sự cố; mở lại được dù trùng kỳ | `test_a_closed_plan_can_only_be_viewed`, `test_a_plan_is_not_opened_again_over_another_one` |
| FR-039 | Đóng Quý 1/2027 rồi duyệt bản nháp Quý 2/2027 cũ: được duyệt. Tính lại thì tiền mua đổi từ 531.333.000 thành 431.325.500 ₫ | `test_an_outdated_draft_is_not_approved` |
| FR-040 | Hủy Quý 2/2027 để lại 17 đơn mua và 39 lệnh nháp; bản sửa đổi tạo thêm chừng đó | `test_a_cancelled_plan_takes_its_drafts_along` |
| FR-041 | Hủy đơn, tạo lại từ kế hoạch, sửa đổi đơn cũ: hai đơn cùng hàng, cùng lượng | `test_one_need_never_has_two_live_orders`, `test_an_order_of_a_cancelled_plan_is_not_amended` |
| FR-042 | Giảm nửa đơn, đóng sớm đơn hoặc gửi thêm đơn ngoài kế hoạch: tồn dùng được không đổi. 7 lô đã xong có 11 đèn hỏng vẫn giữ vật tư, ví dụ 42 chip 3030 | `test_materials_of_earlier_plans_follow_their_orders`, `test_a_finished_lot_with_lost_units_needs_no_material` |
| FR-043 | Hủy sự cố trên form: 0 lô đổi ngày, đúng ra là 35. Form nhận tăng ca 20 giờ mỗi ngày | `test_an_event_changed_on_its_form_follows_the_same_rules` |
| FR-044 | Nơi mới mua dư 1.010 cái, các đợt sau vẫn đặt như cũ | `test_another_supplier_renews_the_later_deliveries` |
| FR-045 | Sửa số lượng lệnh nháp không đổi đề xuất; 24 lệnh tạo sau khi áp dụng tăng ca thiếu 4.121.000 ₫ | `test_a_changed_order_quantity_is_followed`, `test_overtime_accepted_first_is_on_the_new_orders` |
| FR-046 | Việc xếp vào ngày đã qua không được tính là thiếu giờ | `test_work_before_the_first_possible_day_is_short` (thuật toán) |

`test_a_changed_order_quantity_is_followed` và `test_materials_of_earlier_plans_follow_their_orders` lần đầu dừng vì dữ liệu thử sai (hạn thanh toán, lượng dưới mức tối thiểu). Dữ liệu thử được sửa sau khi mã đã đổi,
nên hai kiểm thử này chưa từng chạy đến phép so trên mã cũ; phần "trước khi sửa" của chúng được tái hiện bằng script riêng.
`test_a_finished_lot_with_lost_units_needs_no_material` dừng trên mã cũ vì hằng số nó thay thế chưa có. `test_work_before_the_first_possible_day_is_short` được chạy riêng với bản `a8ba27c` và trượt.

## Sau khi sửa

| Kiểm tra | Lệnh | Kết quả |
|---|---|---|
| Thuật toán | `python scripts/demo_site.py test engine` | 53/53 |
| Trên site | `python scripts/demo_site.py test` | 41/41 |
| Vòng đời trên trình duyệt (SC-020) | `python specs/015-document-lifecycle/browser/lifecycle.py THƯ_MỤC` | 14/14 |
| Trọn luồng, ba người dùng | `python specs/012-theory-alignment/browser/journey.py THƯ_MỤC` | 16/16 |
| Bốn điều sửa của Feature 014 | `python specs/014-guide-and-diagrams/browser/fixes.py THƯ_MỤC` | 13/13 |
| Nạp lại từ lịch sử bán | `python scripts/demo_site.py today`, rồi `test` | Đủ ba kế hoạch, 41/41. Sau đó trả lại dữ liệu ngày 24/12/2026 mà tài liệu mô tả |
| Hướng dẫn | `python specs/014-guide-and-diagrams/checks/guide.py` | 344 câu chữ, 40 ảnh, 0 thiếu |
| Sơ đồ | `python scripts/diagrams.py`, `python scripts/bpmn/build.py --check` | 36 sơ đồ Mermaid và 11 BPMN, 0 lỗi; đã xem 6 ảnh có thay đổi chính |
| Liên kết | Đối chiếu mọi liên kết tương đối, trừ `archive/` | 45 tệp, 290 liên kết, 0 hỏng |

## Dữ liệu demo

Bản nháp Quý 2/2027 được tính lại theo quy tắc mới: tiền mua 531.370.250 ₫ thay cho 531.333.000 ₫, vì vật tư của lô đã xong không còn bị giữ và một số đợt đổi số hộp. Sản lượng không đổi.
Ai cập nhật từ bản cũ sẽ được nhắc **Tính lại** khi duyệt Quý 2/2027. `restore` nay tự chạy `migrate`, vì bản lưu cũ chưa có cột mới.

## Chưa kiểm tra

- Hai người duyệt hai kế hoạch trong cùng một giây.
- Hủy kế hoạch rất lớn: các đơn nháp được xóa lần lượt trong một yêu cầu. Bản demo có 56 đơn.
- Ảnh chụp trong hướng dẫn không chụp lại; các câu và nút mới được mô tả bằng chữ.
