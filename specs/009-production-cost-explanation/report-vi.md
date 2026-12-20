# Giải thích giá thành sản xuất – Báo cáo trước hội đồng

**Đề tài**: hệ thống lập kế hoạch và điều hành sản xuất đèn LED trên ERPNext · **Feature 009** · 2026-12-20
**Dữ liệu tổng hợp** trên site thử nghiệm riêng. Đơn vị tiền: đồng.

## 1. Kết quả chính

Người quản lý mở một màn hình từ Work Order và biết: một sản phẩm đáng ra tốn bao nhiêu, lô này đã ghi nhận bao nhiêu, lệch ở đâu, và số nào chưa đủ căn cứ.

| | Lô D: 50 đèn 9W, đã xong | Lô B: 320 đèn 12W, mới nhập 100 |
|---|---|---|
| Định mức một đèn | 215.695 | 215.695 |
| Giá trị đã ghi một đèn | **219.219** | 7.271,88 |
| Chênh lệch | **+3.524 (+1,6%)** | không kết luận được |
| Trạng thái | Đã ghi nhận, còn thiếu dữ liệu | Tạm tính |

Đây là **giá trị đã ghi nhận cộng khoản ước tính**, chưa phải giá thành thực tế đầy đủ. Mục 5 nêu phần còn thiếu.

## 2. Định mức của một đèn 9W

| Khoản | Cách tính | Số tiền |
|---|---|---|
| Module LED: vật tư | mạch nhôm 18.000 + 6 chip × 2.400 + keo tản nhiệt 3.000 | 35.400 |
| Bộ nguồn: vật tư | mạch 35.000 + IC 28.000 + 2 đầu nối × 3.500 + dây 5.000 | 75.000 |
| Vật tư lắp đèn | vỏ 42.000 + tản nhiệt 38.000 + tấm tán quang 12.000 + dây 5.000 + thùng 6.000 | 103.000 |
| **Tổng vật tư** | | **213.400** |
| Công đoạn làm module và bộ nguồn | 2 × 0,45 phút × 48.000/giờ | 720 |
| Công đoạn lắp, kiểm tra, đóng gói | 0,5 phút × 60.000 + 0,75 phút × 72.000 + 0,25 phút × 42.000 (theo giờ) | 1.575 |
| **Tổng công đoạn** | | **2.295** |
| **Định mức** | | **215.695** |

Nguồn: BOM, bảng giá mua và đơn giá giờ trong ERPNext. Bản định mức được đóng băng, có người lập và người duyệt khác nhau.

## 3. Chi phí đã ghi nhận của lô D

| Khoản | Cả lô | Một đèn | Chứng từ | Loại số |
|---|---|---|---|---|
| Vật tư tiêu hao | 10.874.200 | 217.484 | Sổ kho của hai phiếu Manufacture | Đã ghi nhận |
| Công đoạn | 86.750 | 1.735 | Job Card: 82,5 phút × đơn giá giờ | **Chi phí ước tính theo giờ thực** |
| **Giá trị thành phẩm** | **10.960.950** | **219.219** | Sổ kho của thành phẩm | Đã ghi nhận |

## 4. Vì sao lệch 176.200 đồng

| Nguyên nhân | Cả lô | Một đèn | Giải thích |
|---|---|---|---|
| Giá vật tư | +84.200 | +1.684 | Vỏ nhôm mua đắt hơn 1.500 mỗi cái. Module đắt hơn 624 vì giá chip tăng và lắp lâu hơn. Tấm tán quang rẻ hơn 500 |
| Lượng tiêu hao | +84.000 | +1.680 | Dùng 52 vỏ nhôm cho 50 đèn |
| Thời gian công đoạn | +8.000 | +160 | Lắp ráp 30 phút thay vì 25. Kiểm tra điện 40 phút thay vì 37,5 |
| Chưa giải thích được | 0 | 0 | |
| **Tổng** | **+176.200** | **+3.524** | |

**Đọc kết quả**: hai vỏ nhôm dùng thêm tốn gần bằng toàn bộ ảnh hưởng của giá mua. Công đoạn chỉ chiếm khoảng 1% giá thành đã ghi, nên trong ví dụ này vật tư đáng xem trước giờ lắp.

Lô D là tình huống kiểm thử: giá mua, hai vỏ dùng thêm và giờ dài hơn được đặt trước để xem hệ thống có tìm ra đúng không.

## 5. Vì sao lô B chưa kết luận được

1. **Chưa xong.** Mới nhập 100 trên 320. Hệ thống không chia toàn bộ chi phí lô cho 100 đèn đầu. Khoảng 9,74 triệu đồng được để riêng ở hàng đang làm.
2. **Tồn đầu kỳ của dữ liệu demo có giá tượng trưng 1.000 đồng.** Vì vậy một đèn chỉ ghi 7.271,88 đồng. Đây không phải là tiết kiệm. Màn hình cảnh báo giá lệch hơn 50%.
3. **Kho sản xuất dùng chung.** Tản nhiệt xuất cho lô B giá 38.000, nhưng ERPNext lấy hàng cũ của lệnh khác giá 1.000 trước. Hệ thống tách riêng ảnh hưởng này: −3.700.000.

## 6. Phần nào của ai

| ERPNext native | LED Planning (Feature 009) |
|---|---|
| BOM, Workstation, Work Order, Job Card | Bản định mức phân tích, có phiên bản và duyệt |
| Phiếu kho, sổ kho, định giá FIFO, sổ cái | Đọc sổ kho, tách phần của sản phẩm đạt và phần đang làm |
| Cộng giờ Job Card × đơn giá giờ vào thành phẩm | Tách chênh lệch theo nguyên nhân, hiện phần không giải thích được |
| Quyền trên chứng từ | Từ chối cả câu trả lời nếu người xem thiếu quyền ở một nguồn |

Feature 009 chỉ đọc. Nó không ghi sổ kho, không ghi sổ cái, không đổi cách định giá tồn kho.

## 7. Dữ liệu còn thiếu và cách thu thập

| Còn thiếu | Vì sao | Cách thu thập |
|---|---|---|
| Nhân công và khấu hao tách riêng | Mỗi trạm chỉ có một đơn giá gộp "Labor and Utilities" | Khai từng thành phần chi phí trên Workstation, kèm bảng lương và bảng khấu hao |
| Chi phí sản xuất chung | Không có chứng từ hay quy tắc | Phòng kế toán duyệt một tỷ lệ, ghi vào bản định mức |
| Nhân công thực trả | Chưa có bảng lương | Đối chiếu bảng lương với giờ Job Card theo kỳ |
| Chi phí lưu kho, bán hàng | Chưa có chứng từ | Theo dõi riêng. Không cộng vào giá thành sản xuất |
| Lý do dùng thêm vật tư, làm lâu hơn | ERPNext không bắt buộc ghi | Ghi lý do khi nộp Job Card hoặc phiếu kho |
| Giá tồn đầu kỳ đúng | Dữ liệu demo dùng giá tượng trưng | Kiểm kê và nhập giá gốc trước khi vận hành |

Khi người lập khai một tỷ lệ **giả định**, màn hình tách được các khoản nhưng ghi rõ "có giả định". Tổng đã ghi không đổi.

## 8. Đã kiểm thế nào

- 42 phép đối chiếu bằng truy vấn riêng: mọi số khớp Work Order, Job Card, phiếu kho và sổ kho.
- 48 phép thử quyền: vai trò không được xem bị từ chối và không nhận được số nào.
- Đã thử hủy phiếu, trả vật tư, thiếu giờ, tính lại giá trị kho. Các phần chênh lệch luôn cộng đúng bằng tổng.
- Xem dashboard không làm đổi chứng từ, tồn kho, sổ kho hay sổ cái.
- Chức năng cũ 006–008: 100 phép thử chạy lại, đều đạt.

Chi tiết: [evidence.md](evidence.md).

## 9. Giới hạn và hướng phát triển

**Giới hạn**: dữ liệu tổng hợp, quy mô nhỏ, chưa có người dùng thật. Không truy được vật lý lô hàng nào vào lệnh nào khi kho dùng chung. Chưa hỗ trợ BOM có phụ phẩm và phiếu tháo rời. Kết quả chứng minh cách tính đúng, không chứng minh hiệu quả trong nhà máy.

**Hướng phát triển**: kho WIP riêng theo lệnh hoặc theo lô; tách thành phần chi phí trạm; lý do chênh lệch bắt buộc; xu hướng giá thành theo thời gian; đối chiếu bảng lương và khấu hao theo kỳ.
