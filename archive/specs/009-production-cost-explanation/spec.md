# Feature 009 – Giải thích giá thành sản xuất

**Nhánh**: `009-production-cost-explanation` · **Ngày**: 2026-12-20
**Phạm vi**: chủ dự án duyệt ngày 2026-12-20, cho phép lập kế hoạch rồi triển khai ngay ([ủy quyền](owner-authorization.md)).
**Nghiệm thu**: 2026-12-20, chỉ cho trình diễn và nghiên cứu ([biên bản](acceptance-record.md)). Chưa cho vận hành.

## 1. Vấn đề và phạm vi

Người quản lý thấy một con số giá trị thành phẩm trong ERPNext nhưng không biết nó gồm những gì, khác định mức ở đâu, và phần nào mới là ước tính.
Feature 009 thêm một màn hình **chỉ đọc** giải thích điều đó cho từng thành phẩm và từng Work Order.

**Trong phạm vi**: định mức phân tích có phiên bản; chi phí đã ghi nhận của lô; chênh lệch; nguồn số liệu; trạng thái đủ dữ liệu.
**Ngoài phạm vi**: giá bán, biên lợi nhuận, định giá khách hàng, kế toán mới, đổi phương pháp định giá tồn kho, ghi Stock Ledger hay sổ cái.

## 2. Người dùng

| Vai trò | Được làm |
|---|---|
| LED Production Manager, LED Auditor, Manufacturing Manager, System Manager | Xem giá thành |
| LED Master Data Manager, Manufacturing Manager | Lập định mức (bản nháp) |
| LED Production Manager, Manufacturing Manager, khác người lập | Duyệt định mức |
| Planner, Purchasing, Warehouse, Shop Floor, Sales | Không xem giá thành |

Planner không được cấp vì Feature 005 đã chốt Planner không nhận giá từ đề xuất mua. Chủ dự án có thể mở thêm sau.

## 3. Câu chuyện người dùng

- **US1 – Định mức hình thành từ đâu.** Chọn thành phẩm, thấy chi phí một đơn vị tách theo khoản, kèm BOM, bảng giá, thời gian và đơn giá giờ đã dùng.
- **US2 – Lô này đã tốn gì.** Chọn Work Order, thấy lượng kế hoạch, đã nhập, đang làm; vật tư, công đoạn, giá trị thành phẩm; mỗi số mở được chứng từ.
- **US3 – Khác định mức ở đâu, vì sao.** Thấy từng khoản chênh lệch cộng lại đúng bằng tổng, và phần không giải thích được.
- **US4 – Số nào chưa chắc.** Thấy trạng thái và danh sách dữ liệu còn thiếu hoặc mới là giả định.

## 4. Quy tắc nghiệp vụ

| Mã | Quy tắc |
|---|---|
| BR-01 | Định mức gắn với Company, Item, BOM, UOM kho, ngày hiệu lực và quy mô lô; lưu lại giá, thời gian, đơn giá giờ và nguồn tại lúc lập |
| BR-02 | Định mức đã lập không sửa được nội dung. Đã duyệt thì không hủy, không xóa. Muốn đổi phải lập phiên bản mới có ngày hiệu lực sau mọi phiên bản đã duyệt và không sớm hơn hôm nay |
| BR-03 | Lệnh được so với bản đã duyệt, cùng BOM, còn hiệu lực mới nhất tại ngày bắt đầu lệnh. Người xem có thể chọn bản khác; màn hình nói rõ bản đó khác BOM hoặc được duyệt sau |
| BR-04 | Bán thành phẩm: lệnh dùng BOM một cấp coi bán thành phẩm là một dòng ở giá trị xuất kho. Lệnh dùng BOM nhiều cấp dùng vật tư và công đoạn của mọi cấp. Không bao giờ cộng cả hai |
| BR-05 | Đơn giá giờ native là khoản gộp. Chỉ tách thành nhân công, máy, sản xuất chung khi định mức khai tỷ lệ cộng đúng 100% kèm nguồn. Tách không làm đổi tổng |
| BR-06 | Phân bổ sản xuất chung ngoài đơn giá giờ là tùy chọn, có nguồn, hiện riêng và **không** cộng vào giá trị ERPNext đã ghi |
| BR-07 | Vật tư tiêu hao và thành phẩm lấy từ Stock Ledger chưa hủy của chứng từ thuộc lệnh. Chứng từ hủy không tính |
| BR-08 | Chi phí công đoạn = giờ Job Card đã submit × đơn giá, gọi là ước tính. Phần thuộc thành phẩm = chi phí × sản phẩm đạt / sản phẩm công đoạn đã hoàn thành. Phần còn lại là hàng đang làm |
| BR-09 | Định mức so sánh = định mức một đơn vị × số sản phẩm **đạt đã nhập**, không phải số kế hoạch |
| BR-10 | Chênh lệch vật tư: giá = (giá xuất cho lệnh − giá định mức) × lượng dùng; lượng = (lượng dùng − lượng định mức) × giá định mức; kho WIP dùng chung = (giá tiêu hao − giá xuất cho lệnh) × lượng dùng |
| BR-11 | Chênh lệch công đoạn: thời gian = (phút thực − phút định mức) × đơn giá định mức; đơn giá = (đơn giá thực − định mức) × phút thực |
| BR-12 | Tổng các khoản chênh lệch + phần không giải thích được = giá trị thành phẩm đã ghi − định mức. Phần không giải thích được luôn hiện |
| BR-13 | Thiếu dữ liệu thì hiện "chưa đủ dữ liệu". Không dùng 0 |
| BR-14 | Đọc không khóa ghi, không tạo, sửa hay submit chứng từ nào |
| BR-15 | Máy chủ từ chối toàn bộ câu trả lời khi người dùng không đọc được Company, Work Order, BOM, mọi kho, phiếu kho hoặc Job Card của lệnh. Chứng từ tham khảo không đọc được thì chỉ ẩn dòng đó |
| BR-16 | Bảng tổng hợp và bảng nguyên nhân dùng **cùng một cách chia cấp**: theo BOM mà lệnh dùng. Lệnh một cấp có thêm bảng "nhìn qua mọi cấp", cùng tổng, tách công đoạn nằm trong bán thành phẩm ra khỏi vật tư. Khoản này chuyển chỗ, không cộng thêm |
| BR-17 | Công đoạn nằm trong bán thành phẩm và tên lệnh làm ra nó chỉ hiện khi sổ kho chứng minh được. Không chứng minh được thì hiện "chưa đủ dữ liệu" |
| BR-18 | Không nêu số chênh lệch tổng quan khi lệnh chưa hoàn tất, giá lệch trên 50%, kho dùng chung đã làm đổi giá, đang tính lại giá kho, thiếu giờ, lượng không khớp hoặc còn khoản chưa giải thích. Màn hình ghi "Chưa kết luận" |

BR-16, BR-17, BR-18 và AC-12, AC-13 được làm rõ ở vòng kiểm định 2026-12-20, theo yêu cầu của chủ dự án ([hồ sơ](final-qualification.md)). Chúng không đổi công thức chênh lệch hay tổng.

## 5. Trạng thái của lô

| Trạng thái | Điều kiện |
|---|---|
| Chưa có thành phẩm | Chưa nhập sản phẩm đạt nào |
| Tạm tính | Work Order chưa hoàn tất |
| Đã ghi nhận, còn thiếu dữ liệu | Hoàn tất, nhưng còn khoản thiếu nguồn hoặc còn chênh lệch chưa giải thích |
| Đã ghi nhận, có giả định | Hoàn tất, nhưng bản định mức dùng tỷ lệ tách hoặc quy tắc phân bổ là giả định |
| Đã ghi nhận + ước tính | Hoàn tất, đủ nguồn theo các quy tắc trên. Chi phí công đoạn vẫn là ước tính |

## 6. Tiêu chí chấp nhận

| Mã | Tiêu chí |
|---|---|
| AC-01 | Định mức BOM nhiều cấp: tổng theo một cấp bằng tổng theo mọi cấp; không tính trùng |
| AC-02 | UOM quy đổi, BOM có số lượng khác 1, tỷ lệ hao hụt chuẩn và công đoạn thời gian cố định cho đúng số |
| AC-03 | Các khoản chênh lệch cộng đúng bằng tổng, trong sai số làm tròn |
| AC-04 | Lô nhập một phần: chi phí một đơn vị chỉ dùng phần thuộc sản phẩm đã nhập; phần của hàng đang làm hiện riêng |
| AC-05 | Giá trị đã ghi khớp Work Order, Job Card, Stock Entry và Stock Ledger |
| AC-06 | Thiếu giờ, thiếu quy tắc phân bổ, chứng từ hủy, vật tư còn dư, repost chờ: có cảnh báo đúng |
| AC-07 | Định mức đã duyệt không sửa được; phiên bản mới không đổi kết quả so với phiên bản cũ |
| AC-08 | Vai trò không được phép bị từ chối ở API, không nhận giá hay tổng |
| AC-09 | Xem dashboard không làm đổi chứng từ, Bin, Stock Ledger hay sổ cái |
| AC-10 | Mở từ Production Control và từ Work Order |
| AC-11 | Thời gian mở được đo và ghi lại |
| AC-12 | Chênh lệch từng nhóm ở bảng tổng hợp bằng tổng các nguyên nhân của nhóm đó; hai góc nhìn có cùng tổng định mức và tổng đã ghi |
| AC-13 | Lô chưa đủ căn cứ không hiện số chênh lệch ở ô tổng quan |

## 7. Giới hạn

- Không hỗ trợ lập định mức cho BOM có phụ phẩm, BOM theo dõi bán thành phẩm theo công đoạn, BOM tính công đoạn theo thành phẩm và vật tư không quản lý tồn. Hệ thống từ chối và nói lý do.
- Phiếu Disassemble: hiện cảnh báo và không kết luận chênh lệch. Đã kiểm bằng chứng từ native rồi hoàn tác.
- Truy công đoạn trong bán thành phẩm dừng ở 50 lần nhập trong một kho; quá mức đó thì báo chưa đủ dữ liệu.
- Kho WIP dùng chung: giá trị hàng đang làm là ước tính theo giá đã xuất cho lệnh.
- Không truy được vật lý phiếu nhận nào cấp hàng cho lệnh nào. Giá mua và giá nhập chỉ là tham khảo.
- Đồng tiền là đồng tiền của Company.
