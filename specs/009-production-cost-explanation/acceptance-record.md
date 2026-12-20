# Biên bản nghiệm thu Feature 009 – Giải thích giá thành sản xuất

**Ngày**: 2026-12-20 · **Người nghiệm thu**: chủ dự án
**Phạm vi nghiệm thu**: **trình diễn và nghiên cứu**. **Chưa** cho phép triển khai vận hành, push hoặc merge.

## Quyết định của chủ dự án (nguyên văn)

> Tôi nghiệm thu Feature 009 cho trình diễn và nghiên cứu, dựa trên kết quả kiểm định cuối và lượt hồi quy 006–008 đạt 100/100. Biên bản phải ghi rõ đây là dashboard giải thích giá trị đã ghi nhận và khoản ước tính, chưa phải giá thành thực tế đầy đủ; WIP lô B chưa thể kết luận và quyền xem giá chỉ được chấp nhận cho site demo. Giữ các mục CHK002, 004, 006, 008, 010 ở trạng thái chờ xác nhận tương ứng; không tự đánh dấu thay tôi. Gắn đúng final-qualification.md của Feature 009 vào hồ sơ. Chưa cho phép triển khai vận hành, push hoặc merge.

## Hồ sơ gắn kèm

| Hồ sơ | SHA-256 |
|---|---|
| [final-qualification.md](final-qualification.md): hồ sơ kiểm định cuối của Feature 009 | `397ad03c482e208cdf6c7d5bcfc3b0357b483d4ace9e161f45ef7813f849a4cb` |
| [qualification/SHA256SUMS](qualification/SHA256SUMS): danh mục 63 tệp bằng chứng | `7da6b00fb64669d1037b8f1a2336b09469668ae99192ef9cbb865cf7133bdf82` |

**Cơ sở**: kiểm định cuối và hồi quy 006–008 đạt **100/100** trên mã hiện tại ([đối chiếu](qualification/regression-006-008/restore-check.md)). Dữ liệu tổng hợp trên site cô lập `led-f009-demo.localhost`, phát hành Feature 003 tắt.

## Nội dung được nghiệm thu và giới hạn

1. **Dashboard giải thích giá trị đã ghi nhận và khoản ước tính. Đây chưa phải giá thành thực tế đầy đủ.** Chưa tách nhân công và khấu hao, chưa có chi phí sản xuất chung và bảng lương.
2. **Hàng đang làm (WIP) của lô B chưa thể kết luận.** Lệnh `MFG-WO-2026-00003` mới nhập 100 trên 320 đèn, dùng tồn đầu kỳ giá tượng trưng và kho sản xuất dùng chung. 9.739.812,5 là ước tính. 7.271,88 một đèn không phải bằng chứng tiết kiệm.
3. **Quyền xem giá chỉ được chấp nhận cho site demo** `led-f009-demo.localhost`: Production Manager, Auditor, Manufacturing Manager, System Manager. Quyết định này không áp dụng cho site khác hay vận hành. Quyền native của ERPNext không đổi, nên Planner vẫn thấy một số giá trên chứng từ native.

Các giới hạn khác: mục 12 của hồ sơ kiểm định cuối.

## Mục checklist chờ xác nhận

| Mã | Đang chờ | Trạng thái |
|---|---|---|
| CHK002 | Chủ dự án xác nhận quy tắc chọn định mức theo ngày bắt đầu lệnh | Chờ xác nhận |
| CHK004 | Một người không chuyên đọc thử phần kho dùng chung | Chờ xác nhận |
| CHK006 | Xác nhận danh sách vai trò; hiện chỉ chấp nhận cho site demo | Chờ xác nhận |
| CHK008 | Kế toán xem nhãn tiếng Việt | Chờ xác nhận |
| CHK010 | Người trình bày diễn tập và ghi thời gian thật | Chờ xác nhận |

Các mục CHK001, 003, 005, 007, 009 có đề xuất "đạt" nhưng cũng **chưa được đánh dấu**. Cả 10 ô trong [checklist](checklists/reviewer.md) còn trống; chỉ chủ dự án đánh dấu.

## Không thuộc nghiệm thu này

- Triển khai vận hành, push, merge.
- Nghiệm thu hành trình tích hợp 001–008, các checklist của Feature khác và các BPMN chưa duyệt.

## Phiên bản được nghiệm thu

Nhánh `009-production-cost-explanation`, nền `8d665b5` cộng các thay đổi của vòng kiểm định. Ngày 2026-12-20, sau quyết định trên, chủ dự án cho phép một commit cục bộ cho các thay đổi này, không push hoặc merge. Đó là commit đầu tiên chứa biên bản này.
Mã băm từng tệp mã và kiểm thử: [acceptance-009.sha256](acceptance-009.sha256). Kiểm tra từ gốc worktree: `sha256sum -c specs/009-production-cost-explanation/acceptance-009.sha256`.
