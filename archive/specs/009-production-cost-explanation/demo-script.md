# Kịch bản trình diễn Feature 009

**Người xem**: hội đồng, có người không chuyên ERP · **Mục tiêu**: khoảng 5 phút
**Dữ liệu**: tổng hợp, trên site thử nghiệm `led-f009-demo.localhost`
**Đăng nhập**: tài khoản **Production Manager** (`led.f006.manager@example.invalid`)

**Thời lượng**: agent đã chạy đủ 7 cảnh trên trình duyệt, hệ thống mất 4,71 giây. Lời thoại dài khoảng 480 âm tiết, tức chừng 3 phút nếu nói chậm, chưa kể thao tác và ngừng. Đây là ước tính: chưa có người diễn tập, nên chưa thể nói là vừa 5 phút.

## Câu chuyện

Nhà máy vừa làm xong 50 đèn LED 9W. Mỗi đèn đắt hơn dự tính. Người quản lý sản xuất muốn biết vì sao, trước khi quyết định nói chuyện với ai.

## Bảy cảnh

Màn hình viết 215,695 theo kiểu số của ERPNext. Khi nói, đọc là "hai trăm mười lăm nghìn sáu trăm chín mươi lăm đồng".

### Cảnh 1 – Câu hỏi của người quản lý

- **Thao tác**: mở **Production Control** (`/desk/production-control`).
- **Thấy**: các lệnh sản xuất, có `MFG-WO-2026-00003`. [Ảnh](qualification/browser/screenshots/demo-01.png)
- **Nói**: "Đây là màn hình theo dõi các lệnh sản xuất. Nó cho biết lệnh nào đang chạy, thiếu gì. Nhưng người quản lý còn một câu hỏi khác: lô vừa xong tốn bao nhiêu, và vì sao khác dự tính?"

### Cảnh 2 – Mở lô đã xong

- **Thao tác**: thanh bên → **Giá thành sản xuất**. Ô **Đơn hàng công việc**: nhập `MFG-WO-2026-00006`.
- **Thấy**: 50 / 50; định mức 215,695; đã ghi 219,219; chênh lệch +3,524. [Ảnh](qualification/browser/screenshots/demo-02.png)
- **Nói**: "Lô này đủ 50 đèn. Theo định mức, mỗi đèn 215.695 đồng. ERPNext đã ghi 219.219 đồng. Cao hơn 3.524 đồng một đèn. Đây là giá trị đã ghi nhận cộng phần ước tính, chưa phải giá thành thực tế đầy đủ. Hai dòng đỏ nói rõ phần còn thiếu."

### Cảnh 3 – Định mức từ đâu ra

- **Thao tác**: tab **Định mức**.
- **Thấy**: vật tư 213,400; công đoạn 2,295; tổng 215,695. [Ảnh](qualification/browser/screenshots/demo-03.png)
- **Nói**: "Định mức giống như công thức nấu ăn kèm bảng giá: cần gì, bao nhiêu, làm mấy phút. Một người lập, một người khác duyệt, duyệt rồi không sửa được. Gần 99 phần trăm là vật tư."

### Cảnh 4 – Vì sao chênh lệch

- **Thao tác**: tab **Chênh lệch**. Chỉ bảng thứ nhất, rồi bảng "Vì sao chênh lệch".
- **Thấy**: vật tư +168,200; công đoạn +8,000; tổng +176,200. Lý do: giá +84,200, lượng +84,000, thời gian +8,000, chưa giải thích 0. [Ảnh](qualification/browser/screenshots/demo-04.png)
- **Nói**: "Cả lô cao hơn 176.200 đồng, có ba lý do. Một: giá mua, chủ yếu là vỏ nhôm và chip. Hai: lượng dùng, 52 vỏ nhôm cho 50 đèn. Ba: lắp ráp và kiểm tra lâu hơn. Hai vỏ dùng thêm tốn gần bằng toàn bộ ảnh hưởng của giá mua. Phần chưa giải thích được bằng không."
- **Chỉ khi được hỏi**: bảng "Cùng tổng đó, nhìn qua mọi cấp" tách công đoạn nằm trong module và bộ nguồn: định mức 36,000, đã ghi 37,200.

### Cảnh 5 – Chứng từ nào chứng minh

- **Thao tác**: tab **Nguồn số liệu**. Chỉ `MAT-STE-2026-00044`.
- **Thấy**: mỗi số có chứng từ. [Ảnh](qualification/browser/screenshots/demo-05.png)
- **Nói**: "Không số nào tự nghĩ ra. Mỗi dòng là một chứng từ có thật trong ERPNext. Ta mở thử một phiếu."

### Cảnh 6 – Truy đến tận phiếu kho

- **Thao tác**: bấm `MAT-STE-2026-00044`. Nếu ERPNext hiện "Không được phép đối với Cài đặt tồn kho", bấm đóng.
- **Thấy**: phiếu Manufacture nhập 20 đèn; dòng `RM-ALUMINUM-HOUSING` ghi 22 cái, giá 43.500. [Ảnh](qualification/browser/screenshots/demo-06.png)
- **Nói**: "Phiếu này nhập 20 đèn nhưng dùng 22 vỏ nhôm. Đây chính là hai vỏ dùng thêm. Hai vỏ nhân giá định mức 42.000 bằng 84.000 đồng. Giờ người quản lý biết cần hỏi xưởng về vỏ nhôm, và hỏi bộ phận mua hàng về giá."

### Cảnh 7 – Khi chưa được kết luận

- **Thao tác**: quay lại **Giá thành sản xuất**, nhập `MFG-WO-2026-00003`.
- **Thấy**: 100 / 320; **Chưa kết luận**; còn trong sản xuất 9,739,812.5 ước tính. [Ảnh](qualification/browser/screenshots/demo-07.png)
- **Nói**: "Lô đèn 12W mới xong 100 trên 320. Con số 7.271 đồng một đèn rất thấp, nhưng không phải tiết kiệm. Hàng tồn ban đầu của dữ liệu mẫu chỉ ghi giá tượng trưng 1.000 đồng. Kho sản xuất lại dùng chung với lệnh khác. Vì vậy hệ thống ghi 'chưa kết luận' thay vì đưa ra một con số đẹp."

### Kết – Giới hạn và giá trị

- **Nói**: "Chức năng này chưa có chi phí sản xuất chung, chưa tách lương và khấu hao. Dữ liệu ở đây là dữ liệu tổng hợp, nên tôi chứng minh cách tính, chưa chứng minh hiệu quả ở nhà máy thật. Giá trị của nó là: người quản lý biết lệch ở đâu, chứng từ nào chứng minh, và khi nào chưa nên kết luận."

## Ba câu phải nói đúng

| Nói | Không nói |
|---|---|
| Giá trị đã ghi nhận cộng phần ước tính | Giá thành thực tế đầy đủ |
| Chi phí ước tính theo giờ làm thực | Lương đã trả |
| Planner không xem được màn hình giá thành này | Planner không thấy giá nào trong ERPNext |

## Câu hỏi có thể gặp

| Câu hỏi | Trả lời |
|---|---|
| ERPNext đã có giá trị thành phẩm, cần thêm gì? | ERPNext cho một con số. Chức năng này tách con số đó theo lý do, chỉ chứng từ và nói phần nào còn thiếu |
| Vì sao 9W và 12W cùng định mức? | Dữ liệu mẫu dùng chung danh sách vật tư cho hai loại đèn. Đã kiểm: mỗi lệnh dùng đúng BOM của mình. Đèn 12W thật sẽ khác |
| Khoản 36.000 đồng là gì? | Công đoạn định mức để làm module và bộ nguồn cho 50 đèn. Trong lệnh lắp đèn, khoản này nằm sẵn trong giá trị hai bộ phận đó, nên không cộng thêm. Số đã ghi là 37.200 vì lắp module lâu hơn |
| Giá và lượng cùng tăng thì tính hai lần? | Không. Hai vỏ dùng thêm tính theo giá định mức ở phần lượng. Phần đắt hơn 1.500 mỗi vỏ chỉ nằm ở phần giá |
| "Chưa giải thích được" bằng 0 có bị ép không? | Không. Đó là giá trị sổ kho trừ định mức trừ từng lý do. Khi thử đưa khoản lạ vào, khoản đó hiện ra |
| 9,74 triệu của lô B có chắc không? | Không, đó là ước tính: lượng còn lại nhân giá đã xuất. Kho dùng chung nên ERPNext không cho biết cái nào của lệnh nào |
| Có cộng chi phí lưu kho và bán hàng không? | Không. Lưu kho sau sản xuất và bán hàng không phải chi phí làm ra sản phẩm. Màn hình liệt kê riêng |
| Lô D có được dựng sẵn không? | Có. Giá mua, hai vỏ dùng thêm và giờ dài hơn được đặt trước để xem hệ thống có tìm đúng không |
| Chức năng này có sửa sổ sách không? | Không, chỉ đọc. ERPNext giữ sổ kho và sổ cái |

## Chuẩn bị

Không phục hồi hay reset site: dữ liệu đã ở đúng trạng thái trình diễn.

```sh
cd /workspace/development/lmd-bench; root=$PWD
redis-cli -p 16509 ping     # phải trả PONG. Nếu không: redis-server --bind 127.0.0.1 --port 16509 --save "" --daemonize yes
cd $root/verification/f009-runtime-20261220/sites
PYTHONPATH=$root/feature009-implementation/custom_apps/led_planning $root/env/bin/python \
  $root/feature009-implementation/specs/009-production-cost-explanation/browser/serve-isolated.py
```

1. Mở `http://127.0.0.1:18509`. Mật khẩu ở tệp riêng `users.json` trong thư mục runtime. Không chiếu tệp này.
2. Đăng nhập trước giờ trình bày. Mở sẵn Production Control.
3. Mở thử `MFG-WO-2026-00006`: phải thấy +3,524.
4. Xong việc, dừng máy chủ bằng Ctrl+C.

## Nếu có sự cố

| Sự cố | Làm gì |
|---|---|
| Trang không tải | Bấm **Làm mới** một lần. Không chờ quá 10 giây |
| Máy chủ hoặc trình duyệt hỏng | Chiếu bảy ảnh `demo-01` đến `demo-07` trong [thư mục ảnh](qualification/browser/screenshots/) theo đúng thứ tự. Nói: "Đây là ảnh chụp lượt chạy ngày 20-12-2026" |
| Phiếu kho không mở | Dùng [ảnh cảnh 6](qualification/browser/screenshots/demo-06.png). Đọc dòng 22 vỏ nhôm |
| Quá giờ | Bỏ cảnh 3. Giữ cảnh 4, 6 và 7 |

## Ghi lại khi diễn tập

| Ngày | Người trình bày | Thời gian thực | Chỗ bị vấp |
|---|---|---|---|
| | | | |
