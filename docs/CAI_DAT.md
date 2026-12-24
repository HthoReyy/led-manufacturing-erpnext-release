# Cài đặt và chạy bản demo

Dành cho thành viên nhóm và người chấm muốn chạy sản phẩm trên máy của mình. Cách 1 là đủ cho hầu hết mọi người.

## Cách 1. Docker (Windows, macOS, Linux)

Không cần cài ERPNext, Python hay cơ sở dữ liệu. Docker tự dựng tất cả, kèm dữ liệu demo.

### Cần có

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (Windows, macOS) hoặc Docker Engine có Compose v2 (Linux). Trên Windows, chọn WSL 2 khi cài.
- [Git](https://git-scm.com/downloads).
- Khoảng 10 GB đĩa trống, và ít nhất 4 GB RAM cho Docker.

### Chạy lần đầu

Mở Docker Desktop, đợi đến khi nó báo đang chạy. Mở PowerShell hoặc Terminal:

```sh
git clone https://github.com/HthoReyy/led-manufacturing-erpnext-release.git
cd led-manufacturing-erpnext-release
docker compose up -d
docker compose logs -f app
```

Lần đầu mất khoảng 10 đến 20 phút, tùy mạng và máy: Docker tải ERPNext, tạo cơ sở dữ liệu rồi nạp dữ liệu demo. Khi thấy dòng `Sẵn sàng: http://localhost:18511` thì bấm `Ctrl+C` để thoát phần xem nhật ký (bản demo vẫn chạy).

Mở <http://localhost:18511>, đăng nhập, rồi chọn **Bảng kế hoạch** ở menu trái.

| Tài khoản | Vai trò |
|---|---|
| `kehoach@led.example` | Nhân viên kế hoạch: lập và tính kế hoạch |
| `quanly@led.example` | Quản lý sản xuất: duyệt, điều hành |
| `muahang@led.example` | Nhân viên mua hàng: tạo Đơn mua hàng |
| `Administrator` | Quản trị ERPNext, chỉ khi cần xem cấu hình |

Mật khẩu chung: `LedPlan@2026`. Mật khẩu này công khai, chỉ dùng cho bản demo trên máy cá nhân; bản demo chỉ mở cho chính máy đang chạy nó.

### Dùng hằng ngày

Chạy các lệnh trong thư mục dự án:

| Việc | Lệnh |
|---|---|
| Tắt, giữ dữ liệu | `docker compose stop` |
| Mở lại | `docker compose up -d` |
| Trả dữ liệu demo về ban đầu, sau khi bấm thử | `docker compose exec app demo restore demo` |
| Dựng lại dữ liệu cho hôm nay | `docker compose exec app demo today` |
| Lưu một bản dữ liệu của mình, rồi trả về bản đó | `docker compose exec app demo save TEN`, `docker compose exec app demo restore TEN` |
| Lấy mã mới của nhóm | `git pull`, `docker compose up -d --build`, `docker compose exec app demo migrate`, `docker compose restart app` |
| Xóa hẳn bản demo và dữ liệu của nó | `docker compose down -v` |

**Vì sao cần `demo today`?** Dữ liệu demo gồm một quý đang chạy, một quý đã duyệt và một quý còn nháp, tính theo **ngày nạp**. Để vài tuần rồi mới mở lại thì các lô
chưa làm sẽ bị tính là trễ. Lệnh này mất 1 đến 2 phút, xóa mọi thay đổi bạn đã làm trên bản demo và dựng lại theo ngày hôm nay; lịch sử bán không đổi. Dữ liệu dùng được đến cuối năm 2027.

Vì vậy số liệu trên máy bạn có thể khác các ảnh và số trong tài liệu, vốn lấy từ dữ liệu nạp ngày 24/12/2026.

### Đổi cổng hoặc mật khẩu

Tạo tệp `.env` cạnh `compose.yaml` **trước lần chạy đầu** (tệp này không vào Git):

```sh
LED_PORT=18600
LED_DEMO_PASSWORD=mat-khau-cua-ban
```

Cổng đổi được bất cứ lúc nào, rồi chạy lại `docker compose up -d`. Mật khẩu chỉ được đặt khi dữ liệu được tạo.

### Khi gặp lỗi

| Hiện tượng | Cách xử lý |
|---|---|
| `Cannot connect to the Docker daemon` | Docker Desktop chưa chạy. Mở nó và đợi |
| `port is already allocated` | Cổng 18511 đang bận. Đặt `LED_PORT` khác trong `.env` |
| Trình duyệt không mở được trang | Lần chạy đầu chưa xong. Xem `docker compose logs -f app`, đợi dòng `Sẵn sàng` |
| Nhật ký dừng vì hết đĩa hoặc bị tắt giữa chừng (`Killed`) | Tăng RAM cho Docker lên 4 GB trở lên, dọn đĩa, rồi `docker compose up -d`. Lần chạy đầu bị ngắt thì tự làm lại từ đầu |
| Mọi lô đều trễ, nhiều cảnh báo đỏ | Dữ liệu đã cũ: `docker compose exec app demo today` |
| Muốn làm lại từ đầu | `docker compose down -v`, rồi `docker compose up -d` |

Vẫn lỗi thì gửi cho nhóm kết quả của `docker compose ps` và `docker compose logs app`.

## Cách 2. Trên một Bench có sẵn

Dành cho người sửa mã. Cần Bench với Frappe v16, ERPNext v16, MariaDB và `redis-server`. Bản đang dùng: Frappe 16.56.0, ERPNext 16.54.0, Python 3.14, MariaDB 10.11 (bản Docker dùng 11.8).

```sh
cd TÊN_BENCH
git clone https://github.com/HthoReyy/led-manufacturing-erpnext-release.git
cd led-manufacturing-erpnext-release
../env/bin/python -m pip install -r docker/requirements.txt
export LED_DB_ROOT_PASSWORD=...              # tài khoản root của MariaDB, để tạo cơ sở dữ liệu riêng
../env/bin/python scripts/demo_site.py create    # tạo site riêng led-plan-demo.localhost và nạp dữ liệu
../env/bin/python scripts/demo_site.py start     # http://localhost:18511
```

- Trong dev container của `frappe_docker` không cần đặt `LED_DB_ROOT_PASSWORD`; script tự đọc cấu hình của container. VS Code không tự chuyển cổng này:
  mở tab **Ports** → **Forward a Port** → `18511`.
- Mật khẩu của các tài khoản được tạo ngẫu nhiên, nằm trong `verification/plan010-runtime/users.json` của Bench, ngoài Git. Đặt `LED_DEMO_PASSWORD` trước `create` nếu muốn tự chọn.
- Các lệnh khác giống cách 1, thay `docker compose exec app demo` bằng `../env/bin/python scripts/demo_site.py`: `today`, `restore demo`, `save TÊN`, `migrate`, `test`, `stop`.
- Site demo có cơ sở dữ liệu, thư mục và Redis riêng, không đụng vào site khác của Bench.

Cài app vào một site ERPNext khác: đưa thư mục `custom_apps/led_planning` vào `apps/` của Bench, cài các thư viện trên, rồi `bench --site TÊN_SITE install-app led_planning`.
Site đó cần có sẵn sản phẩm, định mức, máy, giá mua và Đơn bán hàng của ít nhất 621 ngày (khoảng 21 tháng) để dùng PPC-WLS; ít hơn thì chỉ dùng được Seasonal Naive. Nhóm chưa thử cách này trên một doanh nghiệp thật.

## Kiểm thử

```sh
docker compose exec app demo test engine    # thuật toán
docker compose exec app demo test           # trên site demo, tự hoàn tác
```

GitHub chạy đúng các bước này trên một máy sạch mỗi khi `main` thay đổi, xem tab
[Actions](https://github.com/HthoReyy/led-manufacturing-erpnext-release/actions).
