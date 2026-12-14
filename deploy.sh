#!/usr/bin/env bash
# =============================================================================
#  ĐIỂM DANH STEM — 1-CLICK SECURE PRODUCTION DEPLOY SCRIPT (Ubuntu/Debian VPS)
# =============================================================================
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${APP_DIR}"

echo "============================================================"
echo "🚀 ĐANG TRIỂN KHAI AN TOÀN HỆ THỐNG ĐIỂM DANH STEM LÊN VPS..."
echo "============================================================"

# 1. Update system packages & security tools
echo "📦 1/5: Cập nhật gói hệ thống & công cụ bảo mật..."
sudo apt-get update -y
sudo apt-get install -y curl git ufw fail2ban openssl ca-certificates

# 2. Install Docker & Docker Compose if not installed
if ! command -v docker &> /dev/null; then
    echo "🐳 2/5: Đang cài đặt Docker Engine..."
    curl -fsSL https://get.docker.com | sh
    sudo usermod -aG docker "$USER"
fi

if ! docker compose version &> /dev/null; then
    echo "🐳 Cài đặt Docker Compose Plugin..."
    sudo apt-get install -y docker-compose-plugin
fi

# 3. Generate strong cryptographic secrets in .env if missing & lock file permissions
echo "🔐 3/5: Kiểm tra khóa mật mã (.env) & phân quyền thư mục dữ liệu..."
if [[ ! -f "${APP_DIR}/.env" ]]; then
    echo "   -> Tự động sinh khóa ngẫu nhiên 256-bit cho JWT_SECRET, DATA_ENCRYPTION_KEY, DB & Redis..."
    cat >"${APP_DIR}/.env" <<EOF
DEBUG=false
OTP_DEV_MODE=false
ENCRYPT_BACKUPS=true
JWT_SECRET=$(openssl rand -hex 32)
DATA_ENCRYPTION_KEY=$(openssl rand -hex 32)
POSTGRES_DB=stem_platform
POSTGRES_USER=stem_user
POSTGRES_PASSWORD=$(openssl rand -hex 24)
REDIS_PASSWORD=$(openssl rand -hex 24)
CORS_ORIGINS=https://edusams.io.vn,https://www.edusams.io.vn
EOF
fi
chmod 600 "${APP_DIR}/.env"

mkdir -p "${APP_DIR}/backend/data" \
         "${APP_DIR}/backend/data/backups" \
         "${APP_DIR}/backend/uploads" \
         "${APP_DIR}/nginx/ssl"
chmod 700 "${APP_DIR}/backend/data" \
          "${APP_DIR}/backend/data/backups" \
          "${APP_DIR}/backend/uploads" \
          "${APP_DIR}/nginx/ssl"

# Ensure container non-root appuser (UID 10001) owns mounted backend volumes
sudo chown -R 10001:10001 "${APP_DIR}/backend/data" "${APP_DIR}/backend/uploads" || true

# 4. Run VPS Security Hardening (UFW Default-Deny + SSH Rate Limit + Fail2ban + Backup Cron)
echo "🛡️ 4/5: Kích hoạt tường lửa UFW, Fail2ban & gia cố hệ điều hành..."
if [[ -f "${APP_DIR}/scripts/harden_vps.sh" ]]; then
    sudo bash "${APP_DIR}/scripts/harden_vps.sh"
else
    sudo ufw default deny incoming
    sudo ufw default allow outgoing
    sudo ufw limit 22/tcp
    sudo ufw allow 80/tcp
    sudo ufw allow 443/tcp
    sudo ufw --force enable
fi

# 5. Build and Launch Hardened Containers
echo "⚡ 5/5: Khởi động hệ thống Container cô lập với Docker Compose..."
docker compose down || true
docker compose up --build -d

echo ""
echo "============================================================"
echo "🎉 TRIỂN KHAI & GIA CỐ BẢO MẬT VPS HOÀN TẤT!"
echo "🔒 Toàn bộ khóa bí mật được bảo vệ tại ${APP_DIR}/.env (chmod 600)"
echo "⚠️  Khuyến nghị: Trỏ tên miền và cấu hình chứng chỉ SSL HTTPS (Let's Encrypt / Cloudflare)"
echo "   để kích hoạt mã hóa đường truyền TLS 1.3 và quyền truy cập Camera FaceID trên trình duyệt."
echo "============================================================"
