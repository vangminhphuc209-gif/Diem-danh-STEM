#!/usr/bin/env bash
# =============================================================================
#  EDUSAMS / ĐIỂM DANH STEM — KỊCH BẢN GIA CỐ BẢO MẬT MÁY CHỦ VPS (Ubuntu/Debian)
#  Bảo vệ dữ liệu người dùng, chống tấn công Brute-force, DDoS, rò rỉ tệp & tự động
#  sao lưu mã hóa AES-256-GCM hàng ngày.
#
#  Cách chạy trên VPS:
#    chmod +x scripts/harden_vps.sh
#    sudo ./scripts/harden_vps.sh
# =============================================================================
set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
    echo "❌ Vui lòng chạy kịch bản này với quyền sudo: sudo ./scripts/harden_vps.sh"
    exit 1
fi

APP_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SSH_PORT="${SSH_PORT:-22}"

echo "============================================================"
echo "🛡️  ĐANG GIA CỐ BẢO MẬT TOÀN DIỆN CHO MÁY CHỦ VPS EDUSAMS..."
echo "📂 Thư mục ứng dụng: ${APP_ROOT}"
echo "============================================================"

# 1. Cập nhật bản vá bảo mật hệ điều hành & cài công cụ phòng thủ
echo "📦 [1/6] Cài đặt gói bảo mật (UFW, Fail2ban, Unattended-Upgrades, OpenSSL)..."
export DEBIAN_FRONTEND=noninteractive
apt-get update -y
apt-get install -y --no-install-recommends \
    ufw \
    fail2ban \
    unattended-upgrades \
    apt-listchanges \
    openssl \
    ca-certificates \
    curl

# Kích hoạt tự động cập nhật bản vá bảo mật ngầm của Ubuntu/Debian
dpkg-reconfigure -f noninteractive unattended-upgrades || true

# 2. Tinh chỉnh Kernel Sysctl chống SYN Flood, IP Spoofing & ICMP Redirect
echo "⚙️  [2/6] Gia cố tham số mạng Kernel (sysctl)..."
cat >/etc/sysctl.d/99-edusams-security.conf <<'EOF'
# Chống tấn công SYN Flood
net.ipv4.tcp_syncookies = 1
net.ipv4.tcp_max_syn_backlog = 2048
net.ipv4.tcp_synack_retries = 2

# Chống giả mạo địa chỉ IP (IP Spoofing)
net.ipv4.conf.all.rp_filter = 1
net.ipv4.conf.default.rp_filter = 1

# Chặn ICMP Redirects & Source Routing (chống Man-in-the-Middle)
net.ipv4.conf.all.accept_redirects = 0
net.ipv4.conf.default.accept_redirects = 0
net.ipv4.conf.all.secure_redirects = 0
net.ipv4.conf.all.send_redirects = 0
net.ipv4.conf.all.accept_source_route = 0
net.ipv6.conf.all.accept_redirects = 0
net.ipv6.conf.all.accept_source_route = 0

# Không lộ con trỏ kernel và core dump của tiến trình nhạy cảm
kernel.kptr_restrict = 2
kernel.dmesg_restrict = 1
fs.suid_dumpable = 0
EOF
sysctl --system >/dev/null || true

# 3. Cấu hình Tường lửa UFW (Mặc định chặn mọi cổng vào, giới hạn tốc độ SSH)
echo "🔥 [3/6] Kích hoạt tường lửa UFW (Default Deny Incoming + Rate-limit SSH)..."
ufw default deny incoming
ufw default allow outgoing
ufw limit "${SSH_PORT}/tcp" comment 'SSH with brute-force rate limit'
ufw allow 80/tcp comment 'HTTP Web / ACME SSL'
ufw allow 443/tcp comment 'HTTPS TLS Encrypted Web'
ufw --force enable

# 4. Gia cố dịch vụ SSH an toàn (không làm mất kết nối admin hiện tại)
echo "🔐 [4/6] Gia cố cấu hình SSHD..."
mkdir -p /etc/ssh/sshd_config.d
HAS_SSH_KEYS="false"
if grep -qs "ssh-" /root/.ssh/authorized_keys /home/*/.ssh/authorized_keys 2>/dev/null; then
    HAS_SSH_KEYS="true"
fi

cat >/etc/ssh/sshd_config.d/99-edusams-hardening.conf <<EOF
PermitEmptyPasswords no
MaxAuthTries 4
LoginGraceTime 30
X11Forwarding no
AllowAgentForwarding no
ClientAliveInterval 300
ClientAliveCountMax 2
EOF

if [[ "${HAS_SSH_KEYS}" == "true" ]]; then
    echo "   -> Phát hiện SSH Key hợp lệ: Tắt đăng nhập root bằng mật khẩu (prohibit-password)."
    echo "PermitRootLogin prohibit-password" >>/etc/ssh/sshd_config.d/99-edusams-hardening.conf
else
    echo "   -> ⚠️ Chưa phát hiện SSH Key trong authorized_keys: Giữ đăng nhập mật khẩu để tránh khóa máy, khuyến nghị thêm SSH Key sớm!"
fi
sshd -t && systemctl reload ssh 2>/dev/null || systemctl reload sshd 2>/dev/null || true

# 5. Cấu hình Fail2ban tự động khóa IP dò mật khẩu SSH & Web API
echo "🚫 [5/6] Cấu hình Fail2ban bảo vệ SSH và Nginx/FastAPI..."
mkdir -p /etc/fail2ban/jail.d /etc/fail2ban/filter.d

cat >/etc/fail2ban/filter.d/edusams-auth.conf <<'EOF'
[Definition]
failregex = ^<HOST> - .* "(POST|GET) /api/v1/(auth/(login|qr-login|verify/submit-otp)|platform/login).*" (401|403|429) .*$
ignoreregex =
EOF

cat >/etc/fail2ban/jail.d/edusams.local <<EOF
[DEFAULT]
bantime  = 1h
findtime = 10m
maxretry = 6

[sshd]
enabled  = true
port     = ${SSH_PORT}
maxretry = 4
bantime  = 2h

[edusams-auth]
enabled  = true
port     = http,https
filter   = edusams-auth
logpath  = /var/log/nginx/access.log
maxretry = 10
findtime = 5m
bantime  = 1h
action   = %(action_)s
EOF

systemctl enable fail2ban
systemctl restart fail2ban || true

# 6. Khóa chặt phân quyền tệp dữ liệu nhạy cảm & Thiết lập Cron Backup mã hóa hàng ngày
echo "🗄️  [6/6] Khóa phân quyền thư mục dữ liệu (0700/0600) & đặt lịch sao lưu mã hóa..."
mkdir -p "${APP_ROOT}/backend/data" \
         "${APP_ROOT}/backend/data/backups" \
         "${APP_ROOT}/backend/uploads" \
         "${APP_ROOT}/nginx/ssl"

chmod 700 "${APP_ROOT}/backend/data" \
          "${APP_ROOT}/backend/data/backups" \
          "${APP_ROOT}/backend/uploads" \
          "${APP_ROOT}/nginx/ssl"

for env_candidate in "${APP_ROOT}/.env" "${APP_ROOT}/backend/.env"; do
    if [[ -f "${env_candidate}" ]]; then
        chmod 600 "${env_candidate}"
        echo "   -> Đã khóa quyền 0600 cho ${env_candidate}"
    fi
done

# Tạo cron tự động tạo bản sao lưu nóng mã hóa AES-256-GCM mỗi 02:30 sáng
cat >/etc/cron.d/edusams-encrypted-backup <<EOF
SHELL=/bin/bash
PATH=/usr/local/sbin:/usr/local/bin:/sbin:/bin:/usr/sbin:/usr/bin
30 2 * * * root cd "${APP_ROOT}" && (docker exec stem_backend python -c "from app.services.backup_service import DatabaseBackupService; DatabaseBackupService.create_hot_backup(compress=True, encrypt=True)" >/dev/null 2>&1 || "${APP_ROOT}/backend/venv/bin/python" -c "from app.services.backup_service import DatabaseBackupService; DatabaseBackupService.create_hot_backup(compress=True, encrypt=True)" >/dev/null 2>&1)
EOF
chmod 644 /etc/cron.d/edusams-encrypted-backup

echo ""
echo "============================================================"
echo "✅ GIA CỐ BẢO MẬT MÁY CHỦ VPS HOÀN TẤT!"
echo "   - Tường lửa UFW      : Đang bật (chỉ mở 80, 443, SSH giới hạn tốc độ)"
echo "   - Fail2ban           : Đang bảo vệ SSH & API Đăng nhập"
echo "   - Quyền thư mục      : 0700 cho data/uploads/backups, 0600 cho .env"
echo "   - Sao lưu tự động    : 02:30 sáng hàng ngày (mã hóa AES-256-GCM)"
echo "============================================================"
