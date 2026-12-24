# Gói bằng chứng kiểm định cuối – Feature 009

**Chạy**: 2026-12-20, 23:08–23:09 giờ Việt Nam, trên mã cuối (chưa commit, nền `8d665b5`) · **Site**: `led-f009-demo.localhost` · **Dữ liệu tổng hợp**
**Bản gốc**: `verification/f009-evidence-qualification-20261220`, ngoài Git. Bằng chứng trước đó ở [results/](../results/) và [browser/](../browser/) được giữ nguyên và thể hiện màn hình cũ.

| Tệp | Nội dung | Kết quả |
|---|---|---|
| `results/before-fix-unit.log` | Test mới chạy trên mã cũ | 6 test lỗi, đúng như mong đợi |
| `results/before-fix-api.json`, `before-fix-mismatch.txt` | Số trên dashboard trước khi sửa | +204.200 / −28.000 so với +168.200 / +8.000 |
| `results/after-fix-api.json` | Câu trả lời của máy chủ cho lô B và D sau khi sửa | Hai bảng khớp |
| `results/unit-python.log` | Unit Python toàn app | 584 đạt, 0 lỗi, 0 bỏ qua |
| `results/unit-node.log` | Unit giao diện toàn app | 72 đạt, 0 lỗi, 0 bỏ qua |
| `results/phase-reconcile.json` | Đối chiếu với chứng từ native | 62 đạt |
| `results/phase-rights.json` | Phân quyền và đường lộ dữ liệu | 60 đạt |
| `results/phase-history.json` | Lịch sử bản định mức | 18 đạt |
| `results/phase-boundaries.json` | Ca biên | 24 đạt |
| `results/phase-limits.json` | Hao hụt, Disassemble, hàng trộn nguồn | 15 đạt |
| `results/phase-reading.json`, `reading.log` | Chỉ đọc, khóa, thời gian | 10 đạt |
| `results/trial-*.json`, `trial-*.log` | Năm pha có ghi, đã hoàn tác | 775 bảng không đổi ở mỗi pha |
| `browser/browser-journey.json`, `screenshots/01`–`18` | Lượt trình duyệt đầy đủ | 19 bước đạt |
| `browser/demo-walkthrough.json`, `screenshots/demo-01`–`07` | Lượt theo kịch bản demo, do agent chạy | 7 cảnh đạt, hệ thống mất 4,71 giây |
| `regression-006-008/` | Hồi quy 006–008 trên mã cuối, 23:35 cùng ngày; đối chiếu phục hồi site | 100 đạt, demo khớp từng byte |

Kiểm tra toàn vẹn, chạy trong thư mục này: `sha256sum -c SHA256SUMS`.
Gói không chứa mật khẩu, cấu hình site hay dữ liệu người thật. Địa chỉ email trong gói là tài khoản thử `@example.invalid`.
