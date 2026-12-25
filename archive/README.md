# Lưu trữ

Phần còn dùng được của sản phẩm cũ (tính năng 001 đến 009). Không sửa nội dung và **không dùng làm kết quả của sản phẩm hiện tại**.

| Thư mục | Nội dung | Dùng để làm gì |
|---|---|---|
| `bpmn/NATIVE/` | Ba quy trình của ERPNext gốc, khi chưa có app `led_planning` | Viết phần hiện trạng của báo cáo |
| `research_data/integrated/` | Cấu hình và kết quả tóm tắt của ba thí nghiệm cũ | Tham khảo cách làm thí nghiệm so sánh dự báo mà đề cương nêu |
| `research_data/frozen_sources/` | Mã nguồn đã chạy ba thí nghiệm đó | Tra cách tính |
| `research_data/P08-RESUME-*/` | Dữ liệu tổng hợp đầu vào | Đi cùng mã nguồn |

Ba thí nghiệm so sánh Seasonal Naive, WLS và PPC-WLS trên dữ liệu tổng hợp:

- **EXP-01**: một mốc dự báo, chỉ để thăm dò.
- **EXP-02**: năm bộ dữ liệu, 120 lượt đánh giá; đo sai số dự báo, thiếu chip LED và giờ máy.
- **EXP-03**: phân tích tiếp dữ liệu của EXP-02; đo tồn kho, tỷ lệ đáp ứng và chi phí theo điểm giả định, không phải tiền thật.

Mã nguồn của sản phẩm cũ khác mã hiện tại. Muốn dùng các con số này trong báo cáo thì phải ghi rõ là kết quả của phiên bản trước, hoặc chạy lại.

## Phần đã gỡ ngày 25/12/2026

Theo yêu cầu của chủ dự án, thư mục này được rút từ 32 MB còn 1,5 MB. Đã gỡ: đặc tả 001 đến 009 và các lần tích hợp, tài liệu bối cảnh cũ,
BPMN tích hợp cũ, dữ liệu thô của EXP-02 và EXP-03. Tất cả vẫn xem được trong lịch sử Git, tại
[commit `6727e61`](https://github.com/HthoReyy/led-manufacturing-erpnext-release/tree/6727e6107090b7b25cf8dfba1d65ef80d6edda25/archive).
Mã nguồn của sản phẩm cũ nằm ở [commit `7fe9f6a`](https://github.com/HthoReyy/led-manufacturing-erpnext-release/tree/7fe9f6a0db52d4cad3988924ce281f3aaf3ae813).

Lệnh kiểm tra lại EXP-02 và EXP-03 trong `frozen_sources/tools/` cần dữ liệu thô, nên phải lấy từ commit trên.
