# Biên bản nghiệm thu Feature 005

**Trạng thái: chủ dự án đã nghiệm thu ngày 2026-12-20, trong phạm vi trình diễn và nghiên cứu.**

*Status: accepted by the project owner on 2026-12-20 for demonstration and research only. Not qualified for daily operation.*

Biên bản này không cho phép commit, push, merge, triển khai, bật phát hành vận hành, cấp quyền trên site đang dùng hoặc bắt đầu Feature 006.

## Nội dung được nghiệm thu

| Hạng mục | Quyết định |
|---|---|
| Feature 005, Lập kế hoạch mua hàng và lịch tiền mua hàng, AC-01 đến AC-52 | Nghiệm thu cho trình diễn và nghiên cứu |
| Vận hành hằng ngày | **Chưa đủ điều kiện** |
| 32 mục trong [phiếu duyệt thiết kế](checklists/design-review.md) | Để trống, chủ dự án duyệt riêng |

## Giới hạn được ghi nhận khi nghiệm thu

### 1. Thời gian phê duyệt và bàn giao

| Thao tác | Đã đo | Điều kiện đo |
|---|---|---|
| Phê duyệt | 174 đến 181 giây | Bài kiểm tra tranh chấp |
| Phê duyệt | 270 đến 291 giây | Bài kiểm tra hết hạn và bản sửa đổi, khi site có nhiều chứng từ mua hơn |
| Phê duyệt trên trình duyệt | 280 giây | Một lần đo |
| Bàn giao trên trình duyệt | **395 giây** | Một lần đo. Giai đoạn trước đo được 176 giây |

Thời gian tăng theo số chứng từ mua trên site. Đây là số đo trên dữ liệu kiểm thử, không phải mức cam kết.

### 2. Thời gian chờ trên mọi Company

- Ở bước cuối của mỗi lần phê duyệt, hệ thống giữ dữ liệu nguồn **khoảng 7 đến 9 giây** (9 lần đo: ngắn nhất 6,7, trung vị 7,0, dài nhất 9,1 giây, trên khoảng 26.400 dòng).
- Trong lúc đó, người dùng ở **mọi Company** phải chờ khi lưu chứng từ kho, đơn hàng hoặc dữ liệu kế hoạch. Thời gian này tăng theo lượng dữ liệu.
- Nếu người khác lưu liên tục quá 15 giây, phê duyệt bị từ chối và phải làm lại.
- Đây là cái giá của cách sửa AC-52. BR-006 giữ nguyên.

### 3. Dữ liệu tổng hợp

Mọi kết quả đến từ dữ liệu tổng hợp trên một site kiểm thử cô lập. Chúng không chứng minh hiệu quả, tốc độ hoặc độ ổn định trong nhà máy thật. Trình duyệt chỉ được kiểm tra trên Chromium.

### 4. Chưa đủ điều kiện vận hành hằng ngày

- Một lần phê duyệt hoặc bàn giao mất nhiều phút, lâu hơn giới hạn chờ thường gặp của máy chủ web và proxy.
- Mỗi lần phê duyệt làm người dùng ở mọi Company phải chờ.
- Cần rút ngắn phép tính nhu cầu, rồi kiểm định lại, trước khi xem xét vận hành. Việc này cần phạm vi và phê duyệt riêng.

Các giới hạn khác nằm ở mục 9 của [final-qualification.md](final-qualification.md).

## Cơ sở nghiệm thu

Chủ dự án nghiệm thu trên hồ sơ kiểm định đã nộp lúc 2026-12-20 01:21 UTC. Không chạy lại kiểm tra nào khi lập biên bản.

| Hồ sơ | Giá trị |
|---|---|
| Kết quả | 52/52 tiêu chí đã xác minh. Kiểm tra ngày hoạch định thay đổi dùng lại kết quả của giai đoạn trước |
| Báo cáo | [Báo cáo nghiệm thu](acceptance-report-vi.md), [kiểm định cuối](final-qualification.md), [sửa AC-52](ac52-correction-report.md), [truy vết](traceability.md) |
| Fingerprint mã nguồn | `cd0acbbffb2d44eb593aba13cb1755939cce4893a6cef895ba20d9291192ad9e` |
| Git | Nhánh `005-procurement-cash-flow-planning`, HEAD `486ae41c6d47b2ecf2e16b684d536b9a1144ba43`; Feature 005 chưa commit |
| Gói bằng chứng | `verification/f005-ac52-closure-20261219/feature005-ac52-closure-20261220T0121Z.zip` |
| SHA-256 của gói | `41c8279a5f3f506d72c622bce96671cefd63654ad3b83f3148b7019649781171` |

Gói bằng chứng và các báo cáo trên giữ nguyên như lúc nộp, nên vẫn ghi "chưa nghiệm thu". Biên bản này là trạng thái hiện hành. Các tài liệu trạng thái được cập nhật sau khi đóng gói, nên khác với bản trong gói.

## Việc còn mở

| Việc | Người quyết định |
|---|---|
| 32 mục trong phiếu duyệt thiết kế | Chủ dự án |
| Sơ đồ `INTEGRATED/04` và ghi chú mới trong `INTEGRATED/02`, `INTEGRATED/03`: chỉ thị nghiệm thu không nhắc riêng, nên chưa ghi là đã duyệt | Chủ dự án |
| Commit, push, merge, triển khai, Feature 006 | Chủ dự án, bằng chỉ thị riêng |

## Nguyên văn chỉ thị của chủ dự án

> [T]ôi nghiệm thu Feature 005 trong phạm vi trình diễn và nghiên cứu dựa trên hồ sơ kiểm định cuối. Hãy ghi rõ trong biên bản thời gian phê duyệt và bàn giao đã đo, tác động chờ 7–9 giây trên mọi Company, giới hạn dữ liệu tổng hợp và việc chưa đủ điều kiện vận hành hằng ngày. Giữ nguyên 32 mục design-review để tôi duyệt riêng. Chưa commit, push, merge hoặc triển khai.
