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

# 2. Kiểm tra và giải phóng cổng nếu đang bận
kill_port() {
    local port=$1
    local pid=$(lsof -ti:$port 2>/dev/null || true)
    if [ -n "$pid" ]; then
        echo "🔄 Đang giải phóng cổng $port (PID: $pid)..."
        kill -9 $pid 2>/dev/null || true
        sleep 1
    fi
}
kill_port 8000
kill_port 5173

# 3. Khởi động Backend API Server (Port 8000)
echo "⚡ [1/2] Đang khởi động Backend FastAPI (Port 8000)..."
cd backend
venv/bin/python run.py &
BACKEND_PID=$!
cd ..

# 4. Khởi động Frontend Web Server (Port 5173)
FRONTEND_PID=""
if command -v npm &> /dev/null && [ -d "frontend-web" ]; then
    echo "⚡ [2/2] Đang khởi động Frontend Web Vite (Port 5173)..."
    cd frontend-web
    if [ ! -d "node_modules" ]; then
        echo "📦 Đang cài đặt thư viện frontend..."
        npm install
    fi
    npm run dev -- --host 0.0.0.0 &
    FRONTEND_PID=$!
    cd ..
fi

# Dọn dẹp tiến trình khi bấm Ctrl+C
cleanup() {
    echo ""
    echo "🛑 Đang tắt toàn bộ dịch vụ Điểm Danh STEM..."
    [ -n "$BACKEND_PID" ] && kill $BACKEND_PID 2>/dev/null || true
    [ -n "$FRONTEND_PID" ] && kill $FRONTEND_PID 2>/dev/null || true
    exit 0
}
trap cleanup SIGINT SIGTERM EXIT

sleep 2

echo ""
echo "============================================================"
echo "🎉 TOÀN BỘ HỆ THỐNG ĐÃ SẴN SÀNG HOẠT ĐỘNG!"
echo "============================================================"
echo "🌐 Trang Chủ & Cổng Trường:   http://localhost:5173"
echo "🚀 Dashboard 5 Vai Trò:       http://localhost:5173/app/index.html"
echo "⚡ Backend REST API Server:   http://localhost:8000"
echo "📚 Swagger API Docs:          http://localhost:8000/docs"
echo "👑 Tài khoản Master Admin:    admin / 123456"
echo "============================================================"
echo "📷 ĐỂ CHẠY TRẠM CAMERA AI (Cổng trường / Webcam):"
echo "   Mở một Terminal mới và gõ:"
echo "   cd edge && python3 main.py"
echo "============================================================"
echo "💡 ĐỂ MỞ LINK TRUY CẬP TỪ XA (INTERNET):"
echo "   cloudflared tunnel --url http://localhost:5173"
echo "============================================================"
echo "Ấn Ctrl + C để dừng toàn bộ hệ thống."
echo ""

# Chờ tiến trình
if [ -n "$FRONTEND_PID" ]; then
    wait $BACKEND_PID $FRONTEND_PID
else
    wait $BACKEND_PID
fi
