#!/usr/bin/env bash
# =============================================================================
#  ĐIỂM DANH STEM — 1-CLICK ALL-IN-ONE STARTUP SCRIPT
# =============================================================================
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

echo "============================================================"
echo "🎓 ĐANG KHỞI ĐỘNG HỆ THỐNG ĐIỂM DANH STEM..."
echo "============================================================"

# 1. Kiểm tra môi trường Python
if [ ! -d "backend/venv" ]; then
    echo "📦 Đang tạo virtualenv cho backend..."
    python3 -m venv backend/venv
    backend/venv/bin/pip install -r backend/requirements.txt
fi

# 2. Kiểm tra nếu cổng 8000 đang bận thì tắt tiến trình cũ
OLD_PID=$(lsof -ti:8000 2>/dev/null || true)
if [ -n "$OLD_PID" ]; then
    echo "🔄 Đang khởi động lại tiến trình cũ trên cổng 8000 (PID: $OLD_PID)..."
    kill -9 $OLD_PID 2>/dev/null || true
    sleep 1
fi

# 3. Khởi động Backend (Bao gồm luôn cả Frontend Web + WebSocket + API)
echo "⚡ Đang khởi động Máy chủ Điểm Danh STEM (All-in-One)..."
cd backend
venv/bin/python run.py &
BACKEND_PID=$!
cd ..

sleep 2

echo ""
echo "============================================================"
echo "🎉 HỆ THỐNG ĐÃ SẴN SÀNG HOẠT ĐỘNG!"
echo "============================================================"
echo "🏠 Trang Chủ:        http://localhost:8000"
echo "🚀 Dashboard:        http://localhost:8000/app/index.html"
echo "📚 API Docs:         http://localhost:8000/docs"
echo "👑 Master Admin:     admin / 123456"
echo "============================================================"
echo ""
echo "💡 GỢI Ý MỞ RA INTERNET (PUBLIC LINK):"
echo "   Mở một cửa sổ Terminal mới và chạy:"
echo "   cloudflared tunnel --url http://localhost:8000"
echo "============================================================"
echo ""

# Chờ tiến trình
wait $BACKEND_PID
