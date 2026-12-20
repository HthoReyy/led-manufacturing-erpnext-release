# Giải thích giá thành sản xuất – Báo cáo trước hội đồng

**Đề tài**: hệ thống lập kế hoạch và điều hành sản xuất đèn LED trên ERPNext · **Feature 009** · 2026-12-20
**Dữ liệu tổng hợp** trên site thử nghiệm riêng. Đơn vị tiền: đồng. Chủ dự án nghiệm thu cho trình diễn và nghiên cứu, chưa cho vận hành.

## 1. Kết quả chính

Người quản lý mở một màn hình và biết: một sản phẩm đáng ra tốn bao nhiêu, lô này đã ghi nhận bao nhiêu, lệch ở đâu, và khi nào chưa nên kết luận.

| | Lô D: 50 đèn 9W, đã xong | Lô B: 320 đèn 12W, mới nhập 100 |
|---|---|---|
| Định mức một đèn | 215.695 | 215.695 |
| Giá trị đã ghi một đèn | **219.219** | 7.271,88, chưa có ý nghĩa kinh tế |
| Chênh lệch | **+3.524 (+1,6%)** | **Chưa kết luận** |
| Còn trong sản xuất | 0 | khoảng 9,74 triệu, ước tính |

Đây là **giá trị đã ghi nhận cộng phần ước tính**, chưa phải giá thành thực tế đầy đủ. Mục 7 nêu phần còn thiếu.

## 2. Các từ dùng trong báo cáo

| Từ | Nghĩa |
|---|---|
| Định mức | Số tiền một sản phẩm **đáng ra** tốn, theo danh sách vật tư (BOM), bảng giá và thời gian chuẩn |
| Bán thành phẩm | Bộ phận tự làm trước, ở đây là module LED và bộ nguồn |
| Đã ghi nhận | Có trong sổ kho của ERPNext |
| Ước tính | Tính từ giờ làm đã ghi × đơn giá giờ, hoặc lượng còn lại × giá đã xuất |
| Giá trị thành phẩm | Giá trị sổ kho của đèn **đạt đã nhập kho** |
| Còn trong sản xuất | Giá trị của phần chưa thành đèn hoàn chỉnh |
| Chưa giải thích được | Phần chênh lệch còn lại sau khi trừ mọi lý do |
| Chưa đủ dữ liệu | Không có chứng từ. Không viết thành 0 |

## 3. Định mức của một đèn 9W

| Khoản | Cách tính | Số tiền |
|---|---|---|
| Module LED: vật tư | mạch nhôm 18.000 + 6 chip × 2.400 + keo tản nhiệt 3.000 | 35.400 |
| Bộ nguồn: vật tư | mạch 35.000 + IC 28.000 + 2 đầu nối × 3.500 + dây 5.000 | 75.000 |
| Vật tư lắp đèn | vỏ 42.000 + tản nhiệt 38.000 + tấm tán quang 12.000 + dây 5.000 + thùng 6.000 | 103.000 |
| **Tổng vật tư mua** | | **213.400** |
| Công đoạn làm module và bộ nguồn | 2 × 0,45 phút × 48.000/giờ | 720 |
| Công đoạn lắp, kiểm tra, đóng gói | 0,5 phút × 60.000 + 0,75 phút × 72.000 + 0,25 phút × 42.000 (theo giờ) | 1.575 |
| **Định mức** | | **215.695** |

Bản định mức có người lập và người duyệt khác nhau. Duyệt rồi thì không sửa được.

**Vì sao đèn 12W cũng là 215.695?** Dữ liệu mẫu khai cùng danh sách vật tư và công đoạn cho hai loại đèn. Đã kiểm: mỗi lệnh dùng đúng BOM và bản định mức của mình. Đèn 12W thật thường sẽ khác.

## 4. Lô D: đã ghi nhận gì

| Khoản | Định mức | Đã ghi hoặc ước tính | Chênh lệch |
|---|---|---|---|
| Vật tư và bán thành phẩm đã dùng | 10.706.000 | 10.874.200 | +168.200 |
| Công đoạn của lệnh lắp đèn (ước tính theo giờ) | 78.750 | 86.750 | +8.000 |
| **Giá trị thành phẩm, 50 đèn** | **10.784.750** | **10.960.950** | **+176.200** |

**Vì sao lệch 176.200 đồng**

| Lý do | Cả lô | Một đèn | Giải thích |
|---|---|---|---|
| Giá vật tư | +84.200 | +1.684 | Vỏ nhôm đắt hơn 1.500 mỗi cái. Module đắt hơn 624. Tấm tán quang rẻ hơn 500 |
| Lượng dùng | +84.000 | +1.680 | 52 vỏ nhôm cho 50 đèn |
| Thời gian công đoạn | +8.000 | +160 | Lắp ráp 30 phút thay vì 25. Kiểm tra điện 40 phút thay vì 37,5 |
| Chưa giải thích được | 0 | 0 | |
| **Tổng** | **+176.200** | **+3.524** | |

Hai vỏ dùng thêm cũng mua giá cao hơn. Phần đắt hơn đó (3.000 đồng) chỉ tính một lần, trong "giá vật tư".

**Đọc kết quả**: hai vỏ nhôm dùng thêm tốn gần bằng toàn bộ ảnh hưởng của giá. Công đoạn chiếm khoảng 1% giá trị. Người quản lý nên xem vật tư trước giờ lắp.

Lô D là tình huống kiểm thử: giá mua, hai vỏ dùng thêm và giờ dài hơn được đặt trước để xem hệ thống có tìm ra đúng không.

## 5. Công đoạn nằm bên trong bán thành phẩm

Module và bộ nguồn vào lệnh lắp đèn với giá đã gồm cả công làm ra chúng. Nếu tách phần công đó ra, tổng vẫn như cũ:

| Khoản | Định mức | Đã ghi hoặc ước tính | Chênh lệch |
|---|---|---|---|
| Vật tư mua của mọi cấp | 10.670.000 | 10.837.000 | +167.000 |
| Công đoạn làm module và bộ nguồn | 36.000 | 37.200 | +1.200 |
| Công đoạn của lệnh lắp đèn | 78.750 | 86.750 | +8.000 |
| **Tổng** | **10.784.750** | **10.960.950** | **+176.200** |

**Đính chính**: bản báo cáo đầu so định mức theo bảng này với số đã ghi theo bảng ở mục 4, nên vật tư có vẻ lệch +204.200 và công đoạn −28.000. Tổng không sai, nhưng 36.000 đồng nằm sai chỗ. Màn hình và báo cáo đã sửa.

## 6. Vì sao lô B chưa kết luận được

1. **Chưa xong.** Mới nhập 100 trên 320. Con số 7.271,88 chỉ là giá trị sổ kho của 100 đèn đó chia cho 100. Phần của 220 đèn còn lại được để riêng.
2. **Hàng tồn ban đầu có giá tượng trưng 1.000 đồng.** Vì vậy giá trị đã ghi rất thấp. Đây không phải tiết kiệm.
3. **Kho sản xuất dùng chung.** ERPNext không cho biết món nào thuộc lệnh nào. Khoảng 9,74 triệu là ước tính: lượng còn lại × giá đã xuất cho lệnh. Theo sổ kho, số đã xuất trừ đã dùng là 13,38 triệu. Hai số lệch 3,7 triệu vì ERPNext lấy hàng cũ giá 1.000 trước.

## 7. Dữ liệu còn thiếu và cách thu thập

**Thuộc giá thành sản xuất, chưa có đủ**

| Còn thiếu | Vì sao | Cách thu thập |
|---|---|---|
| Nhân công và khấu hao tách riêng | Mỗi trạm chỉ có một đơn giá gộp | Khai từng thành phần trên Workstation, kèm bảng lương và bảng khấu hao |
| Chi phí sản xuất chung | Không có chứng từ hay quy tắc | Phòng kế toán duyệt một tỷ lệ, ghi vào bản định mức |
| Nhân công thực trả | Chưa có bảng lương | Đối chiếu bảng lương với giờ Job Card theo kỳ |
| Lý do dùng thêm, làm lâu hơn | ERPNext không bắt buộc ghi | Ghi lý do khi nộp Job Card hoặc phiếu kho |
| Giá tồn đầu kỳ đúng | Dữ liệu mẫu dùng giá tượng trưng | Kiểm kê và nhập giá gốc trước khi vận hành |

**Không thuộc giá thành sản xuất, theo dõi riêng**: lưu kho sau sản xuất, bán hàng, quản lý chung. Hao hụt bất thường cũng được tách riêng. Không phải khoản nào cũng được cộng vào giá trị thành phẩm; cách hạch toán do kế toán quyết định.

Khi người lập khai một tỷ lệ **giả định**, màn hình tách được các khoản nhưng ghi rõ "có giả định". Tổng đã ghi không đổi.

## 8. Phần nào của ai

| ERPNext native | LED Planning (Feature 009) |
|---|---|
| BOM, Workstation, Work Order, Job Card | Bản định mức phân tích, có phiên bản và duyệt |
| Phiếu kho, sổ kho, định giá FIFO, sổ cái | Đọc sổ kho, tách phần của đèn đạt và phần đang làm |
| Cộng giờ Job Card × đơn giá giờ vào thành phẩm | Tách chênh lệch theo lý do, hiện phần không giải thích được |
| Quyền trên chứng từ | Từ chối cả câu trả lời nếu người xem thiếu quyền ở một nguồn |

Feature 009 chỉ đọc. Nó không ghi sổ kho, không ghi sổ cái, không đổi cách định giá tồn kho.

**Ai xem được**: Production Manager, Auditor, Manufacturing Manager, System Manager. Planner không mở được màn hình này. Tuy vậy, Planner vẫn thấy một số giá trên BOM và phiếu kho, theo quyền có sẵn của ERPNext.

## 9. Đã kiểm thế nào

- Đối chiếu 62 phép với Work Order, Job Card, phiếu kho và sổ kho: đều khớp.
- 60 phép thử quyền: vai trò không được xem không nhận được số nào từ chức năng này.
- Đã thử hủy phiếu, trả vật tư, thiếu giờ, tính lại giá kho, hao hụt và tháo rời thành phẩm.
- Xem màn hình không làm đổi chứng từ, tồn kho, sổ kho hay sổ cái.
- 584 test tính toán và 72 test giao diện của toàn ứng dụng: đều đạt.
- 100 phép thử của chức năng 006–008: chạy lại sau lần sửa cuối, đều đạt.

Chi tiết: [hồ sơ kiểm định cuối](final-qualification.md).

## 10. Giới hạn và hướng phát triển

**Giới hạn**: dữ liệu tổng hợp, quy mô nhỏ, chưa có người dùng thật. Kho dùng chung nên không biết chắc món nào thuộc lệnh nào. Chưa hỗ trợ BOM có phụ phẩm. Kết quả cho thấy cách tính đúng với chứng từ, chưa chứng minh hiệu quả trong nhà máy.

**Hướng phát triển**, chưa được duyệt: kho sản xuất riêng theo lệnh hoặc theo lô; tách thành phần chi phí trạm; lý do chênh lệch bắt buộc; xu hướng theo thời gian; đối chiếu bảng lương và khấu hao theo kỳ.
