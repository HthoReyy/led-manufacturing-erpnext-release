# Kịch bản trình diễn tích hợp 001–008

**Người xem**: hội đồng và chủ dự án · **Thời lượng**: 12–15 phút (ước tính, chưa có người diễn tập) · **Site**: `led-f006-demo.localhost`
**T** là ngày trình diễn. Dữ liệu là tổng hợp.

**Câu chuyện**: dự báo và hai đơn hàng cần chung một loại tản nhiệt nhôm. Nhà máy lập kế hoạch, duyệt mua, mua và nhận một phần hàng,
rồi gặp sự cố: nhà cung cấp trễ, khách thứ hai cần sớm hơn. Nhà máy đổi thứ tự sản xuất và xử lý xong.

## Câu phải nói đúng

- "Mọi chứng từ được tạo trên cùng site, trong cùng một hành trình."
- "Đơn hàng nối kế hoạch mua với lệnh sản xuất. Dự báo không nối thẳng sang lệnh."
- "Tồn kho là chung. Phần dành cho từng lệnh là phân tích, không phải giữ chỗ trong ERPNext."
- "Phát hành Feature 003 chỉ bật trên site cô lập này và tắt ngay sau khi tạo yêu cầu mua."

## Kịch bản

Cột **Tay**: người trình bày bấm. Cột **Máy**: bộ thao tác tự động bấm trên form ERPNext, đúng người dùng của vai trò, trên đúng các
chứng từ vừa tạo. Máy làm các thao tác lặp lại để người trình bày có thời gian giải thích; cần nói rõ điều này với người xem.

| Phút | Ai | Cách | Thao tác | Người xem thấy |
|---|---|---|---|---|
| 0–1 | Planner | Tay | Mở Forecast Version đã duyệt, bấm sang lập kế hoạch vật tư | Dự báo đã duyệt, phạm vi kho |
| 1–2 | Planner | Tay | Calculate Material Plan, lưu | 6 dòng mua, tổng 776 tản nhiệt. Trang ghi đây là kế hoạch what-if, chưa tạo được yêu cầu mua |
| 2–3½ | Planner, Purchasing | Tay | Bàn giao nhu cầu; so sánh hai nhà cung cấp; gửi duyệt | Giá, ngày về và chi phí của từng phương án |
| 3½–4 | Manager | Tay | Duyệt đề xuất | "Nothing has been ordered": duyệt mua chưa tạo chứng từ |
| 4–6 | Manager, Planner | Tay | Use for operational release → Approve Selected → Create Purchase Request | 6 Material Request, mỗi dòng một yêu cầu. Mỗi nút chờ 11–18 giây: dùng lúc này để giải thích kiểm tra nguồn |
| 6–8 | Planner, Purchasing, Warehouse | Máy | Submit 6 yêu cầu, một Purchase Order, nhận 500 trên 776 | Trong lúc chờ, mở bảng [lineage](lineage.md) để nói về mối liên kết |
| 8–9 | Planner, Manager | Máy | Production Plan từ hai đơn; hai Work Order | Lệnh A 400, lệnh B 320, cùng ghi tên đơn hàng |
| 9–10 | Planner | Tay | Production Control → Materials của B | A **Ready**, B **Awaiting Receipt**, làm ngay được 100, thiếu 220 |
| 10–11 | Purchasing, Sales; Manager | Tay | Lùi ngày dòng còn chờ hàng sang T+9; ngày giao của B lên T+4; Check Now | Ba vấn đề, ba vai trò phụ trách |
| 11–12½ | Planner, Manager | Tay | Plan Again; đưa B lên trước; gửi duyệt; Manager duyệt | Trễ 6 ngày → 0. **Vẫn thiếu 220**: đổi thứ tự không tạo ra hàng. Duyệt xong, Work Order chưa đổi |
| 12½–13½ | Manager | Tay | Sửa ngày hai Work Order; Check Progress; Check Now | Phương án đã thực hiện; các vấn đề tự đóng theo chứng từ |
| 13½–15 | Planner | Tay | Materials của B → Planning Origin | Từ lệnh B đi ngược về đơn hàng, dự báo, kế hoạch, đề xuất, yêu cầu mua, đơn mua và phiếu nhận |

**Nếu còn thời gian**: chuyển vật tư, Job Card và nhập một phần thành phẩm cho B (B 100/320), rồi nhận 276 còn lại để A sẵn sàng.
Theo [hướng dẫn thao tác tay](../integration-006-008/rehearsal/huong-dan-thao-tac-tay.md) mất thêm 4–5 phút. Nếu không đủ, cho xem ảnh
[33](browser/screenshots/33-partial-completion.png) và [34](browser/screenshots/34-a-is-ready.png) và nói rõ đó là ảnh của lượt chạy trước.

**Kết bằng ba giới hạn**: dữ liệu tổng hợp với ba lệnh mở; mỗi lần duyệt hoặc phát hành giữ khoá 6–10 giây; chưa dùng cho vận hành hằng ngày.

## Chuẩn bị trong ngày trình diễn

Mọi ngày trong câu chuyện tính từ T, và Feature 003 chỉ nhận kế hoạch lập **trong ngày hôm nay**. Vì vậy phải dựng lại vào đúng ngày trình diễn.
Các lệnh dưới đây đã được chạy thử nguyên văn, mất chưa tới 3 phút. Làm xong ít nhất một giờ trước giờ diễn. Không chạy qua 17:00 UTC, tức 00:00 giờ Việt Nam.

Từ thư mục gốc của worktree, với `PYTHONPATH=$PWD/custom_apps/led_planning` và Python của Bench (`../env/bin/python`):

```bash
snap=scripts/feature006_isolated/snapshot.py; phase="-m led_planning.tests.integrated_journey_site"
python $snap restore masters
python $phase base                         # đơn hàng, dự báo, tồn đầu kỳ, lệnh C, báo giá theo ngày hôm nay
cp ../verification/f006-runtime-20261221/demo.json ../verification/f006-runtime-20261221/demo-opening.json
python $snap save demo-day                 # tên mới, không ghi đè ảnh cũ
python $phase certify                      # 24 kiểm tra, khoảng 2 phút. Phải có "failed": 0
python $snap restore demo-day              # chứng nhận có tạo dữ liệu thử, nên phục hồi lại
cp ../verification/f006-runtime-20261221/demo-opening.json ../verification/f006-runtime-20261221/demo.json
python specs/integration-006-008/browser/serve-isolated.py       # chỉ nghe ở 127.0.0.1:18506
```

Sửa bất kỳ tệp mã sản phẩm nào sau `certify` thì `enable` sẽ từ chối, và phải chứng nhận lại. Đó là hành vi đúng.

## Bật, tắt và làm tiếp trong buổi trình diễn

```bash
python $phase enable       # ở phút 3. Trang nhận ra sau khoảng 46 giây
python $phase disable      # ngay khi 6 yêu cầu mua đã có. In ra "the release is off"
python $phase pickup       # đọc các chứng từ vừa làm bằng tay để máy làm tiếp trên đúng chứng từ đó
python specs/integration-006-008/browser/integrated-journey.py --output THƯ_MỤC --from buy --until orders
```

`disable` phải chạy **kể cả khi** buổi trình diễn hỏng giữa chừng. Nếu cần chắc chắn tắt ngay, khởi động lại máy chủ web, vì máy chủ đang chạy còn
nhớ cấu hình cũ khoảng một phút.

Phần máy làm (từ `buy` đến `orders`) mất khoảng 2 phút trong lần chạy thử.

## Phương án dự phòng

| Sự cố | Cách làm |
|---|---|
| Phát hành bị từ chối | Không đi đường khác. Chạy `disable`, nói rõ đây là chốt an toàn, chuyển sang ảnh của lượt chạy đầy đủ |
| Một bước native trên form bị lỗi | Chạy `pickup` rồi để máy làm bước đó trên cùng chứng từ |
| Chậm hơn kịch bản quá 2 phút | Bỏ phần so sánh nhà cung cấp chi tiết; giữ Plan Again và Planning Origin |
| Site hỏng | Dùng các ảnh trong [browser/screenshots](browser/screenshots/). Nói rõ đó là bản ghi |
| Cần phần sản xuất mà chưa mua xong | Phục hồi ảnh lưu từ buổi diễn tập trong cùng ngày. Nói rõ đây là **demo theo chặng** |

## Lưu ý thao tác

- Duyệt và tạo yêu cầu mua làm trên form **MRP Run**. Trang MM Planning đặt lại khi rời trang.
- Không chọn kho WIP làm kho kế hoạch: vật tư của lệnh đang chạy sẽ bị tính là còn dùng được.
- Work Order: Manager bấm **Create → Work Order / Subcontract PO** trên Production Plan đã submit.
- Ở Job Card không bấm Start Job; ghi giờ ở tab Time logs. Hộp báo quyền của ERPNext thì đóng và làm tiếp. Xem [biên bản UAT](uat-006-008.md).
