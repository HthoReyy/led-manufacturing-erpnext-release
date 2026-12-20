# Kịch bản trình diễn Feature 009

**Người xem**: hội đồng · **Thời lượng**: khoảng 5 phút (ước tính, chưa có người diễn tập) · **Site**: `led-f009-demo.localhost`, dữ liệu tổng hợp
**Đăng nhập**: Production Manager. Nối tiếp hành trình 001–008 từ Work Order B.

## Câu phải nói đúng

- "Giá trị đã ghi nhận cộng khoản ước tính", không nói "giá thành thực tế đầy đủ".
- "Chi phí ước tính theo giờ thực", không nói "lương thực trả".
- "Hệ thống chỉ đọc. ERPNext vẫn giữ sổ kho và sổ cái."

## Các bước

| Phút | Thao tác | Người xem thấy | Ảnh |
|---|---|---|---|
| 0–½ | Production Control → **Vật tư** ở dòng lệnh B (`MFG-WO-2026-00003`) → **Giá thành sản xuất** | Lệnh B quen thuộc: 100/320, **Tạm tính** | [01](browser/screenshots/01-production-control-b.png), [02](browser/screenshots/02-b-batch.png) |
| ½–1½ | Đọc danh sách "Dữ liệu còn thiếu hoặc là giả định" | Vì sao chưa kết luận: chưa xong, giá tồn đầu kỳ tượng trưng, kho dùng chung | [02](browser/screenshots/02-b-batch.png) |
| 1½–2 | Kéo xuống "Còn trong sản xuất" | 9.739.812,5 để riêng, không dồn vào 100 đèn đầu | [02](browser/screenshots/02-b-batch.png) |
| 2–2½ | Ô Work Order: chọn lô D (`MFG-WO-2026-00006`) | 50/50, 219.219 so với 215.695 | [07](browser/screenshots/07-d-batch.png) |
| 2½–3 | Mục **Định mức** | 215.695 hình thành từ BOM, bảng giá, giờ và đơn giá | [08](browser/screenshots/08-d-standard.png) |
| 3–4 | Mục **Chênh lệch** | +84.200 giá, +84.000 lượng, +8.000 giờ, 0 chưa giải thích | [09](browser/screenshots/09-d-differences.png) |
| 4–4½ | Mục **Nguồn số liệu** → bấm `MAT-STE-2026-00043` | Phiếu kho gốc của ERPNext mở ra | [10](browser/screenshots/10-d-sources.png), [11](browser/screenshots/11-d-native-entry.png) |
| 4½–5 | Bản định mức: chọn **v2 · có giả định** | Tách được nhân công, máy; trạng thái ghi rõ có giả định; tổng không đổi | [12](browser/screenshots/12-d-assumed-split.png) |

Đường khác để mở: form Work Order → **Xem** → **Giá thành sản xuất** ([06](browser/screenshots/06-work-order-b.png)).

## Vì sao cần lô D

Lô B chưa xong và dùng tồn đầu kỳ giá 1.000 đồng, nên chênh lệch của nó không có ý nghĩa kinh tế. Lô D mua vật tư, làm bán thành phẩm và hoàn tất
bằng chứng từ của chính nó trên cùng site, nên giải thích được đến đồng cuối. Nói rõ lô D là tình huống được dựng để kiểm thử.

## Chuẩn bị

```sh
cd /workspace/development/lmd-bench; run=$PWD/verification/f009-runtime-20261220
redis-cli -p 16509 ping     # phải trả PONG. Nếu không: redis-server --bind 127.0.0.1 --port 16509 --save "" --daemonize yes
env/bin/python feature009-implementation/scripts/feature009_isolated/snapshot.py restore demo
cp -p $run/snapshots/ready-demo.json $run/demo.json
cd $run/sites && PYTHONPATH=$OLDPWD/feature009-implementation/custom_apps/led_planning \
  ../../../env/bin/python $OLDPWD/feature009-implementation/specs/009-production-cost-explanation/browser/serve-isolated.py
```

Mở `http://127.0.0.1:18509`. Mật khẩu ở tệp riêng `users.json` trong thư mục runtime. Không chiếu tệp này.
Chứng từ ghi ngày 20-12-2026; xem giá thành vào ngày khác vẫn đúng số. Nếu hỏng máy chủ, dùng các ảnh ở trên và nói đó là ảnh của lượt chạy trước.
