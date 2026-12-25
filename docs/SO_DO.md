# Sơ đồ phân tích và thiết kế

Dành cho người viết báo cáo và người đọc mã. Trang này có 31 sơ đồ UML, ERD, DFD và luồng chứng từ của sản phẩm hiện tại,
cộng 5 sơ đồ trong [THIET_KE_HE_THONG.md](THIET_KE_HE_THONG.md). Mỗi sơ đồ vẽ theo mã nguồn và chứng từ đang chạy,
kèm một đoạn ngắn nói nó trả lời câu hỏi nào.

- **Chèn vào báo cáo:** mỗi sơ đồ có sẵn ảnh `.svg` và `.png` trong [so-do/](so-do). Word dùng `.png`; LaTeX hoặc trang web dùng `.svg`.
- **GitHub báo "Unable to render rich display":** trang có nhiều sơ đồ nên máy chậm có thể vẽ không kịp. Tải lại trang, hoặc mở ảnh cùng số trong [so-do/](so-do).
- **Sửa sơ đồ:** sửa đoạn mã Mermaid ở trang này (hoặc dán vào [mermaid.live](https://mermaid.live)), rồi chạy `python scripts/diagrams.py` để xuất lại ảnh.
- **Quy trình nghiệp vụ** vẽ bằng BPMN nằm riêng ở [bpmn/](bpmn/README.md). Sơ đồ hoạt động ở đây nói về cách **hệ thống** xử lý, không lặp lại BPMN.

## Chọn sơ đồ cho từng chương

| Chương của báo cáo | Sơ đồ nên dùng |
|---|---|
| Phân tích yêu cầu | [SD-01 Use case](#sd-01-use-case) · [SD-02 Ngữ cảnh](#sd-02-ngữ-cảnh-dfd-mức-0) · [SD-03 DFD mức 1](#sd-03-luồng-dữ-liệu-dfd-mức-1) · [SD-06 Vòng đời một kế hoạch](#sd-06-vòng-đời-một-kế-hoạch) · [11 sơ đồ BPMN](bpmn/README.md) |
| Thiết kế chức năng | [SD-04 Luồng chứng từ](#sd-04-luồng-chứng-từ) · [SD-05 Bản đồ màn hình](#sd-05-bản-đồ-màn-hình) · hoạt động [SD-07](#sd-07-tính-kế-hoạch) đến [SD-14](#sd-14-tính-giá-thành-một-lô) |
| Thiết kế xử lý | Trình tự [Tính một kế hoạch](THIET_KE_HE_THONG.md#4-tính-một-kế-hoạch) và [SD-15](#sd-15-duyệt-kế-hoạch) đến [SD-22](#sd-22-giá-thành-lô) |
| Thiết kế dữ liệu | [ERD của kế hoạch](THIET_KE_HE_THONG.md#3-mô-hình-dữ-liệu) · [SD-26 ERD danh mục](#sd-26-erd-danh-mục) · [SD-27 ERD chứng từ](#sd-27-erd-chứng-từ) · [SD-28 Nguồn của các con số](#sd-28-nguồn-của-các-con-số) |
| Vòng đời đối tượng | [Kế hoạch](THIET_KE_HE_THONG.md#5-vòng-đời-của-kế-hoạch) · [SD-23 Đơn mua hàng](#sd-23-đơn-mua-hàng) · [SD-24 Lệnh sản xuất](#sd-24-lệnh-sản-xuất-và-thẻ-công-việc) · [SD-25 Lô](#sd-25-nhãn-trạng-thái-của-một-lô) |
| Kiến trúc và triển khai | [Kiến trúc](THIET_KE_HE_THONG.md#2-kiến-trúc) · [SD-29 Mô-đun](#sd-29-mô-đun-và-lớp) · [Triển khai Docker](THIET_KE_HE_THONG.md#10-triển-khai-bản-demo) |
| Ví dụ minh họa, thực nghiệm | [SD-30 Cây sản phẩm và đường công nghệ](#sd-30-cây-sản-phẩm-và-đường-công-nghệ) · [SD-31 Thời gian của một lô](#sd-31-thời-gian-của-một-lô) |

---

## A. Toàn cảnh

### SD-01 Use case

Ai dùng hệ thống để làm gì. Quyền thật được kiểm tra ở máy chủ; bảng quyền đầy đủ ở [HUONG_DAN_SU_DUNG.md](HUONG_DAN_SU_DUNG.md#2-ai-làm-gì).

<!-- so-do: SD-01_use_case -->
```mermaid
flowchart LR
  P["«actor»<br/>Nhân viên<br/>kế hoạch"]
  M["«actor»<br/>Quản lý<br/>sản xuất"]
  B["«actor»<br/>Nhân viên<br/>mua hàng"]
  subgraph SYS["Hệ thống hoạch định sản xuất LED"]
    U1(["Lập và tính kế hoạch"])
    U2(["Sửa tồn đầu kỳ,<br/>cách tính tồn an toàn"])
    U3(["Đổi nhà cung cấp"])
    U4(["Tạo Lệnh sản xuất nháp"])
    U5(["Duyệt hoặc hủy kế hoạch"])
    U6(["Áp dụng, gỡ phương án<br/>xử lý sự cố"])
    U7(["Xem năm bước của kế hoạch"])
    U8(["So kỳ đang chạy<br/>với đơn đã nhận"])
    U9(["So sánh phương án,<br/>tìm ngày bảo trì"])
    U10(["Tạo Đơn mua hàng nháp"])
    U11(["Gửi đơn mua, nhận hàng"])
    U12(["Gửi lệnh, ghi thẻ công việc,<br/>nhập kho thành phẩm"])
  end
  P --- U1 & U2 & U3 & U4 & U7 & U8 & U9 & U12
  U1 & U2 & U3 & U4 & U5 & U6 & U7 & U8 & U9 & U10 & U12 --- M
  U7 & U8 & U9 & U10 & U11 --- B
```

U11 và U12 làm trên chứng từ gốc của ERPNext, không phải trên trang Bảng kế hoạch.

### SD-02 Ngữ cảnh (DFD mức 0)

Hệ thống nhận gì, trả gì, cho ai. Khách hàng và khâu bán hàng nằm ngoài phạm vi; Đơn bán hàng chỉ được đọc làm lịch sử nhu cầu.

<!-- so-do: SD-02_ngu_canh -->
```mermaid
flowchart LR
  P["Nhân viên kế hoạch"]
  M["Quản lý sản xuất"]
  B["Nhân viên mua hàng"]
  W["Tổ sản xuất và kho"]
  S["Nhà cung cấp"]
  H(("0<br/>Hoạch định<br/>sản xuất LED"))
  SO[("Đơn bán hàng<br/>có sẵn trong ERPNext")]
  P -->|"kỳ bán, tồn đầu kỳ, lựa chọn"| H
  H -->|"dự báo, sản lượng, vật tư, cảnh báo"| P
  M -->|"duyệt, sự cố, phương án"| H
  H -->|"tiến độ, bốn phương án, giá thành"| M
  H -->|"Đơn mua hàng nháp"| B
  B -->|"gửi đơn, biên nhận mua hàng"| H
  H -->|"Lệnh sản xuất, Thẻ công việc"| W
  W -->|"giờ làm, số đạt, số hỏng, nhập kho"| H
  SO -->|"số lượng theo ngày giao"| H
  B -->|"Đơn mua hàng"| S
  S -->|"báo giá, hàng"| B
```

### SD-03 Luồng dữ liệu (DFD mức 1)

Bên trong tiến trình 0: bảy tiến trình và các kho dữ liệu mà chúng đọc, ghi. Số tiến trình trùng với thẻ trên trang.

<!-- so-do: SD-03_dfd_muc_1 -->
```mermaid
flowchart TB
  P["Nhân viên kế hoạch"]
  M["Quản lý sản xuất"]
  B["Nhân viên mua hàng"]
  W["Tổ sản xuất và kho"]
  P1(("1<br/>Dự báo bán"))
  P2(("2<br/>Sản lượng<br/>và lô"))
  P3(("3<br/>Vật tư, chọn<br/>nhà cung cấp"))
  PD(("Duyệt và<br/>tạo đơn nháp"))
  PE(("Thực hiện<br/>trên ERPNext"))
  P4(("4<br/>Điều hành"))
  P5(("5<br/>Giá thành"))
  D1[("D1 Đơn bán hàng")]
  D2[("D2 Định mức, máy, lịch")]
  D3[("D3 Giá, bậc giá,<br/>nhà cung cấp")]
  D4[("D4 LED Plan")]
  D5[("D5 Đơn mua, lệnh,<br/>thẻ, phiếu kho")]
  D6[("D6 Sự cố")]
  P -->|"kỳ bán"| P1
  D1 -->|"lịch sử theo ngày"| P1
  P1 -->|"dự báo, sai số"| P2
  P -->|"tồn đầu kỳ, mức phục vụ"| P2
  D2 -->|"giờ máy, công đoạn"| P2
  P2 -->|"lô và ngày làm"| P3
  D2 -->|"định mức nhiều cấp"| P3
  D3 -->|"báo giá, thời gian giao"| P3
  P1 & P2 & P3 -->|"kết quả đã tính"| D4
  D4 --> PD
  M -->|"duyệt"| PD
  PD -->|"đơn nháp"| D5
  B -->|"gửi đơn, nhận hàng"| PE
  W -->|"giờ, số đạt, số hỏng"| PE
  PE <--> D5
  D5 -->|"ngày giao thật"| D3
  D4 & D5 -->|"việc còn lại"| P4
  M -->|"sự cố, phương án"| P4
  P4 --> D6
  D6 -->|"máy dừng, tăng ca"| P4
  D4 -->|"giá chuẩn"| P5
  D5 -->|"chi phí thực tế"| P5
  P5 -->|"chênh lệch, nguyên nhân"| M
```

### SD-04 Luồng chứng từ

Mỗi chứng từ sinh ra từ đâu, ai bấm nút nào, và được dùng tiếp ở đâu. Cách thao tác từng chứng từ ở [HUONG_DAN_SU_DUNG.md](HUONG_DAN_SU_DUNG.md).

<!-- so-do: SD-04_luong_chung_tu -->
```mermaid
flowchart TB
  SO["Đơn bán hàng<br/><i>có sẵn, chỉ đọc</i>"]
  PL["<b>Kế hoạch LED</b><br/>Nháp → Đã duyệt"]
  PO["<b>Đơn mua hàng</b><br/>một đơn cho mỗi nhà cung cấp và ngày đặt"]
  PR["<b>Biên nhận mua hàng</b><br/>vật tư vào kho Stores"]
  PI["Hóa đơn mua hàng<br/><i>ngoài phạm vi</i>"]
  WO["<b>Lệnh sản xuất</b><br/>một lệnh cho mỗi lô"]
  JC["<b>Thẻ công việc</b><br/>một thẻ cho mỗi công đoạn"]
  SE["<b>Bút toán tồn kho</b>, loại Sản xuất<br/>trừ vật tư, nhập thành phẩm"]
  EV["<b>Sự cố sản xuất</b>"]
  C["Bước 5. Giá thành lô"]
  D["Bước 4. Điều hành"]
  T["Kỳ này đến nay"]
  SO -->|"Kế hoạch mới → Tạo và tính"| PL
  PL -->|"Mua hàng: Tạo Đơn mua hàng nháp"| PO
  PL -->|"Kế hoạch: Tạo Lệnh sản xuất nháp"| WO
  PO -->|"Gửi, rồi Tạo → Biên nhận mua hàng"| PR
  PO -.-> PI
  PR -->|"vật tư có trong kho"| SE
  WO -->|"Gửi: tự sinh thẻ"| JC
  JC -->|"giờ, số đạt, số hỏng"| SE
  WO -->|"Hoàn thành"| SE
  EV -->|"đổi ngày xong, chi phí tăng ca<br/>của lệnh còn nháp"| WO
  D -->|"Áp dụng"| EV
  PR -->|"giao đúng hẹn hay trễ"| PL
  WO -->|"số đã làm"| D
  WO -->|"số đã làm"| T
  SO -->|"số đã đặt trong kỳ"| T
  SE -->|"chi phí thực tế"| C
  PL -->|"giá chuẩn"| C
  classDef made fill:#e7f1ff,stroke:#1c6dd0
  class PL,PO,PR,WO,JC,SE,EV made
```

### SD-05 Bản đồ màn hình

Đi từ màn hình nào sang màn hình nào.

<!-- so-do: SD-05_ban_do_man_hinh -->
```mermaid
flowchart TB
  L["Đăng nhập"] --> W["Khu làm việc<br/>Kế hoạch LED"]
  W --> LS["Danh sách<br/>kế hoạch"] --> F["Chứng từ kế hoạch<br/>Kế hoạch · Thiết lập · Chi tiết"]
  W --> T0
  subgraph PG["Trang Bảng kế hoạch"]
    T0["Tổng quan"]
    T1["1. Dự báo bán"]
    T2["2. Sản lượng"]
    T3["3. Vật tư và<br/>nhà cung cấp"]
    T4["4. Điều hành<br/>sản xuất"]
    T5["5. Giá thành lô"]
  end
  T0 -->|"⋯"| N["Hộp Kế hoạch mới"]
  F <-->|"⋯ Mở chứng từ kế hoạch<br/>Mở bảng kế hoạch"| T0
  T2 --> D2["Hộp Sửa tồn đầu kỳ,<br/>hộp Tồn an toàn"]
  T3 --> D3["Hộp So sánh<br/>nhà cung cấp"]
  T3 --> SP["Hồ sơ<br/>nhà cung cấp"]
  T3 --> PO["Đơn mua hàng"] --> PR["Biên nhận<br/>mua hàng"]
  T2 --> WO["Lệnh sản xuất"]
  T4 --> WO
  T5 --> D5["Hộp Chi tiết<br/>giá thành"]
  D5 --> WO
  WO --> JC["Thẻ công việc"]
  WO --> SE["Bút toán tồn kho"]
```

---

## B. Sơ đồ hoạt động

Chấm đen là bắt đầu, vòng tròn đôi là kết thúc, hình thoi là quyết định, thanh đen là các việc chạy song song.
Sơ đồ dài được chia hai cột để vừa khổ A4: vòng tròn nét đứt **A** ở cuối cột trái nối với **A** ở đầu cột phải.

### SD-06 Vòng đời một kế hoạch

Toàn bộ công việc của một quý. Màu là người làm: **xanh dương** nhân viên kế hoạch, **cam** quản lý sản xuất, **xanh lá** mua hàng, kho và tổ sản xuất.

<!-- so-do: SD-06_hoat_dong_vong_doi -->
```mermaid
flowchart TB
  classDef dot fill:#000,stroke:#000,color:#000
  classDef bar fill:#000,stroke:#000,color:#000
  classDef link fill:#fff,stroke:#333,stroke-dasharray:3 2
  classDef kh fill:#e7f1ff,stroke:#1c6dd0,color:#111
  classDef ql fill:#fff3e0,stroke:#d9822b,color:#111
  classDef mh fill:#e8f7ec,stroke:#2e8b57,color:#111
  classDef ht fill:#f3f3f3,stroke:#777,color:#111

  s((" ")):::dot --> a1("Tạo và tính kế hoạch"):::kh
  a1 --> a2("Xem Cần chú ý và năm bước"):::kh --> d1{"Phải sửa?"}:::kh
  d1 -->|"Có"| a3("Sửa tồn đầu kỳ, tồn an toàn,<br/>nhà cung cấp, rồi tính lại"):::kh --> a2
  d1 -->|"Không"| d2{"Chấp nhận<br/>kế hoạch?"}:::ql
  d2 -->|"Chưa"| a3
  d2 -->|"Rồi"| a4("Duyệt: chốt số liệu"):::ql --> A1((A)):::link
  A2((A)):::link --> f1["───"]:::bar
  f1 --> a6("Tạo và gửi Đơn mua hàng"):::mh --> j1["───"]:::bar
  f1 --> a5("Tạo và gửi Lệnh sản xuất"):::kh --> j1
  j1 --> a7("Nhận vật tư, làm lô, nhập kho"):::mh --> d3{"Có sự cố?"}:::ql
  d3 -->|"Có"| a9("So sánh, áp dụng phương án"):::ql --> a8
  d3 -->|"Không"| a8("So với đơn đã nhận,<br/>sửa lệnh còn nháp"):::kh
  a8 --> d4{"Hết kỳ bán?"}:::kh
  d4 -->|"Chưa"| a7
  d4 -->|"Rồi"| a10("Xem giá thành,<br/>đánh dấu Đã đóng"):::ql --> e(((" ")))
```

### SD-07 Tính kế hoạch

Việc máy chủ làm sau nút **Tạo và tính** hoặc **Tính lại**. Trình tự gọi giữa các mô-đun ở [THIET_KE_HE_THONG.md mục 4](THIET_KE_HE_THONG.md#4-tính-một-kế-hoạch).

<!-- so-do: SD-07_hoat_dong_tinh_ke_hoach -->
```mermaid
flowchart TB
  classDef dot fill:#000,stroke:#000,color:#000
  classDef link fill:#fff,stroke:#333,stroke-dasharray:3 2

  s((" ")):::dot --> a1("Đọc Đơn bán hàng đến hôm trước ngày lập")
  a1 --> d1{"PPC-WLS và chưa đủ<br/>621 ngày lịch sử?"}
  d1 -->|"Đúng"| x1("Báo lỗi: hãy chọn<br/>Seasonal Naive") --> e1(((" ")))
  d1 -->|"Không"| a2("Dự báo từng ngày, đo sai số 84 ngày,<br/>xếp kiểu nhu cầu")
  a2 --> a3("Tính giá thành chuẩn từ định mức,<br/>giá mua chuẩn và giờ máy")
  a3 --> d2{"Có tồn đầu kỳ<br/>nhập tay?"}
  d2 -->|"Có"| a4("Giữ số người dùng nhập") --> A1((A)):::link
  d2 -->|"Không"| a5("Lấy tồn cuối của kế hoạch duyệt<br/>liền trước, nếu không có<br/>thì lấy tồn kho") --> A1
  A2((A)):::link --> d3{"Theo mức phục vụ<br/>và đo được sai số?"}
  d3 -->|"Đúng"| a6("Tồn an toàn<br/>theo công thức 5") --> a8
  d3 -->|"Không"| a7("Tồn an toàn = số ngày bán<br/>× bán trung bình ngày") --> a8
  a8("Mỗi tuần bán một lô, xong trước tuần bán") --> a9("San tải theo giờ máy còn trống<br/>(xem SD-09)")
  a9 --> a10("Bung định mức, trừ tồn và hàng sắp về<br/>mà kỳ trước không cần, gộp theo tháng")
  a10 --> a11("Chọn nhà cung cấp cho từng đợt giao<br/>(xem SD-08)")
  a11 --> a12("Lưu kết quả và thời điểm tính<br/>vào LED Plan") --> e2(((" ")))
```

### SD-08 Chọn nhà cung cấp

Cho **một đợt giao** của một vật tư. Đây là quy tắc, không phải tối ưu toàn cục.

<!-- so-do: SD-08_hoat_dong_chon_nha_cung_cap -->
```mermaid
flowchart TB
  classDef dot fill:#000,stroke:#000,color:#000
  classDef link fill:#fff,stroke:#333,stroke-dasharray:3 2

  s((" ")):::dot --> a1("Lấy mọi báo giá còn hiệu lực<br/>của nhà cung cấp đang hoạt động")
  a1 --> d0{"Có báo giá nào?"}
  d0 -->|"Không"| x("Chưa có nhà cung cấp:<br/>không duyệt được kế hoạch") --> e0(((" ")))
  d0 -->|"Có"| a2("Ngày đặt = ngày cần − thời gian giao,<br/>không sớm hơn ngày lập")
  a2 --> a3("Làm tròn lượng đặt theo<br/>lượng tối thiểu và quy cách đóng gói")
  a3 --> d1{"Mua lên bậc giá kế tiếp<br/>rẻ hơn, kể cả chi phí<br/>giữ phần thừa?"}
  d1 -->|"Có"| a4("Mua lên bậc") --> A1((A)):::link
  d1 -->|"Không"| a5("Giữ lượng vừa đủ") --> A1
  A2((A)):::link --> d2{"Có người dùng<br/>chọn tay?"}
  d2 -->|"Có"| r0("Dùng nơi được chọn:<br/><i>Người dùng chọn</i>")
  d2 -->|"Không"| d3{"Có nơi giao kịp và<br/>đúng hẹn từ 90%?"}
  d3 -->|"Có"| r1("Lấy nơi rẻ nhất:<br/><i>Rẻ nhất mà kịp hạn</i>")
  d3 -->|"Không"| d4{"Có nơi giao kịp?"}
  d4 -->|"Có"| r2("Lấy nơi rẻ nhất trong đó:<br/><i>Kịp nhưng hay giao trễ</i>")
  d4 -->|"Không"| r3("Lấy nơi giao sớm nhất:<br/><i>Trễ</i>")
  r0 & r1 & r2 & r3 --> e1(((" ")))
```

### SD-09 San tải

Vì sao một lô được **làm sớm**. Hệ thống đi từ ngày cuối ngược về ngày đầu, xét từng máy.

<!-- so-do: SD-09_hoat_dong_san_tai -->
```mermaid
flowchart TB
  classDef dot fill:#000,stroke:#000,color:#000
  s((" ")):::dot --> a0("Cộng giờ máy của các lô<br/>và của kế hoạch đã duyệt khác")
  a0 --> a1("Xét ngày làm việc cuối cùng")
  a1 --> d1{"Có máy vượt<br/>giờ thường?"}
  d1 -->|"Không"| d3
  d1 -->|"Có"| d2{"Còn lô được phép<br/>làm sớm hơn?"}
  d2 -->|"Có"| a2("Chọn lô có tuần bán muộn nhất;<br/>chuyển phần vượt sang ngày làm việc trước đó")
  a2 --> d1
  d2 -->|"Không"| a3("Ghi số giờ còn thiếu của máy")
  a3 --> d3{"Đã đến ngày<br/>sớm nhất?"}
  d3 -->|"Chưa"| a4("Lùi một ngày") --> d1
  d3 -->|"Rồi"| e(((" ")))
```

Lô được phép làm sớm chừng nào chi phí giữ hàng còn thấp hơn chi phí tăng ca trên máy đó. Giờ còn thiếu hiện ở mục **Cần chú ý**.

### SD-10 Mua và nhận vật tư

Màu là người làm: **xanh lá** nhân viên mua hàng, **xám** hệ thống tự làm, **cam** nhà cung cấp.

<!-- so-do: SD-10_hoat_dong_mua_va_nhan -->
```mermaid
flowchart TB
  classDef dot fill:#000,stroke:#000,color:#000
  classDef bar fill:#000,stroke:#000,color:#000
  classDef link fill:#fff,stroke:#333,stroke-dasharray:3 2
  classDef kh fill:#e7f1ff,stroke:#1c6dd0,color:#111
  classDef ql fill:#fff3e0,stroke:#d9822b,color:#111
  classDef mh fill:#e8f7ec,stroke:#2e8b57,color:#111
  classDef ht fill:#f3f3f3,stroke:#777,color:#111

  s((" ")):::dot --> b1("Bấm Tạo Đơn mua hàng nháp"):::mh
  b1 --> h1("Gom các đợt giao cùng nhà cung cấp<br/>và ngày đặt, bỏ đợt đã có đơn"):::ht
  h1 --> b2("Mở đơn đến ngày đặt, kiểm tra<br/>lượng, giá, ngày giao"):::mh --> d1{"Đúng?"}:::mh
  d1 -->|"Chưa"| b3("Sửa đơn, hoặc xóa đơn nháp<br/>rồi tạo lại từ kế hoạch"):::mh --> b2
  d1 -->|"Rồi"| b4("Gửi đơn"):::mh --> A1((A)):::link
  A2((A)):::link --> n1("Giao hàng"):::ql
  n1 --> b6("Tạo Biên nhận mua hàng, nhập số<br/>được chấp nhận và số bị từ chối"):::mh --> b7("Gửi biên nhận"):::mh
  b7 --> h2("Tăng tồn kho Stores,<br/>cập nhật lượng đã nhận"):::ht --> d2{"Đã nhận đủ?"}:::ht
  d2 -->|"Chưa"| n1
  d2 -->|"Rồi"| h3("Tính lại tỷ lệ đúng hẹn khi<br/>lập hoặc tính kế hoạch sau"):::ht --> e(((" ")))
```

### SD-11 Sản xuất một lô

<!-- so-do: SD-11_hoat_dong_san_xuat_lo -->
```mermaid
flowchart TB
  classDef dot fill:#000,stroke:#000,color:#000
  classDef link fill:#fff,stroke:#333,stroke-dasharray:3 2
  classDef bar fill:#000,stroke:#000,color:#000
  s((" ")):::dot --> a1("Mở Lệnh sản xuất nháp của lô,<br/>kiểm tra số lượng, ngày, vật tư")
  a1 --> a2("Gửi lệnh: hệ thống tạo năm Thẻ công việc")
  a2 --> f["───"]:::bar
  f --> j1("Lắp module LED") --> k["───"]:::bar
  f --> j2("Lắp bộ nguồn") --> k
  k --> j3("Lắp ráp cuối") --> j4("Kiểm tra điện") --> A1((A)):::link
  A2((A)):::link --> d1{"Có sản phẩm<br/>hỏng?"}
  d1 -->|"Có"| h("Chỉ nhập số đạt,<br/>ERPNext tự tính Số lượng Lỗ") --> j5
  d1 -->|"Không"| j5("Đóng gói")
  j5 --> a3("Lệnh sản xuất: bấm Hoàn thành,<br/>nhập số lượng")
  a3 --> a4("Kiểm tra vật tư đã dùng,<br/>thêm chi phí tăng ca nếu có")
  a4 --> a5("Gửi Bút toán tồn kho: trừ vật tư ở Stores,<br/>nhập thành phẩm vào Finished Goods")
  a5 --> d2{"Đã đủ số lượng?"}
  d2 -->|"Chưa"| a3
  d2 -->|"Rồi"| a6("Lệnh thành Đã hoàn thành,<br/>bước 4 và bước 5 đọc số thật") --> e(((" ")))
```

Hệ thống không bắt buộc thứ tự gửi thẻ; thứ tự trên là đường đi của định mức mà mô phỏng dùng.

### SD-12 Xử lý sự cố

<!-- so-do: SD-12_hoat_dong_xu_ly_su_co -->
```mermaid
flowchart TB
  classDef dot fill:#000,stroke:#000,color:#000
  classDef link fill:#fff,stroke:#333,stroke-dasharray:3 2

  s((" ")):::dot --> a1("Nhập sự cố: loại, máy, từ ngày,<br/>số ngày, tăng ca tối đa")
  a1 --> d0{"Là bảo trì và còn<br/>chọn được ngày?"}
  d0 -->|"Có"| a2("Tìm ngày bảo trì tốt nhất,<br/>bấm Dùng ngày này") --> a3
  d0 -->|"Không"| a3("So sánh phương án: mô phỏng bốn lần<br/>từ hôm nay đến khi mọi lô xong")
  a3 --> a4("Xếp hạng: ít lô lỡ tuần bán,<br/>rồi ít ngày trễ, rồi ít tiền") --> A1((A)):::link
  A2((A)):::link --> d1{"Là quản lý và<br/>kế hoạch đã duyệt?"}
  d1 -->|"Không"| x("Chỉ xem, không lưu gì") --> e1(((" ")))
  d1 -->|"Có"| a5("Bấm Áp dụng ở phương án được chọn")
  a5 --> a6("Ghi Sự cố sản xuất, cập nhật ngày xong<br/>dự kiến của các lô còn mở")
  a6 --> d2{"Lệnh sản xuất<br/>còn nháp?"}
  d2 -->|"Còn"| a8("Đổi ngày xong và chi phí<br/>tăng ca trên lệnh") --> e2(((" ")))
  d2 -->|"Đã gửi"| a9("Lệnh giữ nguyên, người dùng ghi<br/>chi phí tăng ca vào bút toán<br/>khi hoàn thành") --> e2
```

### SD-13 Theo dõi kỳ đang chạy

<!-- so-do: SD-13_hoat_dong_theo_doi_ky -->
```mermaid
flowchart TB
  classDef dot fill:#000,stroke:#000,color:#000
  s((" ")):::dot --> a1("Bấm So với đơn đã nhận")
  a1 --> a2("Cộng đơn từ đầu kỳ đến hôm qua,<br/>so với dự báo cùng số ngày")
  a2 --> a3("Dự báo lại phần còn lại bằng lịch sử mới")
  a3 --> a4("Tồn cuối = tồn đầu + đã làm + còn làm<br/>− đã đặt − dự báo phần còn lại")
  a4 --> d1{"Tồn cuối so với<br/>tồn an toàn?"}
  d1 -->|"Bằng"| r0("Không cần đổi")
  d1 -->|"Thấp hơn"| r1("Làm thêm phần thiếu")
  d1 -->|"Cao hơn"| r2("Làm bớt phần thừa")
  r1 --> d2
  r2 --> d2{"Còn lô<br/>chưa bắt đầu?"}
  d2 -->|"Có"| a5("Người dùng sửa số lượng<br/>Lệnh sản xuất nháp của lô đó")
  d2 -->|"Không"| a6("Nhập tồn cuối dự kiến làm tồn đầu kỳ<br/>của kế hoạch sau")
  r0 & a5 & a6 --> e(((" ")))
```

### SD-14 Tính giá thành một lô

<!-- so-do: SD-14_hoat_dong_gia_thanh -->
```mermaid
flowchart TB
  classDef dot fill:#000,stroke:#000,color:#000
  s((" ")):::dot --> d1{"Lệnh sản xuất đã gửi và<br/>có sản phẩm nhập kho?"}
  d1 -->|"Chưa"| p1("Dự kiến = giá mua của kế hoạch<br/>+ công đoạn chuẩn + tăng ca mô phỏng")
  d1 -->|"Rồi"| a1("Đọc bút toán Sản xuất đã gửi:<br/>lượng và giá trị vật tư, số hỏng,<br/>chi phí công đoạn, chi phí thêm")
  a1 --> a2("Thực tế = vật tư + công đoạn + chi phí thêm")
  p1 --> b
  a2 --> b("So với chuẩn đã chốt khi tính kế hoạch")
  b --> c1("Giá vật tư") & c2("Lượng vật tư") & c3("Hao hụt") & c4("Giờ công và giờ máy") & c5("Tăng ca và chi phí thêm")
  c1 & c2 & c3 & c4 & c5 --> d2{"Vượt chuẩn<br/>từ 5%?"}
  d2 -->|"Có"| r1("Đánh dấu ✕, đưa lên đầu bảng") --> e(((" ")))
  d2 -->|"Không"| r2("Hiện phần trăm chênh lệch") --> e
```

---

## C. Sơ đồ trình tự

Trình tự **Tính một kế hoạch** nằm ở [THIET_KE_HE_THONG.md mục 4](THIET_KE_HE_THONG.md#4-tính-một-kế-hoạch).

### SD-15 Duyệt kế hoạch

<!-- so-do: SD-15_trinh_tu_duyet -->
```mermaid
sequenceDiagram
  actor M as Quản lý sản xuất
  participant U as Trang Bảng kế hoạch
  participant A as api.py
  participant L as LED Plan
  participant DB as MariaDB
  M->>U: Duyệt kế hoạch
  U->>M: Hỏi xác nhận
  M->>U: Có
  U->>A: approve(name)
  A->>L: kiểm tra quyền Submit
  alt không có quyền
    L-->>U: từ chối
  else có quyền
    A->>L: submit()
    L->>L: đã tính chưa?
    L->>DB: có kế hoạch đã duyệt nào trùng ngày?
    L->>L: vật tư nào chưa có nhà cung cấp?
    L->>L: tính thử lại, lô và vật tư có còn như bản đã lưu?
    alt một điều kiện không đạt
      L-->>U: thông báo lý do, kế hoạch vẫn là nháp
    else đạt cả bốn
      L->>DB: docstatus = 1
      L-->>U: thành công
      U->>A: view(name)
      A-->>U: số liệu đã chốt, nút tạo đơn hiện ra theo quyền
    end
  end
```

### SD-16 Tạo đơn nháp khi hai người cùng bấm

Vì sao không có đơn trùng. Tạo Lệnh sản xuất đi cùng một cách, mỗi lô một lệnh.

<!-- so-do: SD-16_trinh_tu_tao_don -->
```mermaid
sequenceDiagram
  actor B1 as Người mua 1
  actor B2 as Người mua 2
  participant O as services/orders.py
  participant DB as MariaDB
  participant E as Đơn mua hàng (ERPNext)
  B1->>O: Tạo Đơn mua hàng nháp
  O->>DB: đọc kế hoạch và các dòng, có khóa
  Note over O,DB: từ chối khi kế hoạch chưa duyệt hoặc đã đóng
  DB-->>O: đã khóa cho người mua 1
  B2->>O: Tạo Đơn mua hàng nháp
  O->>DB: đọc kế hoạch, có khóa
  Note over B2,DB: chờ đến khi người mua 1 xong
  loop mỗi nhóm nhà cung cấp và ngày đặt chưa có đơn
    O->>E: tạo bản nháp, giá và ngày của kế hoạch
    E-->>O: số đơn
    O->>DB: ghi số đơn vào các đợt giao
  end
  O->>DB: commit, mở khóa
  O-->>B1: Đã tạo n đơn nháp
  DB-->>O: dòng mới nhất, đã có số đơn
  O-->>B2: Đã tạo 0 đơn nháp
```

### SD-17 Mua, nhận hàng và đo độ đúng hẹn

<!-- so-do: SD-17_trinh_tu_mua_hang -->
```mermaid
sequenceDiagram
  actor B as Nhân viên mua hàng
  participant PO as Đơn mua hàng
  participant PR as Biên nhận mua hàng
  participant K as Sổ kho ERPNext
  participant P as Kế hoạch LED
  actor S as Nhà cung cấp
  B->>PO: mở đơn nháp, kiểm tra
  B->>PO: Gửi
  PO-->>P: Đã đặt mua tăng, trạng thái Nhận và thanh toán
  PO->>S: đơn đặt hàng, gửi ngoài hệ thống
  S-->>B: giao hàng
  B->>PO: Tạo → Biên nhận mua hàng
  PO->>PR: chép dòng, lượng, giá, kho Stores
  B->>PR: sửa số đạt, số từ chối, rồi Lưu
  B->>PR: Gửi
  PR->>K: tăng tồn vật tư theo giá nhận
  PR->>PO: cập nhật lượng đã nhận
  PO-->>P: trạng thái Cần thanh toán khi đã nhận đủ
  Note over P,PR: Khi tính kế hoạch sau
  P->>PR: đọc biên nhận 365 ngày trước ngày lập
  P->>PO: đọc ngày hẹn của từng dòng
  P->>P: đúng hẹn = (10 × số nhập tay + 100 × số lần đúng) / (10 + số lần giao)
```

### SD-18 Lệnh sản xuất đến nhập kho

<!-- so-do: SD-18_trinh_tu_san_xuat -->
```mermaid
sequenceDiagram
  actor N as Nhân viên kế hoạch
  participant P as Kế hoạch LED
  participant WO as Lệnh sản xuất
  participant JC as Thẻ công việc
  participant SE as Bút toán tồn kho
  participant K as Sổ kho ERPNext
  N->>P: Tạo Lệnh sản xuất nháp
  P->>WO: mỗi lô một lệnh, định mức nhiều cấp
  WO-->>P: số lệnh ghi vào lô
  N->>WO: Gửi
  WO->>JC: tự tạo năm thẻ, mỗi công đoạn một thẻ
  loop từng thẻ
    N->>JC: ghi giờ và số đạt
    JC->>JC: số lỗ = số phải làm − số đạt
    N->>JC: Gửi
    JC->>WO: giờ thật, chi phí công đoạn
  end
  N->>WO: Hoàn thành, nhập số lượng
  WO->>SE: tạo bút toán loại Sản xuất
  Note over WO,SE: vật tư theo định mức, chi phí công đoạn và tăng ca của lệnh
  N->>SE: Gửi
  SE->>K: trừ vật tư ở Stores
  SE->>K: nhập thành phẩm vào Finished Goods
  SE->>WO: tăng số đã làm, trạng thái Đã hoàn thành
  P->>WO: bước 4 đọc số đã làm
  P->>SE: bước 5 đọc chi phí thực tế
```

### SD-19 So sánh và áp dụng phương án

<!-- so-do: SD-19_trinh_tu_su_co -->
```mermaid
sequenceDiagram
  actor M as Quản lý sản xuất
  participant A as api.py
  participant C as services/control.py
  participant E as engine/capacity.py
  participant DB as ERPNext
  M->>A: So sánh phương án
  A->>C: compare(plan, event, overtime)
  C->>DB: lô, lệnh, máy, lịch, sự cố đang có của mọi kế hoạch đã duyệt còn mở
  loop bốn phương án
    C->>E: simulate rồi assess
    E-->>C: lô trễ, lỡ tuần bán, giờ tăng ca, tiền
  end
  C->>E: recommend
  C-->>M: bốn thẻ và nhãn Khuyên dùng
  Note over M,C: đến đây chưa lưu gì
  M->>A: Áp dụng
  A->>C: apply(plan, event, response)
  C->>DB: lưu Sự cố sản xuất
  Note over C,DB: Lưu, sửa hoặc xóa chứng từ này trên form<br/>cũng chạy từ đây: kiểm tra quyền, kế hoạch còn mở,<br/>giới hạn tăng ca
  C->>E: mô phỏng lại với sự cố đã ghi
  E-->>C: ngày xong mới của từng lô
  C->>DB: ghi ngày xong dự kiến, chi phí tăng ca vào lô
  opt Lệnh sản xuất còn nháp
    C->>DB: đổi ngày xong và chi phí thêm của lệnh
  end
  C-->>M: Đã áp dụng phương án
```

### SD-20 Đổi nhà cung cấp

<!-- so-do: SD-20_trinh_tu_doi_nha_cung_cap -->
```mermaid
sequenceDiagram
  actor P as Nhân viên kế hoạch
  participant A as api.py
  participant S as services/plan.py
  participant M as services/masters.py
  participant E as engine/purchasing.py
  participant L as LED Plan
  P->>A: So sánh
  A->>S: supplier_options(plan, row)
  S->>M: báo giá, bậc giá, tỷ lệ đúng hẹn
  S->>E: compare(nhu cầu, ngày cần, báo giá)
  E-->>P: danh sách xếp hạng, mỗi nơi một lý do
  P->>A: Chọn, kèm lý do
  A->>A: kiểm tra quyền sửa bản nháp
  A->>S: choose_supplier
  S->>L: ghi nhà cung cấp, giá, ngày và dấu Người dùng chọn
  S->>E: tính lại các đợt giao, phần mua dư trừ vào đợt sau
  S->>L: ghi lại các dòng vật tư
  A->>L: lưu, ghi lý do vào Hoạt động
  A-->>P: bảng và tổng tiền mới
  Note over S,L: Tính lại vẫn giữ lựa chọn này nếu nơi đó còn báo giá
```

### SD-21 So kỳ đang chạy với đơn đã nhận

<!-- so-do: SD-21_trinh_tu_theo_doi -->
```mermaid
sequenceDiagram
  actor U as Người dùng
  participant A as api.py
  participant T as services/tracking.py
  participant D as services/demand.py
  participant F as engine/forecasting.py
  participant W as Lệnh sản xuất
  U->>A: So với đơn đã nhận
  A->>T: tracking(plan)
  T->>D: đơn theo ngày giao, đến hôm qua
  T->>F: dự báo lại đến cuối kỳ
  F-->>T: dự báo mới cho phần còn lại
  T->>W: số lượng của lệnh, số đã làm, trạng thái từng lô
  T->>T: tồn cuối dự kiến, làm thêm hay làm bớt
  T-->>U: bảng Kỳ này đến nay
  Note over U,T: không ghi gì, kế hoạch đã duyệt giữ nguyên
```

### SD-22 Giá thành lô

<!-- so-do: SD-22_trinh_tu_gia_thanh -->
```mermaid
sequenceDiagram
  actor M as Người dùng
  participant A as api.py
  participant C as services/cost.py
  participant L as LED Plan
  participant W as Lệnh sản xuất
  participant S as Bút toán tồn kho
  participant E as engine/costing.py
  M->>A: mở bước 5
  A->>C: lots(plan)
  C->>L: giá chuẩn đã chốt, giá mua của kế hoạch
  C->>W: số đã làm, trạng thái
  C->>S: vật tư đã dùng, số hỏng, chi phí công đoạn, chi phí thêm
  loop từng lô
    C->>E: explain(chuẩn, thực tế)
    E-->>C: chênh lệch và năm nguyên nhân
  end
  C-->>M: bốn ô tổng, bảng nguyên nhân, bảng từng lô
```

---

## D. Sơ đồ trạng thái

Vòng đời của **Kế hoạch LED** nằm ở [THIET_KE_HE_THONG.md mục 5](THIET_KE_HE_THONG.md#5-vòng-đời-của-kế-hoạch).

### SD-23 Đơn mua hàng

Trạng thái ghi bằng chữ hiện trên màn hình tiếng Việt, trong ngoặc là tên gốc của ERPNext.

<!-- so-do: SD-23_trang_thai_don_mua -->
```mermaid
stateDiagram-v2
  [*] --> Nhap: Tạo Đơn mua hàng nháp
  Nhap --> [*]: Xóa (kế hoạch tạo lại được), hoặc xóa theo kế hoạch bị hủy
  Nhap --> Huy: Loại bỏ
  Nhap --> NhanVaTT: Gửi
  NhanVaTT --> CanTT: Gửi biên nhận, đã nhận đủ
  NhanVaTT --> NhanVaTT: Nhận một phần
  CanTT --> HoanThanh: Có hóa đơn, ngoài phạm vi
  NhanVaTT --> Huy: Hủy
  Huy --> Nhap: Sửa đổi hoặc tạo lại từ kế hoạch, chỉ một trong hai
  HoanThanh --> [*]
  Nhap: Nháp (Draft)
  NhanVaTT: Nhận và thanh toán (To Receive and Bill)
  CanTT: Cần thanh toán (To Bill)
  HoanThanh: Đã hoàn thành (Completed)
  Huy: Đã hủy (Cancelled)
```

### SD-24 Lệnh sản xuất và Thẻ công việc

<!-- so-do: SD-24_trang_thai_lenh_san_xuat -->
```mermaid
stateDiagram-v2
  state "Lệnh sản xuất" as WO {
    [*] --> Nhap
    Nhap --> ChuaBatDau: Gửi, sinh năm thẻ
    ChuaBatDau --> DangXuLy: Thẻ đầu tiên có giờ làm
    DangXuLy --> DangXuLy: Nhập kho một phần
    DangXuLy --> HoanThanh: Số đạt + số hỏng = số của lệnh
    HoanThanh --> [*]
    Nhap: Nháp (Draft)
    ChuaBatDau: Chưa bắt đầu (Not Started)
    DangXuLy: Đang xử lý (In Process)
    HoanThanh: Đã hoàn thành (Completed)
  }
  state "Thẻ công việc" as JC {
    [*] --> Mo
    Mo --> DangLam: Ghi giờ làm, Lưu
    DangLam --> Xong: Gửi
    Xong --> [*]
    Mo: Mở (Open)
    DangLam: Đang thực hiện (Work In Progress)
    Xong: Đã hoàn thành (Completed)
  }
```

### SD-25 Nhãn trạng thái của một lô

Nhãn ở bảng **Các lô** của bước 4 được tính lại mỗi lần mở trang.

<!-- so-do: SD-25_nhan_trang_thai_lo -->
```mermaid
flowchart LR
  a("Lô của kế hoạch") --> d1{"Lệnh đã<br/>hoàn thành?"}
  d1 -->|"Rồi"| r1["✓ Đã xong"]
  d1 -->|"Chưa"| b("Mô phỏng phần còn lại<br/>từ hôm nay") --> d2{"Xong đúng ngày<br/>của kế hoạch?"}
  d2 -->|"Đúng"| r2["✓ Đúng tiến độ"]
  d2 -->|"Trễ"| d3{"Làm xong và kiểm tra xong<br/>trước tuần bán?"}
  d3 -->|"Kịp"| r3["! Trễ n ngày, vẫn kịp bán"]
  d3 -->|"Không"| r4["✕ Trễ n ngày, lỡ tuần bán"]
```

---

## E. Dữ liệu

ERD của **LED Plan** và các bảng con nằm ở [THIET_KE_HE_THONG.md mục 3](THIET_KE_HE_THONG.md#3-mô-hình-dữ-liệu). Hai ERD dưới đây là phần của ERPNext mà app đọc hoặc tạo;
chỉ ghi các trường được dùng.

### SD-26 ERD danh mục

<!-- so-do: SD-26_erd_danh_muc -->
```mermaid
erDiagram
  ITEM ||--o{ BOM : "được làm theo"
  BOM ||--|{ BOM_ITEM : "gồm"
  BOM ||--o{ BOM_OPERATION : "qua công đoạn"
  BOM_ITEM }o--|| ITEM : "vật tư hoặc bán thành phẩm"
  BOM_ITEM }o--o| BOM : "định mức của bán thành phẩm"
  BOM_OPERATION }o--|| WORKSTATION : "làm trên"
  WORKSTATION }o--|| WORKSTATION_TYPE : "thuộc loại"
  WORKSTATION }o--o| HOLIDAY_LIST : "nghỉ theo"
  COMPANY }o--|| HOLIDAY_LIST : "lịch mặc định"
  HOLIDAY_LIST ||--|{ HOLIDAY : "ngày nghỉ"
  ITEM ||--o{ ITEM_PRICE : "có giá"
  SUPPLIER ||--o{ ITEM_PRICE : "báo giá"
  SUPPLIER ||--o{ PRICING_RULE : "cho bậc giá"
  PRICING_RULE }o--|{ ITEM : "áp dụng cho"
  ITEM {
    string item_code PK
    string stock_uom
    float safety_stock "tồn an toàn vật tư"
    float min_order_qty "lượng đặt tối thiểu"
  }
  BOM {
    string name PK
    string item FK
    float quantity
    check is_default
  }
  BOM_ITEM {
    string item_code FK
    float stock_qty "lượng cho một mẻ"
    string bom_no FK
  }
  BOM_OPERATION {
    string operation
    string workstation FK
    float time_in_mins
    currency hour_rate
  }
  WORKSTATION {
    string name PK
    string workstation_type FK "máy cùng loại thay được nhau"
    float total_working_hours
    int production_capacity
    currency hour_rate
  }
  SUPPLIER {
    string name PK
    percent on_time_rate "trường app thêm vào"
    check disabled
    check on_hold
  }
  ITEM_PRICE {
    string item_code FK
    string supplier FK "trống là giá chuẩn"
    currency price_list_rate
    int lead_time_days
    int packing_unit
    date valid_from
    date valid_upto
  }
  PRICING_RULE {
    float min_qty "ngưỡng của bậc"
    percent discount_percentage
    string supplier FK
  }
  HOLIDAY {
    date holiday_date
    check weekly_off
  }
```

### SD-27 ERD chứng từ

<!-- so-do: SD-27_erd_chung_tu -->
```mermaid
erDiagram
  SALES_ORDER ||--|{ SALES_ORDER_ITEM : "gồm"
  LED_PLAN ||--o{ LED_PLAN_MATERIAL : "đợt giao"
  LED_PLAN ||--|{ LED_PLAN_LOT : "lô"
  LED_PLAN_MATERIAL }o--o| PURCHASE_ORDER : "gom vào"
  PURCHASE_ORDER ||--|{ PURCHASE_ORDER_ITEM : "gồm"
  PURCHASE_ORDER_ITEM ||--o{ PURCHASE_RECEIPT_ITEM : "được nhận bởi"
  PURCHASE_RECEIPT ||--|{ PURCHASE_RECEIPT_ITEM : "gồm"
  LED_PLAN_LOT |o--o| WORK_ORDER : "một lệnh"
  WORK_ORDER ||--|{ JOB_CARD : "mỗi công đoạn"
  WORK_ORDER ||--o{ STOCK_ENTRY : "nhập kho"
  STOCK_ENTRY ||--|{ STOCK_ENTRY_DETAIL : "vật tư, thành phẩm"
  STOCK_ENTRY ||--o{ ADDITIONAL_COST : "chi phí"
  PURCHASE_RECEIPT_ITEM ||--o{ STOCK_LEDGER_ENTRY : "tăng tồn"
  STOCK_ENTRY_DETAIL ||--|{ STOCK_LEDGER_ENTRY : "tăng, giảm tồn"
  SALES_ORDER_ITEM {
    string item_code FK
    float stock_qty
    date delivery_date "ngày của nhu cầu"
  }
  LED_PLAN_MATERIAL {
    string item_code FK
    date required_by
    float order_qty
    string purchase_order FK
    string purchase_order_item FK
  }
  LED_PLAN_LOT {
    string lot
    float qty
    date sale_date
    date expected_finish
    string work_order FK
  }
  PURCHASE_ORDER {
    string name PK
    string supplier FK
    date transaction_date "ngày đặt của kế hoạch"
    string status
  }
  PURCHASE_ORDER_ITEM {
    float qty
    currency rate
    date schedule_date "ngày hẹn giao"
    float received_qty
  }
  PURCHASE_RECEIPT {
    string name PK
    date posting_date "ngày giao thật"
  }
  PURCHASE_RECEIPT_ITEM {
    float qty
    currency rate
    string purchase_order_item FK
  }
  WORK_ORDER {
    string name PK
    string bom_no FK
    float qty
    float produced_qty
    float process_loss_qty "số hỏng"
    date planned_end_date
    currency additional_operating_cost "tăng ca"
    string status
  }
  JOB_CARD {
    string name PK
    string work_order FK
    string operation
    string workstation FK
    float total_completed_qty
    float total_time_in_mins
  }
  STOCK_ENTRY {
    string name PK
    string purpose "Manufacture"
    string work_order FK
    float process_loss_qty
  }
  STOCK_ENTRY_DETAIL {
    string item_code FK
    string s_warehouse "kho trừ"
    string t_warehouse "kho nhập"
    float transfer_qty
    currency basic_amount
  }
  ADDITIONAL_COST {
    currency amount
    check has_operating_cost "công đoạn hay chi phí thêm"
  }
```

`ADDITIONAL_COST` là bảng *Landed Cost Taxes and Charges* của ERPNext, hiện trên thẻ **Chi phí bổ sung** của bút toán.

### SD-28 Nguồn của các con số

Từ dữ liệu gốc đến con số trên trang. Dùng khi hội đồng hỏi "số này ở đâu ra".

<!-- so-do: SD-28_nguon_con_so -->
```mermaid
flowchart LR
  subgraph G["Dữ liệu gốc"]
    so["Đơn bán hàng"]
    hol["Lịch nghỉ"]
    bom["Định mức (BOM)"]
    ws["Máy: giờ, đơn giá"]
    std["Bảng giá chuẩn"]
    sup["Báo giá, bậc giá"]
    pr["Biên nhận mua hàng"]
    stk["Tồn kho, đơn mua còn mở"]
    se["Bút toán, thẻ công việc"]
  end
  subgraph S["Số trên trang"]
    fc["Dự kiến bán"]
    er["Sai số, kiểu nhu cầu"]
    ss["Tồn an toàn"]
    op["Tồn đầu kỳ"]
    pq["Cần sản xuất"]
    lot["Lô, ngày làm, làm sớm"]
    need["Tổng nhu cầu vật tư"]
    oq["Số lượng đặt, thành tiền"]
    ot["Đúng hẹn"]
    sc["Giá thành chuẩn"]
    fin["Ngày xong dự kiến"]
    ac["Chi phí thực tế, chênh lệch"]
  end
  so & hol --> fc
  so --> er --> ss
  stk --> op
  fc & ss & op --> pq --> lot
  bom & ws --> lot
  lot & bom --> need
  need & stk & sup --> oq
  pr --> ot --> oq
  bom & ws & std --> sc
  lot & ws & se --> fin
  se & sc --> ac
```

---

## F. Cấu trúc và ví dụ

### SD-29 Mô-đun và lớp

`engine/` là các hàm thuần, không có lớp giữ trạng thái; mỗi khung là một mô-đun Python hoặc một DocType. Kiến trúc tổng thể ở [THIET_KE_HE_THONG.md mục 2](THIET_KE_HE_THONG.md#2-kiến-trúc).

<!-- so-do: SD-29_mo_dun_va_lop -->
```mermaid
classDiagram
  direction LR
  class LEDPlanner {
    <<JavaScript, trang>>
    +open()
    +render()
    +show_overview()
    +show_forecast()
    +show_production()
    +show_purchasing()
    +show_control()
    +show_cost()
  }
  class api {
    <<19 hàm, kiểm tra quyền>>
    +create_plan() +calculate()
    +approve() +view()
    +choose_supplier()
    +create_purchase_orders()
    +create_work_orders()
    +compare_responses() +apply_response()
    +period_tracking() +lot_costs()
  }
  class LEDPlan {
    <<DocType>>
    +validate_dates()
    +before_submit()
    +before_cancel()
    +on_cancel()
    +check_running()
  }
  class LEDProductionEvent {
    <<DocType>>
    +validate()
    +on_update()
    +after_delete()
  }
  class plan {
    <<services>>
    +calculate(plan)
    +supplier_options()
    +choose_supplier()
    +free_materials()
    +outdated(plan)
  }
  class orders {
    <<services>>
    +create_purchase_orders()
    +create_work_orders()
  }
  class control {
    <<services>>
    +overview()
    +compare()
    +apply()
    +settle()
    +cancel_event()
    +refresh(plan)
    +maintenance_dates()
  }
  class tracking {
    <<services>>
    +tracking(plan)
  }
  class cost {
    <<services>>
    +lots(plan)
  }
  class forecasting {
    <<engine>>
    +run()
    +demand_pattern()
    +wape()
  }
  class reconciliation {
    <<engine>>
    +ppc_wls()
  }
  class production {
    <<engine>>
    +safety_stock()
    +plan_lots()
    +reach()
    +level()
  }
  class purchasing {
    <<engine>>
    +requirements()
    +compare()
  }
  class explosion {
    <<engine>>
    +run()
  }
  class capacity {
    <<engine>>
    +simulate()
    +assess()
    +recommend()
  }
  class costing {
    <<engine>>
    +standard()
    +explain()
  }
  LEDPlanner ..> api : HTTP
  api ..> LEDPlan
  api ..> plan
  api ..> orders
  api ..> control
  api ..> tracking
  api ..> cost
  plan ..> LEDPlan
  plan ..> forecasting
  plan ..> production
  plan ..> purchasing
  plan ..> costing
  forecasting ..> reconciliation
  purchasing ..> explosion
  orders ..> LEDPlan
  control ..> LEDProductionEvent
  control ..> capacity
  tracking ..> forecasting
  cost ..> costing
  cost ..> control
```

Hai mô-đun dịch vụ dùng chung không vẽ: `demand` (đọc Đơn bán hàng) và `masters` (đọc định mức, máy, lịch, giá). `links` giữ liên kết khi đơn bị xóa, hủy hoặc sửa đổi.

### SD-30 Cây sản phẩm và đường công nghệ

Định mức nhiều cấp của LED Downlight 9W trong dữ liệu demo. Số trong ngoặc là lượng cho một đèn; công đoạn ghi số phút và máy.

<!-- so-do: SD-30_cay_san_pham -->
```mermaid
flowchart BT
  fg["<b>LED Downlight 9W</b><br/>lắp ráp cuối 19 phút → kiểm tra điện 14 phút → đóng gói 6 phút"]
  md["<b>Module LED</b> (1)<br/>lắp module 10 phút"]
  dr["<b>Bộ nguồn</b> (1)<br/>lắp bộ nguồn 10 phút"]
  md & dr --> fg
  h["Vỏ nhôm (1)"] & k["Tản nhiệt nhôm (1)"] & t["Tấm tán quang (1)"] & w1["Dây silicone (1)"] & b["Hộp giấy (1)"] --> fg
  p["Mạch nhôm LED (1)"] & c["Chip LED 3030 (6)"] & g["Keo tản nhiệt (1)"] --> md
  dp["Mạch nguồn (1)"] & ic["IC nguồn AC DC (1)"] & cn["Đầu nối (2)"] & w2["Dây silicone (1)"] --> dr
```

Module LED và bộ nguồn được làm song song; lắp ráp cuối chờ cả hai. Tổng 59 phút mỗi đèn.

### SD-31 Thời gian của một lô

Lô `W10-LED-DOWNLIGHT-9W` của Quý 4/2026: nhìn ngược từ tuần bán về ngày đặt mua. Ngày lấy từ kế hoạch; ngày làm thật ở [HUONG_DAN_SU_DUNG.md](HUONG_DAN_SU_DUNG.md#14-theo-một-lô-từ-đầu-đến-cuối).

<!-- so-do: SD-31_thoi_gian_mot_lo -->
```mermaid
gantt
  dateFormat YYYY-MM-DD
  axisFormat %d/%m
  title Lô W10-LED-DOWNLIGHT-9W, 108 đèn
  section Vật tư
  Vỏ và tản nhiệt, giao 14 ngày :a1, 2026-10-18, 2026-11-01
  Chip, IC, giao 9 ngày :a2, 2026-10-23, 2026-11-01
  Mạch nguồn, giao 4 ngày :a3, 2026-10-28, 2026-11-01
  Kiểm tra đầu vào 2 ngày :a4, 2026-11-01, 2d
  section Sản xuất
  Làm 18 đèn mỗi ngày :active, b1, 2026-11-24, 2026-12-01
  Kiểm tra cuối 2 ngày :b2, 2026-12-01, 2d
  section Bán
  Tuần bán 10 :c1, 2026-12-03, 7d
```

Vật tư về từ 01/11 vì kế hoạch gộp nhu cầu cả tháng 11 vào một đợt giao, trước lô đầu tiên của tháng hai ngày.
