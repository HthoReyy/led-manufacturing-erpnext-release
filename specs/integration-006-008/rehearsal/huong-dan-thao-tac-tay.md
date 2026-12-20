# Thao tác tay bước 4, 11, 12 trên form ERPNext

Dùng cùng [kịch bản demo](../demo-script.md). **T** là ngày demo. Địa chỉ `http://localhost:18506`. Tài khoản `led.f006.<vai trò>@example.invalid`, mật khẩu nằm trong tệp riêng của runtime (ngoài Git). Nên đăng nhập sẵn mỗi vai trò trong một hồ sơ trình duyệt riêng.

## Hộp báo quyền của ERPNext

Ba hộp dưới đây do form chuẩn của ERPNext bật lên vì vai trò không được đọc bảng cài đặt hoặc hồ sơ nhân viên. **Đóng bằng dấu × rồi làm tiếp**; nếu chưa đóng, nút phía sau không bấm được.

| Vai trò | Form | Thông báo |
|---|---|---|
| warehouse | Stock Entry | No permission for Stock Settings |
| shopfloor | Job Card | Insufficient Permission for Employee |
| warehouse | Purchase Receipt | No permission for Buying Settings (có thể hiện hai lần) |

## Bước 4

| Vai trò | Mở | Thao tác |
|---|---|---|
| purchasing | Purchase Order 220 tản nhiệt | **Update Items** → ô *Reqd by date* → `T+9` → **Update** |
| sales | Sales Order của lệnh B | **Update Items** → ô *Delivery Date* → `T+4` → **Update** |

Ngày gõ dạng `dd-mm-yyyy`. Kết quả: B **Chờ hàng về**, có nguy cơ trễ, làm được ngay 100, sẵn sàng T+9.

## Bước 11

Làm sau bước 10. Muốn tập riêng bước này thì chạy bước 5–10 trước.

**a. warehouse — chuyển vật tư**: Work Order B → **Start** → số lượng 320 → **Create** → đóng hộp báo → **Save** → **Submit** → **Yes**.

**b. shopfloor rồi manager — ba Job Card**, lần lượt Final Assembly, Electrical Testing, Packaging (mở danh sách Job Card, lọc theo Work Order B):

> **Không bấm Start Job.** Nút này bắt chọn nhân viên, vai trò Shop Floor không đọc được Employee nên không đi tiếp được.

1. shopfloor: tab **Time logs** → **Add row**, để trống *Employee*, nhập theo bảng, *Completed Qty* = 320 → **Save**.
2. manager: mở Job Card đó → **Submit** → **Yes**.

| Job Card | From Time (ngày T−1) | To Time (ngày T−1) |
|---|---|---|
| Final Assembly | 11:00:00 | 11:30:00 |
| Electrical Testing | 11:35:00 | 12:05:00 |
| Packaging | 12:10:00 | 12:40:00 |

Phải dùng khung giờ này hoặc khung khác còn trống: các Job Card của lệnh C đã chiếm buổi sáng từ 08:00 trên cùng máy, ERPNext từ chối giờ trùng ("is overlapping with").

**c. warehouse — nhập một phần thành phẩm**: Work Order B → **Finish** → số lượng **100** → **Create** → đóng hộp báo → **Save** → **Submit** → **Yes**.

Kết quả: B *In Process*, đã nhập 100; tản nhiệt tồn 180; A chuyển sang **Chờ hàng về**, làm được ngay 180.

## Bước 12

warehouse: Purchase Order → **Create** → **Purchase Receipt** → đóng hộp báo → **Save** → **Submit** → **Yes**.

Kết quả: tản nhiệt tồn 400; A **Sẵn sàng**, làm được 400.
