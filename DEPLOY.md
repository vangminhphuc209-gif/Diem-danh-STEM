# 🚀 Hướng Dẫn Triển Khai Production (VPS Cloud & Domain)

Tài liệu này hướng dẫn chi tiết cách đưa hệ thống **Điểm Danh STEM** lên **VPS Cloud** (Ubuntu 22.04 / Debian 12) với tên miền thật và chứng chỉ SSL HTTPS miễn phí.

---

## 1. Yêu Cầu Hạ Tầng & Chuẩn Bị

### Cấu hình VPS khuyến nghị
- **OS**: Ubuntu 22.04 LTS hoặc 24.04 LTS
- **CPU**: 2 Cores
- **RAM**: 4GB (cho trường 1.000 - 3.000 học sinh)
- **Ổ cứng**: 40GB SSD
- **Port mở trên Firewall / Cloud Security Group**: `80` (HTTP), `443` (HTTPS), `22` (SSH)

### Trỏ Tên Miền (DNS Records)
Vào trang quản lý tên miền (Cloudflare, Tenten, Matbao, PA Vietnam...):
- `A` record: `@` → `IP_VPS_CỦA_BẠN`
- `A` record: `www` → `IP_VPS_CỦA_BẠN`
- `A` record: `api` (tùy chọn, nếu muốn subdomain riêng) → `IP_VPS_CỦA_BẠN`

---

## 2. Cài Đặt Môi Trường Trên VPS

```bash
# Cập nhật hệ thống
sudo apt update && sudo apt upgrade -y

# Cài đặt Python 3, Nginx, Git, Certbot
sudo apt install -y python3 python3-venv python3-pip nginx git certbot python3-certbot-nginx

# Tạo thư mục chạy ứng dụng
sudo mkdir -p /var/www/stemapp
sudo chown -R $USER:$USER /var/www/stemapp
```

---

## 3. Đưa Source Code Lên VPS

```bash
# Clone source code
cd /var/www/stemapp
git clone <URL_REPO_CUA_BAN> .

# Setup Backend venv
cd /var/www/stemapp/backend
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

# Cấu hình biến môi trường production
cp .env.example .env
nano .env
```

### Nội dung file `.env` chuẩn Production (Bảo mật nâng cao):
```ini
# Sinh 2 khóa mật mã 256-bit ĐỘC LẬP cho phiên đăng nhập và mã hóa tệp trên đĩa:
#   openssl rand -hex 32
JWT_SECRET=<CHUOI_NGAU_NHIEN_64_KY_TU_HEX_1>
DATA_ENCRYPTION_KEY=<CHUOI_NGAU_NHIEN_64_KY_TU_HEX_2>
ENCRYPT_BACKUPS=true

DEBUG=false
JWT_EXPIRE_HOURS=1
JWT_REFRESH_EXPIRE_DAYS=14

# Giới hạn dung lượng tải lên an toàn chống tràn RAM (MB)
MAX_UPLOAD_MB=10
MAX_REQUEST_BODY_MB=25
MAX_RULES_FILE_MB=50

# Tắt hoàn toàn dev mode khi chạy thật trên VPS
OTP_DEV_MODE=false
ZALO_OA_TOKEN=your_zalo_token_here
FCM_SERVER_KEY=your_fcm_key_here

# Chỉ cho phép chính xác tên miền HTTPS của trường/hệ thống
CORS_ORIGINS=https://stemapp.vn,https://www.stemapp.vn
```

Khóa chặt quyền đọc file `.env` và thư mục dữ liệu người dùng ngay sau khi tạo:
```bash
chmod 600 /var/www/stemapp/backend/.env
mkdir -p /var/www/stemapp/backend/data/backups /var/www/stemapp/backend/uploads
chmod 700 /var/www/stemapp/backend/data /var/www/stemapp/backend/data/backups /var/www/stemapp/backend/uploads
```

---

## 4. Cấu Hình Systemd Service (Chạy Backend ngầm tự khởi động)

Tạo file dịch vụ systemd:
```bash
sudo nano /etc/systemd/system/stem-backend.service
```

Dán nội dung sau:
```ini
[Unit]
Description=STEM Diem Danh FastAPI Backend
After=network.target

[Service]
User=www-data
Group=www-data
WorkingDirectory=/var/www/stemapp/backend
EnvironmentFile=/var/www/stemapp/backend/.env
ExecStart=/var/www/stemapp/backend/venv/bin/gunicorn app.main:app \
          --workers 4 \
          --worker-class uvicorn.workers.UvicornWorker \
          --bind 127.0.0.1:8000 \
          --access-logfile /var/log/stem_access.log \
          --error-logfile /var/log/stem_error.log

Restart=always
RestartSec=3

# Gia cố cô lập tiến trình Systemd trên VPS
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
UMask=0077
ReadWritePaths=/var/www/stemapp/backend/data /var/www/stemapp/backend/uploads /var/log

[Install]
WantedBy=multi-user.target
```

Phân quyền và kích hoạt service:
```bash
sudo chown -R www-data:www-data /var/www/stemapp
sudo systemctl daemon-reload
sudo systemctl enable stem-backend
sudo systemctl start stem-backend
sudo systemctl status stem-backend
```

---

## 5. Cấu Hình Nginx Reverse Proxy (Frontend + Backend + WebSocket)

Tạo cấu hình Nginx:
```bash
sudo nano /etc/nginx/sites-available/stemapp.vn
```

Dán nội dung sau (thay `stemapp.vn` bằng tên miền thật của bạn):
```nginx
server {
    listen 80;
    server_name stemapp.vn www.stemapp.vn;

    # 1. Frontend Static Files (HTML, JS, CSS)
    root /var/www/stemapp/frontend-web;
    index index.html;

    location / {
        try_files $uri $uri/ /index.html;
    }

    # 2. REST API Reverse Proxy
    location /api/ {
        proxy_pass http://127.0.0.1:8000/api/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # 3. Swagger API Docs & Health Check
    location ~ ^/(docs|redoc|openapi.json|health) {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    # 4. WebSocket Real-time Alerts
    location /ws/ {
        proxy_pass http://127.0.0.1:8000/ws/;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "Upgrade";
        proxy_set_header Host $host;
        proxy_read_timeout 86400s;
        proxy_send_timeout 86400s;
    }

    # 5. Uploaded Documents & Photos
    location /uploads/ {
        proxy_pass http://127.0.0.1:8000/uploads/;
        client_max_body_size 10M;
    }
}
```

Kích hoạt site và kiểm tra:
```bash
sudo ln -s /etc/nginx/sites-available/stemapp.vn /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

---

## 6. Cài Đặt Chứng Chỉ SSL Miễn Phí (HTTPS)

```bash
sudo certbot --nginx -d stemapp.vn -d www.stemapp.vn
```
Certbot sẽ tự động cấu hình redirect từ HTTP sang HTTPS và tạo chứng chỉ Let's Encrypt tự động gia hạn sau mỗi 90 ngày.

---

## 7. Gia Cố Bảo Mật Máy Chủ VPS Một Chạm (`scripts/harden_vps.sh`)

Sau khi đưa mã nguồn lên VPS, chạy kịch bản gia cố bảo mật tự động để kích hoạt tường lửa **UFW** (chặn toàn bộ cổng trái phép, giới hạn tốc độ chống dò mật khẩu SSH), **Fail2ban** (tự động khóa IP tấn công Brute-force vào SSH và API đăng nhập), chống **SYN Flood / IP Spoofing** ở tầng Kernel và đặt lịch **sao lưu nóng mã hóa AES-256-GCM** lúc 02:30 sáng hằng ngày:

```bash
chmod +x /var/www/stemapp/scripts/harden_vps.sh
sudo /var/www/stemapp/scripts/harden_vps.sh
```

---

## 8. Kiểm Tra An Ninh Sau Khi Triển Khai

1. Mở trình duyệt truy cập: `https://stemapp.vn` (Kiểm tra biểu tượng ổ khóa HTTPS và tự động chuyển hướng từ `http://` sang `https://`).
2. Kiểm tra `/docs` đã tự động ẩn trên môi trường Production (`DEBUG=false` trả về `404 Not Found`).
3. Đăng nhập tài khoản quản trị bằng mật khẩu mạnh đã cấu hình (tối thiểu 8 ký tự gồm chữ và số, không dùng mật khẩu yếu mặc định).
4. Kiểm tra trạng thái tường lửa, Fail2ban và nhật ký hệ thống:
   ```bash
   sudo ufw status verbose
   sudo fail2ban-client status edusams-auth
   sudo journalctl -u stem-backend -f
   ```
