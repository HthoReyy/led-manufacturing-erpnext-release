# Sơ đồ quy trình BPMN 2.0

Mười một sơ đồ của sản phẩm hiện tại: một sơ đồ tổng quan và mười quy trình chi tiết. Mỗi quy trình có:

- tệp `.md`: sơ đồ, phiếu quy trình, bảng các bước kèm quy tắc và chứng từ, tình huống chạy thử, phân tích, giả định;
- tệp `.bpmn`: mở và sửa bằng [demo.bpmn.io](https://demo.bpmn.io) (kéo tệp vào trang) hoặc Camunda Modeler;
- tệp `.svg` và `.png`: ảnh đen trắng để chèn vào báo cáo.

![Tổng quan](QT-00_tong_quan.svg)

| Mã | Quy trình | Ai làm chính | Bước trên trang Bảng kế hoạch |
|---|---|---|---|
| [QT-00](QT-00_tong_quan.md) | Tổng quan hoạch định sản xuất theo quý | Mọi vai trò | Tổng quan |
| [QT-01](QT-01_du_bao_ban.md) | Dự báo bán | Hệ thống, nhân viên kế hoạch | 1. Dự báo bán |
| [QT-02](QT-02_san_luong_va_lo.md) | Sản lượng, tồn an toàn và lô sản xuất | Hệ thống, nhân viên kế hoạch | 2. Sản lượng |
| [QT-03](QT-03_vat_tu_va_nha_cung_cap.md) | Vật tư và chọn nhà cung cấp | Hệ thống, nhân viên kế hoạch | 3. Vật tư và nhà cung cấp |
| [QT-04](QT-04_duyet_ke_hoach.md) | Duyệt kế hoạch | Quản lý sản xuất | Tổng quan, nút Duyệt kế hoạch |
| [QT-05](QT-05_mua_vat_tu.md) | Mua vật tư theo kế hoạch | Nhân viên mua hàng, kho | 3, nút Tạo Đơn mua hàng nháp, rồi ERPNext |
| [QT-06](QT-06_san_xuat_lo.md) | Sản xuất một lô | Tổ sản xuất, kho | 2, nút Tạo Lệnh sản xuất nháp, rồi ERPNext |
| [QT-07](QT-07_dieu_hanh_su_co.md) | Điều hành khi có sự cố hoặc bảo trì | Quản lý sản xuất | 4. Điều hành sản xuất |
| [QT-08](QT-08_theo_doi_ky.md) | Theo dõi kỳ đang chạy | Nhân viên kế hoạch | 1, nút So với đơn đã nhận |
| [QT-09](QT-09_gia_thanh_lo.md) | Giá thành lô và đóng kỳ | Quản lý sản xuất | 5. Giá thành lô |
| [QT-10](QT-10_sua_doi_ke_hoach.md) | Sửa đổi kế hoạch đã duyệt | Quản lý, nhân viên kế hoạch | Chứng từ LED Plan |

## Cách đọc

| Ký hiệu | Nghĩa |
|---|---|
| Vòng tròn nét mảnh / nét đậm | Bắt đầu / kết thúc |
| Vòng tròn đôi có đồng hồ hoặc phong bì | Chờ đến ngày / chờ nhận từ bên ngoài |
| Vòng tròn đôi nét đứt trên cạnh một ô | Việc xen ngang, không dừng ô đó |
| Ô có hình người, bàn tay | Người làm trên hệ thống, người làm ngoài hệ thống |
| Ô có bánh răng, bảng | Hệ thống tự tính, hệ thống quyết định theo quy tắc |
| Ô có dấu + | Quy trình con, có sơ đồ riêng |
| Hình thoi × | Chỉ đi một nhánh, theo câu trả lời |
| Hình thoi + | Các nhánh chạy song song, hoặc chờ đủ các nhánh |
| Hình trụ | Dữ liệu trong ERPNext được đọc hoặc ghi |
| Nét đứt giữa hai khung | Trao đổi với bên ngoài (nhà cung cấp) |

Sơ đồ mô tả quy trình, không dùng để chạy trong một công cụ tự động hóa (`isExecutable="false"`).

## Dùng trong báo cáo

- Hình rộng: đặt trang ngang (Layout → Orientation → Landscape). Với QT-00, QT-01, QT-02, QT-03, QT-06 nên in khổ A3 hoặc cắt đôi hình.
- Word 2016 trở lên chèn được `.svg`, phóng to không vỡ nét. Bản Word cũ thì dùng `.png`.
- Tên quy tắc `BR-…` tra ở [CO_SO_LY_THUYET.md](../CO_SO_LY_THUYET.md).

## Sửa sơ đồ

Mọi tệp trong thư mục này, trừ `README.md`, do [scripts/bpmn/build.py](../../scripts/bpmn/build.py) tạo từ
[scripts/bpmn/processes.py](../../scripts/bpmn/processes.py). Sửa `processes.py` rồi chạy `python scripts/bpmn/build.py --png`. Lệnh này cũng báo nếu có đường nối
đi xuyên qua ô, bước không tới được, hoặc câu hỏi thiếu câu trả lời. Sửa tay tệp `.bpmn` thì lần chạy sau sẽ ghi đè.

Quy trình vẽ theo mã nguồn của sản phẩm, không theo khảo sát doanh nghiệp thật. Giả định của từng sơ đồ nằm cuối tệp `.md` của nó.
Sơ đồ của quy trình ERPNext gốc và của sản phẩm cũ nằm ở [archive/bpmn](../../archive/bpmn).
