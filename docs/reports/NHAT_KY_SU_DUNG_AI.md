# Nhật Ký Sử Dụng Antigravity Sửa Chữa, Cập Nhật Code & Nâng Cấp Website EduSAMS

> Tài liệu tổng hợp toàn bộ quá trình sử dụng **Antigravity** để **khởi chạy, khắc phục lỗi, bổ sung tính năng, nâng cấp giao diện, tối ưu AI tầm xa/đám đông và triển khai thực tế lên máy chủ Cloud VPS** cho nền tảng **Diem-danh-STEM / EduSAMS** từ ngày `06/11/2026` đến ngày `18/12/2026`, kèm danh sách tệp và các phần mã nguồn (code) đã được thêm mới hoặc chỉnh sửa.

---

## 1. Tổng Quan Tiến Trình Nâng Cấp

| Hạng mục | Chi tiết |
| :--- | :--- |
| **Thời gian thực hiện** | `06/11/2026` – `18/12/2026` |
| **Phạm vi tác động** | Backend (FastAPI/SQLite/PostgreSQL), Frontend (React/Vite + Vanilla App), Edge AI (OpenCV/ONNX/DirectML RTX 2050), Mobile (Capacitor/Flutter), Hạ tầng (Cloud VPS `221.132.16.179` / Docker / Nginx / Tên miền `edusams.pro.vn` & Windows Failover) |
| **Quy mô mã nguồn** | Hơn **140 tệp mã nguồn, kịch bản mô phỏng, hạ tầng VPS & kiểm thử** được thêm mới hoặc nâng cấp qua **6 giai đoạn** |
| **Kiểm thử tự động** | Bộ kiểm thử `pytest` toàn diện (`test_security_hardening.py`, `test_vps_upload_security.py`, `test_website_audit_acceptance.py`, `test_profile_update.py`, `test_assistant*.py`, `test_trends.py`...) + mô phỏng thực nghiệm đám đông 20 học sinh |

---

## 2. Nhật Ký Chi Tiết Theo Từng Giai Đoạn

### Giai đoạn 1: Khởi chạy hệ thống, sửa lỗi & nâng cấp tính năng cốt lõi (06/11 – 24/11/2026)

#### 1. Ngày 06/11/2026 — Thiết lập môi trường & Khởi chạy dự án
- **Vấn đề & Nâng cấp:** Khởi tạo môi trường chạy local, sinh khóa `JWT_SECRET`, khắc phục lỗi Vite quét nhầm các trang HTML tĩnh gây lỗi dependency scan, xác minh luồng đăng nhập học sinh.
- **Tệp đã thêm / sửa:**
  - `backend/.env` *(thêm mới)*: Khai báo `DEBUG=true`, `JWT_SECRET`, `JWT_EXPIRE_HOURS=72`, `JWT_REFRESH_EXPIRE_DAYS=14`, cấu hình CORS.
  - `frontend-web/vite.config.js` *(chỉnh sửa)*: Giới hạn điểm vào `optimizeDeps: { entries: ['index.html'] }`.

#### 2. Từ 08/11 đến 24/11/2026 — Hoàn thiện nhận diện AI, Nề nếp THPT, OTP & Đóng gói Android
- **Ngày 08/11 — Chuyển chế độ Webcam, tối ưu Windows `.bat` & dịch vụ nền:**
  - *Đã sửa:* `edge/data/cameras.json` (đổi `RTSP` sang `WEBCAM`, `stream_url: "0"`), `start.bat`, `run_camera.bat`, `stop.bat` (hỗ trợ UTF-8 `chcp 65001`, tự dò `venv`, giải phóng cổng `8000`, kiểm tra `/health`), `edge/supervisor.py`, `edge/face_engine.py` (`cv2.CAP_DSHOW` + UTF-8 stdout), `backend/app/main.py`.
  - *Đã thêm:* `backend/app/services/backup_service.py`, `vector_service.py`, `telegram_service.py`.
- **Ngày 09/11 — Chống giả mạo khuôn mặt (Anti-Spoofing), chuẩn đồng phục THPT & mở mạng LAN:**
  - *Đã sửa:* `edge/anti_spoofing.py` (tăng độ chính xác phát hiện ảnh/màn hình điện thoại), `edge/uniform/uniform_color_analyzer.py`, `edge/uniform_checker.py`, `edge/main.py` (bỏ kiểm tra khăn quàng đỏ đối với khối THPT, chuẩn hóa nhận diện trang phục).
  - *Đã thêm / sửa mạng LAN:* `mo_cong_mang_lan.bat` *(thêm mới)*, `frontend-web/config.js`, `frontend-web/app/index.html` (tự nhận diện IP LAN máy chủ).
- **Ngày 10/11 — Bổ sung luồng Quên mật khẩu & sửa đường dẫn khởi chạy:**
  - *Đã thêm:* `frontend-web/src/features/auth/ForgotPasswordModal.jsx`.
  - *Đã sửa:* `backend/app/routers/auth.py`, `frontend-web/src/features/auth/LoginModal.jsx`, `frontend-web/src/services/authService.js`, `frontend-web/src/App.jsx`, `start.bat`.
- **Ngày 11/11 — Đóng gói ứng dụng di động Android qua Capacitor:**
  - *Đã thêm:* `frontend-web/capacitor.config.json`, `mo_du_an_android.bat`, cấu hình `AndroidManifest.xml` & quyền Camera/Internet.
- **Ngày 12/11 — Tự động trừ điểm nề nếp (I.1 & I.2), Học sinh tự quét khuôn mặt đa góc & OTP SĐT:**
  - *Đã thêm:* `backend/app/routers/discipline_criteria.py`, `edge/tools/get_active_camera.py`, `tests/test_face_enroll_quy.py`.
  - *Đã sửa:* `backend/app/database.py`, `backend/app/routers/attendance.py`, `backend/app/routers/notifications.py` (tự động trừ điểm và gửi cảnh báo về Đoàn Thanh niên & GVCN), `backend/app/routers/students.py`, `backend/app/routers/biometric.py` (cho phép học sinh tự đăng ký/cập nhật 5 góc khuôn mặt), `backend/app/routers/auth.py` (gửi OTP đặt lại mật khẩu qua SĐT).
- **Ngày 19/11 & 24/11 — Sửa lỗi ảnh đại diện, cảnh báo che camera & chuẩn hóa mốc giờ đi muộn:**
  - *Đã sửa:* `backend/app/routers/auth.py`, `backend/app/routers/students.py`, `backend/app/services/camera_service.py` (cảnh báo che/mất tín hiệu camera), `frontend-web/src/components/layout/Navbar.jsx`, `frontend-web/src/features/student/StudentQRCard.jsx`, `edge/main.py` (đồng bộ múi giờ local để điểm danh đúng giờ không bị tính đi muộn).

---

### Giai đoạn 2: Kết nối Camera IP thực tế, Tên miền & Chuyển máy chủ (26/11 – 02/12/2026)

#### 3. Kết nối Camera IP Imou / EZVIZ & Triển khai tên miền `edusams.pro.vn`
- **Vấn đề & Nâng cấp:** Chuyển từ webcam sang luồng RTSP cổng `554` của camera IP Imou/EZVIZ qua mạng LAN; cấu hình **Cloudflare Tunnel** xuất bản website qua tên miền `edusams.pro.vn` và đồng bộ sang máy chủ vận hành 24/7.
- **Tệp đã sửa:**
  - `frontend-web/vite.config.js`: Mở `host: '0.0.0.0'` và khai báo `allowedHosts: ['edusams.pro.vn']` để nhận kết nối từ Cloudflare Tunnel.
  - `edge/go2rtc.yaml` & `edge/data/cameras.json`: Chuẩn hóa cấu hình RTSP camera trường học.

---

### Giai đoạn 3: Quản trị Admin, Giao diện Dark/Light Mode & Bảo mật Đợt 1 (01/12 – 03/12/2026)

#### 4. Ngày 01/12/2026 — Chức năng Admin xóa tài khoản đơn lẻ & hàng loạt
- **Vấn đề & Nâng cấp:** Khắc phục nút xóa chỉ hiển thị UI nhưng chưa gọi API; bổ sung cơ chế xóa an toàn toàn bộ dữ liệu liên kết của tài khoản không sử dụng và khóa quyền chỉ dành riêng cho `ADMIN`.
- **Tệp đã thêm / sửa:**
  - `backend/app/routers/users.py`: Thêm `ToggleUserStatusRequest`, `BulkDeleteUsersRequest`, hàm `_delete_user_safely(conn, user_id)` và endpoint xóa đơn lẻ/hàng loạt.
  - `frontend-web/src/services/userService.js`, `frontend-web/src/features/admin/SchoolMemberManagement.jsx`, `frontend-web/src/features/feed/SchoolFeed.jsx`, `frontend-web/app/index.html`, `backend/tests/test_school_users_management.py`.

#### 5. Ngày 02/12/2026 — Đại tu Giao diện UI/UX & Chế độ Sáng/Tối (Dark/Light Mode)
- **Vấn đề & Nâng cấp:** Thiết kế lại hệ thống giao diện hiện đại, đồng bộ bảng màu Tailwind, hiệu ứng chuyển mượt và hỗ trợ chuyển đổi Sáng/Tối toàn trang.
- **Tệp đã thêm / sửa:**
  - `frontend-web/src/hooks/useTheme.jsx` *(thêm mới)*: Cung cấp `ThemeProvider` và hook `useTheme`.
  - `frontend-web/tailwind.config.js`, `frontend-web/src/index.css`, `Navbar.jsx`, `App.jsx`, `LoginModal.jsx`, `SchoolFeed.jsx`, `Button.jsx`, `Modal.jsx`.

#### 6. Ngày 03/12/2026 — Gia cố Bảo mật Đợt 1, Sửa lỗi xem ảnh & Quản lý tài khoản Khối 10
- **Vấn đề & Nâng cấp:** Tăng vòng lặp băm mật khẩu `PBKDF2`, chống timing attack, giới hạn tần suất request (Rate Limiting), sửa lỗi proxy không hiển thị ảnh `/uploads` trên cổng `5173`, tạo trang quản lý nhanh tài khoản học sinh Khối 10.
- **Tệp đã thêm / sửa:**
  - `backend/app/core/security.py` (`PBKDF2_ITERATIONS`, `constant_time_equals`), `backend/app/core/rate_limit.py` (`_TRUSTED_PROXY_NETS`), `backend/app/core/deps.py`, `backend/app/main.py`.
  - `frontend-web/app/grade10_accounts.html` *(thêm mới)*, `backend/tests/test_security_hardening.py` *(thêm mới)*, `backend/tests/test_admin_bulk_accounts.py` *(thêm mới)*.

---

### Giai đoạn 4: Mở rộng Đa trường, Dự phòng Failover, Thi đua BGH, QR, Xu hướng & Trợ lý AI (04/12 – 12/12/2026)

#### 7. Ngày 04/12 – 07/12/2026 — Máy chủ dự phòng tự động (Failover) & Trạm Camera từ xa đa trường
- **Vấn đề & Nâng cấp:** Đảm bảo hệ thống không gián đoạn khi máy chủ chính gặp sự cố; cho phép lắp trạm Camera Edge ở một trường khác kết nối và đẩy khung hình về máy chủ trung tâm.
- **Tệp đã thêm / sửa:**
  - **Cụm Failover Primary/Standby *(thêm mới)*:** `failover/README.md`, `failover/standby_watchdog.ps1`, `failover/primary_snapshot.ps1`, `failover/standby_sync.ps1`, `failover/failback.ps1`, `failover/snapshot_db.py`.
  - **Trạm Camera trường học từ xa *(thêm mới)*:** `cai_dat_tram_truong.bat`, `chay_tram_truong.bat`, `edge/tools/setup_school_station.py`, `backend/app/services/remote_frame_store.py`, `edge/stranger_filter.py`, `edge/tools/test_rtsp.py`, `backend/tests/test_remote_camera_frames.py`.

#### 8. Ngày 08/12 – 10/12/2026 — Chấm điểm Thi đua Ban Giám Hiệu, Đăng nhập QR & Cẩm nang Hướng dẫn Học sinh
- **Vấn đề & Nâng cấp:**
  - Xây dựng quy trình Giám thị chấm điểm thi đua tuần và Hiệu trưởng ký duyệt/trả lại bảng điểm trước khi công bố toàn trường.
  - Bổ sung trang quét và đăng nhập nhanh bằng thẻ QR học sinh, tối ưu bộ quét sinh trắc học trên trình duyệt và Service Worker cache mới nhất trên điện thoại.
  - Tạo bộ tài liệu hình ảnh hướng dẫn học sinh đăng nhập và quét khuôn mặt 5 góc (`docs/huong_dan_hoc_sinh/huong_dan_hoc_sinh.html`).
- **Tệp đã thêm / sửa:**
  - `backend/app/routers/emulation.py` *(thêm mới)*, `backend/tests/test_bgh_roles_emulation.py` *(thêm mới)*, `frontend-web/src/features/classes/ClassHub.jsx`, `SchoolSearchModal.jsx`, `NotificationBell.jsx`.
  - `frontend-web/app/qr.html` *(thêm mới)*, `backend/tests/test_qr_login.py` *(thêm mới)*, `frontend-web/assets/js/biometric-scanner.js`, `frontend-web/sw.js`.

#### 9. Ngày 11/12/2026 — Phân tích Xu hướng Nề nếp (Trends) & Trợ lý Ảo AI Đa trường (Assistant)
- **Vấn đề & Nâng cấp:**
  - **Phân tích xu hướng:** Thống kê chuỗi ngày chuyên cần/vi phạm từ 7–365 ngày, lọc học sinh tái phạm cho GVCN và sinh nhận xét AI cá nhân hóa theo từng đối tượng xem (Giáo viên / Phụ huynh / Học sinh).
  - **Trợ lý AI hỏi đáp trên web:** Hỗ trợ trả lời tự động nội quy trường học, hướng dẫn sử dụng theo vai trò, đọc tài liệu `.docx`/`.pdf` của từng trường với cô lập thành viên đa trường chặt chẽ.
- **Tệp đã thêm / sửa:**
  - **Module Xu hướng *(thêm mới)*:** `backend/app/routers/trends.py`, `backend/app/services/trend_analysis_service.py`, `frontend-web/src/features/trends/TrendAnalysis.jsx`, `TrendCharts.jsx`, `trendService.js`, `backend/tests/test_trends.py`; *chỉnh sửa* `ParentChildTimeline.jsx`, `useRoleAccess.js`.
  - **Module Trợ lý AI *(thêm mới)*:** `backend/app/routers/assistant.py`, `backend/app/services/assistant_service.py`, `assistant_advice.py`, `assistant_docs.py`, `assistant_guide.py`, `frontend-web/src/features/assistant/AssistantWidget.jsx`, `frontend-web/assets/js/assistant-widget.js`, `assistantService.js`, `backend/tests/test_assistant.py`, `backend/tests/test_assistant_multischool.py`.

---

### Giai đoạn 5: Đại nâng cấp Bảo mật Dữ liệu Tải lên + VPS & Tối ưu Nhận diện Đám đông `[crowd-20]` (13/12/2026)

#### 10. Ngày 13/12/2026 (19:42 – 20:04) — Đại nâng cấp Bảo mật Dữ liệu Người dùng Tải lên & Máy chủ VPS
- **Mục tiêu:** Bảo vệ tuyệt đối dữ liệu cá nhân, ảnh sinh trắc học, giấy tờ tùy thân và tài liệu của người dùng trong suốt vòng đời (**khi tải lên -> khi xử lý trên RAM -> khi lưu trữ trên ổ cứng VPS -> khi phân quyền truy xuất -> khi xóa bỏ**) và gia cố toàn diện hạ tầng Docker/Nginx/Linux VPS.
- **Tổng hợp 6 nhóm nâng cấp & tệp mã nguồn:**
  1. **Mã hóa dữ liệu lưu trữ trên đĩa (Encryption at Rest — AES-256-GCM):**
     - *Tạo mới:* `backend/app/core/crypto.py` (mã hóa xác thực `AES-256-GCM` dẫn xuất khóa 256-bit bằng `HKDF-SHA256` từ `DATA_ENCRYPTION_KEY`, header `STEMENC1`, phân quyền thư mục `0700` và tệp nhạy cảm `0600` trên Linux VPS).
     - *Chỉnh sửa:* `backend/app/routers/auth.py` (mã hóa ảnh CCCD/giấy tờ `idcard_*` trước khi ghi xuống đĩa), `backend/app/services/backup_service.py` (mã hóa bản sao lưu nóng cơ sở dữ liệu thành `.db.gz.enc`), `backend/app/config.py`, `backend/.env.example`, `backend/requirements.txt`.
  2. **Khử siêu dữ liệu EXIF GPS & Chống Decompression Bomb / ZIP-Bomb / XXE khi tải tệp:**
     - *Chỉnh sửa:* `backend/app/core/security.py` (thêm `sanitize_image_bytes` xoay chuẩn chiều ảnh điện thoại rồi tái mã hóa pixel sạch để xóa 100% tọa độ GPS nhà riêng, số sê-ri thiết bị và mã độc nối đuôi polyglot; chặn ảnh >25MP; kiểm tra chặt chữ ký `RIFF....WEBP`; thêm `read_upload_file_limited` đọc theo luồng 64KB chống tràn RAM VPS).
     - *Chỉnh sửa:* `backend/app/routers/biometric.py`, `students.py`, `schools.py`, `backend/app/services/rule_parser_service.py`, `assistant_docs.py` (kiểm tra magic bytes `%PDF-` / `PK\x03\x04`, chặn tỷ lệ giải nén ZIP-bomb, từ chối XML chứa `<!DOCTYPE` / `<!ENTITY` chống XXE/Billion Laughs, giới hạn số trang PDF).
  3. **Kiểm soát `/uploads/*` Mặc định Từ chối (Default-Deny), Cô lập Đa trường & Quyền được xóa (Nghị định 13/2023/NĐ-CP):**
     - *Chỉnh sửa:* `backend/app/core/upload_access.py` (chuyển sang Default-Deny, chặn tuyệt đối đuôi thực thi `.html/.svg/.js/.php/.py/.sh/.env/.db`, bắt buộc quyền cán bộ cùng trường mới được tải `reports/*` và `idcard_*`, tra cứu `school_id` từ DB cho ảnh `faces/{code}.jpg` để chặn xem chéo trường).
     - *Chỉnh sửa:* `backend/app/main.py` (gắn `Content-Security-Policy: default-src 'none'; sandbox` cho mọi tệp tải lên và giải mã `idcard_*` trực tiếp trên RAM khi người có thẩm quyền xem), `backend/app/routers/posts.py` (khóa đọc/bình luận/xóa bình luận chéo trường), `backend/app/routers/compliance.py` (xóa vật lý toàn bộ tệp ảnh khuôn mặt khỏi `UPLOAD_DIR` và `EDGE_DATA_DIR` + bảng `student_face_samples` khi thu hồi sinh trắc học).
  4. **Bảo mật Web/API sau Reverse Proxy, Chống SSRF Cloud VPS, Chống CSV Injection & Xoay vòng Refresh Token:**
     - *Chỉnh sửa:* `backend/app/core/rate_limit.py` (`is_https_request` nhận diện HTTPS thực qua Nginx/Cloudflare tin cậy, chống giả mạo `X-Forwarded-Proto` từ IP ngoài), `backend/app/main.py` & `auth.py` (bật cờ `Secure` cho cookie, HSTS, CSP, COOP/CORP và middleware chặn gói tin vượt `MAX_REQUEST_BODY_MB`).
     - *Chỉnh sửa:* `edge/net_discovery.py` & `backend/app/routers/cameras.py` (`validate_safe_camera_url` chặn SSRF dò Cloud Metadata `169.254.169.254`, `localhost` và cổng nội bộ `22, 5432, 6379...`), `backend/app/services/report_service.py` (`sanitize_csv_cell` chống thực thi mã độc Excel Formula Injection), `frontend-web/src/services/api.js` (lưu `refresh_token` mới sau mỗi lần xoay vòng token).
  5. **Gia cố Hạ tầng VPS, Docker, Nginx & Vệ sinh Git:**
     - *Chỉnh sửa:* `backend/Dockerfile` (chạy user không đặc quyền `appuser` UID `10001`, gỡ bỏ trình biên dịch `build-essential`), `docker-compose.yml` (xóa mật khẩu mặc định cứng, bật mật khẩu Redis & vô hiệu hóa `FLUSHALL`/`CONFIG`, thêm `cap_drop: ALL`, `no-new-privileges`, `pids_limit`, tách mạng nội bộ `stem_internal`), `nginx/nginx.conf` (rate-limit theo vùng cho `/auth`, `/uploads`, `/api`, chặn truy cập tệp nhạy cảm, mẫu HTTPS TLS 1.2/1.3), `deploy.sh`, `DEPLOY.md`, `.gitignore`.
     - *Tạo mới:* `scripts/harden_vps.sh` (tự động bật UFW, Fail2ban cho SSH & Nginx, khóa SSH/Kernel sysctl, đặt quyền `0600`/`0700` và lập lịch cron sao lưu mã hóa hằng ngày).
  6. **Kiểm thử Bảo mật Tự động End-to-End:**
     - *Tạo mới:* `backend/tests/test_vps_upload_security.py` gồm 10 bài test chuyên sâu kiểm chứng toàn bộ các lớp bảo vệ (đạt **223/223** test toàn hệ thống).

#### 11. Ngày 13/12/2026 (19:33 – 20:06) — Tối ưu Điểm danh Đám đông 10–20 học sinh cùng lúc (`[crowd-20]`), FaceVoter & Chống giả mạo Hồng ngoại *(Cập nhật mới nhất)*
- **Vấn đề & Nâng cấp:**
  - **Nhận diện đám đông 10–20 học sinh qua cổng cùng lúc (`[crowd-20]`):**
    - Nâng độ phân giải xử lý lên **Full HD `1920px`** (`FRAME_MAX_WIDTH = 1920`, hỗ trợ biến môi trường `STEM_FRAME_MAX_WIDTH=2560` cho camera 4K + GPU) và giảm `RECOG_MIN_FACE_PX` từ `64` xuống `48px` để bắt rõ khuôn mặt học sinh đi hàng sau.
    - Nâng giới hạn theo dõi đa đối tượng `MOT_MAX_TRACKS` từ `8` lên **`25` người cùng lúc**.
    - Bật cơ chế **`SKIP_RECOG_FOR_DONE_TRACKS = True`** (`SKIP_RECOG_IOU_THRESHOLD = 0.45`): tự động bỏ qua chạy SFace (~15–20ms/mặt) và Liveness/Vote đối với những track học sinh đã điểm danh xong, giải phóng toàn bộ CPU cho các học sinh đi phía sau.
  - **Bỏ phiếu đa khung hình bám vị trí động (`FaceVoter`):**
    - Người chưa kịp gán track không còn bị chia cắt theo ô lưới cố định `80px` mà được nối động theo tâm khuôn mặt đang di chuyển (`<= 0.6s`, lệch tâm `<= 1.5` bề rộng mặt), kết hợp ngưỡng chính xác cao (`SFACE_COSINE_THRESHOLD = 0.50`, `FACE_TOP2_MARGIN = 0.15`, `FACE_VOTE_MIN_HITS = 5`, `FACE_VOTE_MIN_RATIO = 0.90`, `FACE_VOTE_MIN_MEAN = 0.58`, `FACE_VOTE_MIN_SPAN_S = 0.8s`).
  - **Chống giả mạo đa khung & hỗ trợ Camera Hồng ngoại ban đêm + Khung giờ đồng phục:**
    - Phát hiện mép giấy/viền ảnh thẻ (`PAPER_BLOCK_RATIO = 0.50`, `PAPER_SPOOF_RATIO = 0.60`), tự động chuyển ngưỡng MiniFASNet khi camera bật hồng ngoại ban đêm (`IR_SAT_MAX = 16.0`, `LIVE_PASS_MEAN_IR = 0.30`, `SPOOF_MAX_MEAN_IR = 0.10`), và phân tách quy định đồng phục buổi chiều (`UNIFORM_AFTERNOON_START_HOUR = 12`) / buổi tối nội trú (`UNIFORM_EVENING_START_HOUR = 18`).
- **Tệp đã thêm / sửa:**
  - `edge/face_voter.py` *(thêm mới)*, `edge/config.py`, `edge/face_engine.py`, `edge/main.py`.

---

### Giai đoạn 6: Tổng kiểm toán Website, Trang phục 54 Dân tộc, Tăng tốc RTX 2050, Lên sóng Cloud VPS & Nhận diện Tầm xa 2K (14/12 – 18/12/2026 — Mới nhất)

#### 12. Đêm 13/12 – Ngày 14/12/2026 — Tổng kiểm toán Website (`/teamwork`), Tối ưu Hiệu năng UI & Mô phỏng 20 Học sinh qua cổng
- **Vấn đề & Nâng cấp:**
  - **Tổng kiểm toán & tối ưu tốc độ tải trang:** Rà soát toàn diện Frontend/Backend; cấu hình tách gói `vendor-react`, `vendor-icons`, `vendor-qr` trong `frontend-web/vite.config.js`, tự động đồng bộ bundle sau build bằng `frontend-web/scripts/postbuild.mjs` và bổ sung script giữ dịch vụ luôn sống `giu_he_thong_chay.ps1`.
  - **Nâng cấp trải nghiệm giao diện toàn trang:** Cải tiến độ mượt, bố cục và phản hồi trạng thái trên `App.jsx`, `Navbar.jsx`, `SchoolFeed.jsx`, `HonorBoard.jsx`, `ClassHub.jsx`, `StudentQRCard.jsx`, `FlameStreakBadge.jsx`, `ParentChildTimeline.jsx`, `useAuth.js`.
  - **Mô phỏng 20 học sinh cùng đi qua cổng camera & Kiểm thử nghiệm thu:** Tạo mới kịch bản mô phỏng đám đông `scripts/simulate_crowd_gate.py` (xuất kết quả `scripts/simulate_crowd_gate_last_run.json`) và bộ test nghiệm thu `backend/tests/test_website_audit_acceptance.py`, `backend/tests/test_backend_streaming_regressions.py`.

#### 13. Ngày 15/12 – Sáng 16/12/2026 — Nhận diện Trang phục 54 Dân tộc, Tăng tốc GPU NVIDIA RTX 2050 & Hồ sơ Phụ lục KHKT
- **Vấn đề & Nâng cấp:**
  - **Nhận diện trang phục truyền thống 54 dân tộc Việt Nam:** Mở rộng tập dữ liệu `backend/data/uniform_dataset_54/`, nâng cấp bộ huấn luyện `edge/uniform/uniform_trainer.py --mode 54`, `edge/uniform/uniform_color_analyzer.py` và `edge/uniform_checker.py` để nhận diện chính xác trang phục học sinh trường dân tộc nội trú.
  - **Đo FPS thực tế & Tăng tốc phần cứng trên GPU rời RTX 2050:** Bổ sung `GPU_DEVICE_ID = int(os.environ.get("STEM_GPU_DEVICE_ID", "1"))` trong `edge/config.py` và `edge/face_engine.py` để ưu tiên card rời NVIDIA qua DirectML/CUDA (tự fallback về `0` nếu máy chỉ có 1 GPU), giảm thời gian suy luận SFace xuống chỉ còn `~3–4ms/mặt` và khắc phục triệt để lỗi học sinh đi qua cổng buổi sáng chưa kịp nhận diện.
  - **Hoàn thiện biểu mẫu Phụ lục KHKT:** Tổng hợp mục tiêu dự án và lập bảng kê khai chi tiết các hạng mục kỹ thuật phức tạp có sự hỗ trợ của AI vào `docs/Phu_luc_IV_KHKT_2026_2027_Diem_danh_STEM.docx` và `docs/Phu_luc_VI_KHKT_2026_2027_Diem_danh_STEM.docx`.

#### 14. Chiều 16/12/2026 — Triển khai chính thức lên Máy chủ Cloud VPS (`221.132.16.179`), Tên miền `edusams.pro.vn` & Vệ sinh Bí mật Git
- **Vấn đề & Nâng cấp:**
  - **Vận hành chính thức trên Cloud VPS bằng Docker Compose:** Đưa toàn bộ cụm `stem_postgres`, `stem_redis`, `stem_backend`, `nginx` lên máy chủ VPS `221.132.16.179`, trỏ tên miền `edusams.pro.vn` về VPS và tạo script `scripts/tat_cloudflared_laptop.ps1` để tắt tunnel cũ trên máy cá nhân.
  - **Đồng bộ CSDL & Kho ảnh học sinh + Sửa lỗi trình duyệt Chrome/Edge:** Đóng gói và đồng bộ toàn bộ `stem_platform.db` cùng thư mục ảnh khuôn mặt `backend/uploads/` từ máy local lên VPS; xử lý lỗi CORS, hiển thị giao diện trên Google Chrome & Microsoft Edge, kiểm thử bảo mật trực tiếp trên VPS và tinh chỉnh `nginx/nginx.conf`.
  - **Tách phụ thuộc `edge/` cho Backend Cloud & Khóa lộ mật khẩu RTSP trên Git:** Chuyển `validate_safe_camera_url` vào `backend/app/services/camera_service.py` và xử lý ngoại lệ `ModuleNotFoundError` trả HTTP `503` rõ ràng trong `backend/app/routers/cameras.py` khi Backend chạy trên Cloud VPS không nối trực tiếp LAN với camera; gỡ toàn bộ `camera.conf`, `cameras.json`, `go2rtc.yaml` chứa mật khẩu camera khỏi Git và chặn trong `.gitignore`.

#### 15. Tối 16/12/2026 — Tự cập nhật Thông tin Cá nhân (SĐT, Gmail), Nội quy PTDTNT THPT Tỉnh & Điểm danh Tầm xa 2K `[v6.3 Long-Range]`
- **Vấn đề & Nâng cấp:**
  - **Tính năng Người dùng tự cập nhật SĐT, Gmail & Họ tên:**
    - *Backend:* Bổ sung `UpdateMyProfileRequest`, hàm chuẩn hóa SĐT Việt Nam (`_normalize_phone_input`) & Email (`_normalize_email_input`), và endpoint `PUT /api/v1/auth/me` hỗ trợ mọi vai trò (Admin, Giáo viên, Học sinh, Phụ huynh) tại `backend/app/routers/auth.py`, cập nhật `backend/app/database.py` và tạo mới bộ test `backend/tests/test_profile_update.py`.
    - *Frontend:* Tạo mới hộp thoại `frontend-web/src/features/auth/EditProfileModal.jsx`, tích hợp nút mở từ thanh điều hướng `Navbar.jsx`, `App.jsx`, `authService.js` và giao diện `frontend-web/app/index.html`.
  - **Nội quy Trường PTDTNT THPT Tỉnh & Cải tiến Trợ lý AI:** Tổng hợp nội quy riêng cho Trường PTDTNT THPT Tỉnh; bổ sung biến `GEMINI_MODEL` vào `docker-compose.yml`; cải tiến `backend/app/services/assistant_service.py` hướng dẫn BGH bấm biểu tượng bánh răng (`⚙`) nhập nội quy khi trường chưa cấu hình và phân biệt rõ lỗi kết nối AI tạm thời.
  - **Khắc phục lỗi Trạm Camera từ xa báo `HTTP 404` trên VPS & Nâng cấp Điểm danh Tầm xa 4–6m (`[v6.3 Long-Range]` / `2K 3MP`):**
    - Đồng bộ lại định danh trạm camera (`#1221` / `#1222`) và `secret_key` giữa trạm Edge tại trường với máy chủ Cloud VPS.
    - Nâng độ phân giải khung hình lên **2K gốc `2304x1296`** (`FRAME_MAX_WIDTH = 2304` giúp mặt ở xa lớn thêm +20%), hạ ngưỡng nhận diện mặt xa xuống `MIN_FACE_SIZE = 24px`, `RECOG_MIN_FACE_PX = 26px`, `LIVE_MIN_FACE_PX = 26px`, `RECOG_MIN_DET_SCORE = 0.62`, `RECOG_MIN_SHARPNESS = 16.0`, `SFACE_COSINE_THRESHOLD = 0.46`, `FACE_VOTE_MIN_HITS = 3`, `LIVE_MIN_FRAMES = 3`, `FACE_VOTE_MIN_SPAN_S = 0.35s` tại `edge/config.py`; hạ sàn độ nét Laplacian xuống `12.0` tại `edge/face_engine.py`; loại bỏ các khung mặt còn quá xa (`status == "uncertain"` chưa chạy SFace) khỏi mẫu số `FaceVoter` tại `edge/main.py`.

#### 16. Tối 17/12/2026 — Xử lý Đổi IP LAN / Lệch Secret Key Trạm `#1222` & Che Mật khẩu RTSP trên Log Console
- **Vấn đề & Nâng cấp:**
  - Chẩn đoán và hướng dẫn đồng bộ lại địa chỉ IP LAN của camera cùng `secret_key` khi Trạm `#1222` báo mất kết nối `192.168.137.19` và bị máy chủ từ chối `HTTP 404`.
  - Chỉnh sửa `edge/main.py` bọc hàm `_mask_url(cam_source)` cho toàn bộ thông báo khởi chạy và cảnh báo kết nối lại camera, đảm bảo **không hiển thị mật khẩu tài khoản RTSP** dạng rõ trên cửa sổ terminal khi vận hành hoặc trình chiếu.

---

## 3. Chi Tiết Các Phần Code Tiêu Biểu Đã Thêm & Chỉnh Sửa

### 3.1. Mã hóa AES-256-GCM dữ liệu nhạy cảm trên đĩa VPS — `backend/app/core/crypto.py` *(Thêm mới)*
```python
MAGIC_HEADER = b"STEMENC1"
NONCE_SIZE = 12

def _derive_aes256_key() -> bytes:
    raw_secret = (DATA_ENCRYPTION_KEY or JWT_SECRET or "").encode("utf-8")
    hkdf = HKDF(algorithm=hashes.SHA256(), length=32, salt=_HKDF_SALT, info=_HKDF_INFO)
    return hkdf.derive(raw_secret)

def encrypt_bytes(plaintext: bytes, aad: bytes = b"") -> bytes:
    key = _derive_aes256_key()
    nonce = os.urandom(NONCE_SIZE)
    ct = AESGCM(key).encrypt(nonce, bytes(plaintext), aad or None)
    return MAGIC_HEADER + nonce + ct

def decrypt_bytes(payload: bytes, aad: bytes = b"") -> bytes:
    if not is_encrypted_bytes(payload):
        return bytes(payload)  # Tương thích ngược với tệp cũ chưa mã hóa
    nonce = payload[len(MAGIC_HEADER):len(MAGIC_HEADER) + NONCE_SIZE]
    ct = payload[len(MAGIC_HEADER) + NONCE_SIZE:]
    return AESGCM(_derive_aes256_key()).decrypt(nonce, ct, aad or None)
```

### 3.2. Tẩy sạch siêu dữ liệu EXIF GPS & Chống Decompression Bomb — `backend/app/core/security.py` *(Nâng cấp)*
```python
def sanitize_image_bytes(raw_bytes: bytes, ext: str) -> tuple[bytes, str]:
    with Image.open(io.BytesIO(raw_bytes)) as img:
        fmt = (img.format or "").upper()
        if fmt not in ("JPEG", "PNG", "WEBP"):
            raise ValueError("Định dạng ảnh không hợp lệ (chỉ nhận JPEG, PNG, WEBP).")
        w, h = img.size
        if w <= 0 or h <= 0 or (w * h) > MAX_IMAGE_PIXELS:
            raise ValueError("Kích thước điểm ảnh vượt ngưỡng an toàn (25MP).")

        # Xoay đúng chiều ảnh điện thoại rồi ghi lại pixel thuần túy (xóa 100% EXIF GPS & polyglot)
        transposed = ImageOps.exif_transpose(img)
        clean_buf = io.BytesIO()
        if fmt == "JPEG":
            rgb = transposed.convert("RGB") if transposed.mode not in ("RGB", "L") else transposed
            rgb.save(clean_buf, format="JPEG", quality=92, optimize=True)
            return clean_buf.getvalue(), "jpg"
```

### 3.3. Phục vụ tệp `/uploads` theo cơ chế Default-Deny + Sandbox CSP + Giải mã trên RAM — `backend/app/main.py` *(Chỉnh sửa)*
```python
@app.get("/uploads/{file_path:path}")
async def serve_upload_file(file_path: str, request: Request):
    upload_root = UPLOAD_DIR.resolve()
    target = (upload_root / file_path).resolve()
    if not target.is_relative_to(upload_root) or not target.is_file():
        raise HTTPException(404, "Không tìm thấy tệp.")

    norm_rel = target.relative_to(upload_root).as_posix()
    authorize_upload(norm_rel, request)  # Default-Deny & kiểm tra cô lập school_id

    sec_headers = {
        "Content-Security-Policy": "default-src 'none'; sandbox",
        "X-Content-Type-Options": "nosniff",
        "Cross-Origin-Resource-Policy": "same-origin",
    }
    if is_idcard or is_encrypted_bytes(head):
        plain_data = decrypt_bytes(target.read_bytes())
        return Response(content=plain_data, media_type=media_type, headers=sec_headers)
```

### 3.4. Chống SSRF dò quét Cloud VPS Metadata & Cổng nội bộ — `edge/net_discovery.py` *(Nâng cấp)*
```python
def validate_safe_camera_url(stream_url: str) -> None:
    if scheme not in ("rtsp", "rtsps", "http", "https"):
        raise ValueError(f"Giao thức '{scheme}://' bị chặn vì lý do an ninh.")
    if host_clean in _FORBIDDEN_CAMERA_HOSTS or host_clean.endswith(".internal"):
        raise ValueError("Địa chỉ đích bị chặn bởi chính sách bảo mật chống SSRF trên VPS.")
    if port in _FORBIDDEN_CAMERA_PORTS:  # Chặn SSH 22, Postgres 5432, Redis 6379...
        raise ValueError(f"Cổng {port} thuộc dịch vụ hệ thống bảo mật trên VPS.")
```

### 3.5. Xóa tận gốc dữ liệu sinh trắc học trên cả CSDL & Ổ đĩa — `backend/app/routers/compliance.py` *(Chỉnh sửa)*
```python
# 1. Xóa mẫu khuôn mặt đa góc & vector đặc trưng trong CSDL
conn.execute("DELETE FROM student_face_samples WHERE student_id=? AND school_id=?", (student_id, school_id))
conn.execute("UPDATE students SET face_embedding_blob=NULL, face_photo_url=NULL, face_approved='REVOKED' WHERE id=?", (student_id,))

# 2. Xóa vật lý thư mục và tệp ảnh khuôn mặt trên ổ cứng VPS & trạm Edge
scoped_dir = (faces_root / str(school_id) / clean_code).resolve()
if scoped_dir.is_relative_to(faces_root) and scoped_dir.is_dir():
    shutil.rmtree(scoped_dir, ignore_errors=True)
```

### 3.6. Sửa lỗi lưu Refresh Token xoay vòng trên Frontend — `frontend-web/src/services/api.js` *(Chỉnh sửa)*
```javascript
if (refreshRes.ok && refreshData?.access_token) {
  localStorage.setItem('stem_auth_token', refreshData.access_token);
  if (refreshData.refresh_token) {
    localStorage.setItem('stem_refresh_token', refreshData.refresh_token);
  }
  onRefreshed(refreshData.access_token);
}
```

### 3.7. Tối ưu Đám đông 20 Học sinh (`[crowd-20]`): Bỏ qua SFace/Liveness cho Track đã điểm danh & FaceVoter bám vị trí động — `edge/face_engine.py`, `edge/main.py`, `edge/face_voter.py` *(Mới nhất 20:06 13/12/2026)*
```python
# edge/main.py — Thu thập danh sách khuôn mặt thuộc các track đã điểm danh xong (còn thấy <= 0.8s)
if SKIP_RECOG_FOR_DONE_TRACKS and mot_enabled and mot_tracker is not None:
    done_skip_faces = [
        {"location": trk.face_location, "student_id": trk.student_id, "name": trk.name}
        for trk in mot_tracker.tracks.values()
        if trk.attendance_done and trk.student_id and trk.face_location and (now - trk.last_seen) <= 0.8
    ] or None

# edge/face_engine.py — Bỏ qua SFace (~15-20ms/mặt) nếu khớp IoU >= SKIP_RECOG_IOU_THRESHOLD (0.45)
if skip_faces:
    for sf in skip_faces:
        if _face_loc_iou(cur_loc, sf["location"]) >= float(SKIP_RECOG_IOU_THRESHOLD):
            results.append({
                "student_id": sf["student_id"], "name": sf["name"],
                "location": cur_loc, "confidence": 0.99, "status": "ok", "skipped_done": True,
            })
            continue
```

### 3.8. API & Giao diện Người dùng tự cập nhật SĐT, Gmail, Họ tên — `backend/app/routers/auth.py` & `frontend-web/src/features/auth/EditProfileModal.jsx` *(Thêm mới ngày 16/12/2026)*
```python
class UpdateMyProfileRequest(BaseModel):
    phone: Optional[str] = None
    email: Optional[str] = None
    full_name: Optional[str] = None

@router.put("/me")
async def update_my_profile(req: UpdateMyProfileRequest, current: dict = Depends(get_current_user)):
    """Người dùng tự cập nhật thông tin cá nhân (SĐT, Gmail/Email, Họ tên) của chính mình."""
    phone_val = _normalize_phone_input(req.phone)   # Chuẩn hóa +84 / 0xxxxxxxxx
    email_val = _normalize_email_input(req.email)   # Kiểm tra định dạng email & trùng lặp
```

### 3.9. Nhận diện Tầm xa 4–6m trên Luồng 2K (`2304px`) & Che mật khẩu RTSP trên Log — `edge/config.py` & `edge/main.py` *(Nâng cấp 16/12 – 17/12/2026)*
```python
# edge/config.py — Giữ nguyên độ phân giải gốc 2K (2304x1296) + tăng tốc GPU rời RTX 2050
MIN_FACE_SIZE          = 24
RECOG_MIN_FACE_PX      = 26
RECOG_MIN_DET_SCORE    = 0.62
SFACE_COSINE_THRESHOLD = 0.46
FACE_VOTE_MIN_HITS     = 3
FACE_VOTE_MIN_SPAN_S   = 0.35
FRAME_MAX_WIDTH        = int(os.environ.get("STEM_FRAME_MAX_WIDTH", "2304"))
GPU_DEVICE_ID          = int(os.environ.get("STEM_GPU_DEVICE_ID", "1"))

# edge/main.py — Không đưa khung mặt còn quá xa (chưa chạy SFace) vào mẫu số FaceVoter & ẩn mật khẩu RTSP
if fr.get("status") == "uncertain" and not fr.get("confidence"):
    continue
print(f"[CAMERA] Khoi chay ThreadedCamera doc lap -> {_mask_url(cam_source)} (max {cam_w}x{cam_h})")
```
