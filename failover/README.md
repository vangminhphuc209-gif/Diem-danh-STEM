# Chạy EduSAMS trên 2 máy (máy chính + máy dự phòng)

Mô hình **chính – dự phòng**: tại mỗi thời điểm chỉ **một** máy nhận request từ `edusams.pro.vn`.
Lý do: dữ liệu nằm trong file SQLite trên từng máy. Nếu 2 máy cùng nhận request, dữ liệu sẽ bị tách làm đôi.

```
                 Cloudflare Tunnel "edusams.pro.vn"
                  /                          \
     cloudflared BẬT                      cloudflared TẮT (chờ)
   ┌──────────────────┐   LAN, mỗi 5 phút   ┌──────────────────┐
   │   MÁY CHÍNH      │ ── bản chụp DB ───▶ │   MÁY DỰ PHÒNG   │
   │ primary_snapshot │  \\IP\edusams-sync  │ standby_sync     │
   │ primary_guard    │ ◀── kiểm tra :8000 ─│ standby_watchdog │
   └──────────────────┘                     └──────────────────┘
```

| Script | Máy | Việc |
|---|---|---|
| `primary_snapshot.ps1` | chính | Mỗi 5 phút chụp DB (hot backup, không dừng web) và thư mục `uploads` vào `C:\EduSAMS-Sync` |
| `primary_guard.ps1` | chính | Chỉ bật cloudflared khi máy dự phòng **không** tiếp quản |
| `standby_sync.ps1` | dự phòng | Mỗi 5 phút kéo bản chụp mới nhất về |
| `standby_watchdog.ps1` | dự phòng | Máy chính không trả lời 3 lần liên tiếp (~1,5 phút) thì bật backend và cloudflared, rồi cảnh báo |
| `failback.ps1` → `primary_restore.ps1` | dự phòng → chính | Chạy tay để trả về máy chính, mang theo dữ liệu mới |

## 1. Cài máy chính (máy hiện tại)

1. Sửa `failover\config.ps1`: `$PrimaryHost` (IP máy chính), `$StandbyHost` (IP máy dự phòng).
   Nên đặt **IP tĩnh** cho cả 2 máy (hoặc gán IP cố định trên router).
2. Mở PowerShell **Run as Administrator** rồi chạy:
   ```powershell
   powershell -ExecutionPolicy Bypass -File C:\Users\FPT\Diem-danh-STEM\failover\install_primary.ps1
   ```
   Script sẽ chia sẻ thư mục `C:\EduSAMS-Sync`, mở cổng 8000 trong LAN, tạo 2 task tự động
   và chuyển dịch vụ cloudflared sang chế độ *Manual* (từ giờ `primary_guard` bật/tắt nó).

## 2. Cài máy dự phòng

1. Copy toàn bộ thư mục dự án sang (ví dụ dùng `git clone`), cài venv Python và thư viện giống máy chính.
   **Copy cả file `backend\.env`**: phải cùng `JWT_SECRET` để người dùng không bị đăng xuất khi chuyển máy.
2. Cài cloudflared cho **cùng tunnel**: Cloudflare → Zero Trust → Networks → Tunnels → `edusams.pro.vn` →
   **Add a replica**, rồi chạy lệnh `cloudflared service install ...` mà Cloudflare đưa (bằng quyền Admin).
3. Lưu mật khẩu để máy dự phòng vào được thư mục chia sẻ của máy chính. Lệnh sẽ hỏi mật khẩu tài khoản Windows của máy chính:
   ```powershell
   cmdkey /add:192.168.1.71 /user:TEN-MAY-CHINH\TenTaiKhoan /pass
   ```
4. Mở PowerShell **Run as Administrator** rồi chạy:
   ```powershell
   powershell -ExecutionPolicy Bypass -File <thư mục dự án>\failover\install_standby.ps1
   ```
5. Bật tự động đăng nhập Windows cho máy dự phòng. Task đồng bộ dùng mật khẩu mạng đã lưu, nên chỉ chạy khi đã đăng nhập.

> ⚠️ **Không chạy `start.bat` trên máy dự phòng** khi nó đang chờ. Máy chính nhận biết máy dự phòng
> "đang tiếp quản" bằng cách xem backend máy dự phòng (cổng 8000) có chạy hay không. Nếu bạn tự chạy backend, máy chính sẽ tự tắt cloudflared.

## 3. Khi máy chính hỏng

Không cần làm gì. Sau khoảng 1,5 phút máy dự phòng tự tiếp quản. Bạn nhận cảnh báo dạng popup (và Telegram nếu có cấu hình).
Dữ liệu trên máy dự phòng là bản chụp gần nhất, nên có thể **mất tối đa ~5 phút** dữ liệu cuối cùng.

## 4. Trả về máy chính (làm tay, khi máy chính đã sửa xong)

Khi máy chính khởi động lại, `primary_guard` thấy máy dự phòng đang tiếp quản nên giữ cloudflared **tắt** và hiện nhắc nhở.

1. Trên **máy dự phòng** (Admin): `failover\failback.ps1`. Script tắt web trên máy dự phòng và gửi dữ liệu mới nhất sang máy chính.
2. Trên **máy chính** (Admin): `failover\primary_restore.ps1`. Script sao lưu DB cũ của máy chính vào
   `backend\data\backups\pre_failback_*`, nhận dữ liệu mới, rồi bật lại web.

Web sẽ ngừng khoảng 1–3 phút giữa hai bước.

## Kiểm tra và xử lý sự cố

- Nhật ký: `logs\failover.log` trên từng máy.
- Trạng thái máy dự phòng: `.run\failover\state.txt` (`PASSIVE` hoặc `ACTIVE`).
- Muốn tự quản lý cloudflared trên máy chính (bảo trì): tạo file `.run\failover\primary_hold`, xoá đi để `primary_guard` hoạt động lại.
- Xem các task: mở Task Scheduler, tìm các task tên bắt đầu bằng `EduSAMS`.
- Gỡ: xoá các task `EduSAMS *`, chạy `Set-Service cloudflared -StartupType Automatic` trên máy chính, `Remove-SmbShare edusams-sync`.
