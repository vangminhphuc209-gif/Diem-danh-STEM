#!/usr/bin/env bash
# =============================================================================
#  EDUSAMS.IO.VN — ALL-IN-ONE PRODUCTION SERVICE MANAGER
#  Quản lý toàn diện: Frontend, Backend FastAPI & Cloudflare Named Tunnel
#  Hỗ trợ các lệnh: start | stop | restart | status | logs
#  Mặc định: Tự động chạy ngầm (Daemon), tắt terminal website VẪN HOẠT ĐỘNG 24/7!
# =============================================================================

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

PID_DIR="$DIR/.run"
mkdir -p "$PID_DIR"
BACKEND_PID_FILE="$PID_DIR/backend.pid"
TUNNEL_PID_FILE="$PID_DIR/tunnel.pid"

LOG_DIR="$DIR/logs"
mkdir -p "$LOG_DIR"
BACKEND_LOG="$LOG_DIR/backend.log"
TUNNEL_LOG="$LOG_DIR/tunnel.log"

# Màu sắc thông báo
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# ── Hàm kiểm tra tiến trình có đang sống hay không ──
is_running_backend() {
    if [ -n "$(lsof -ti:8000 2>/dev/null)" ]; then
        return 0
    fi
    if [ -f "$BACKEND_PID_FILE" ]; then
        local pid=$(cat "$BACKEND_PID_FILE" 2>/dev/null || true)
        if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
            return 0
        fi
    fi
    return 1
}

is_running_tunnel() {
    if pgrep -f "cloudflared tunnel run edusams-tunnel" >/dev/null 2>&1; then
        return 0
    fi
    if [ -f "$TUNNEL_PID_FILE" ]; then
        local pid=$(cat "$TUNNEL_PID_FILE" 2>/dev/null || true)
        if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
            return 0
        fi
    fi
    return 1
}

# ── Hàm giải phóng cổng mạng ──
free_port() {
    local port=$1
    local pids=$(lsof -ti:$port 2>/dev/null || true)
    if [ -n "$pids" ]; then
        echo -e "${YELLOW}🔄 Đang giải phóng cổng $port (PID: $pids)...${NC}"
        for p in $pids; do
            kill -9 "$p" 2>/dev/null || true
        done
        sleep 1
    fi
}

# ── Hàm Build Frontend nếu cần ──
ensure_frontend_build() {
    if [ ! -f "$DIR/frontend-web/dist/index.html" ] || [ ! -f "$DIR/frontend-web/dist/app/index.html" ]; then
        echo -e "${CYAN}📦 Đang đóng gói Frontend React & Dashboard...${NC}"
        cd "$DIR/frontend-web"
        if [ ! -d "node_modules" ]; then
            echo -e "${YELLOW}⚙️  Đang cài đặt thư viện frontend...${NC}"
            npm install
        fi
        npm run build > /dev/null 2>&1 || {
            echo -e "${RED}❌ Build frontend thất bại! Kiểm tra lại code frontend-web.${NC}"
        }
        cd "$DIR"
        echo -e "${GREEN}✅ Đóng gói Frontend thành công!${NC}"
    fi
}

# ── LỆNH: START ──
start_services() {
    echo -e "${BLUE}============================================================${NC}"
    echo -e "${GREEN}🚀 ĐANG KHỞI ĐỘNG HỆ THỐNG EDUSAMS.IO.VN (PRODUCTION)...${NC}"
    echo -e "${BLUE}============================================================${NC}"

    # 1. Kiểm tra môi trường Backend Python
    cd "$DIR/backend"
    if [ ! -d "venv" ]; then
        echo -e "${CYAN}⚙️  Đang thiết lập Python Virtualenv...${NC}"
        python3 -m venv venv
        venv/bin/pip install -r requirements.txt
    fi
    cd "$DIR"

    # 2. Đảm bảo frontend đã được build đầy đủ
    ensure_frontend_build

    # 3. Dừng các tiến trình cũ trước khi chạy mới
    if is_running_backend || is_running_tunnel; then
        echo -e "${YELLOW}⚠️  Phát hiện dịch vụ cũ đang chạy, đang làm mới...${NC}"
        stop_services
        sleep 1
    fi

    # Dọn dẹp các process mồ côi
    free_port 8000
    pkill -f "cloudflared tunnel run edusams-tunnel" 2>/dev/null || true

    # 4. Khởi động Backend FastAPI chạy ngầm vĩnh viễn (setsid độc lập)
    echo -e "${CYAN}⚡ [1/2] Đang khởi chạy Backend FastAPI...${NC}"
    setsid "$DIR/backend/venv/bin/python" "$DIR/backend/run.py" </dev/null >"$BACKEND_LOG" 2>&1 &
    local b_pid=$!
    echo "$b_pid" > "$BACKEND_PID_FILE"

    # Kiểm tra Backend đã sẵn sàng (thử lại tối đa 10 lần)
    local retries=10
    local backend_ready=false
    while [ $retries -gt 0 ]; do
        if curl -s http://127.0.0.1:8000/health/live > /dev/null 2>&1; then
            backend_ready=true
            break
        fi
        sleep 1
        retries=$((retries - 1))
    done

    if [ "$backend_ready" = false ]; then
        echo -e "${RED}❌ Không thể khởi động Backend! Chi tiết lỗi xem tại:${NC} $BACKEND_LOG"
        tail -n 20 "$BACKEND_LOG"
        exit 1
    fi
    echo -e "${GREEN}✅ Backend & Dashboard đã sẵn sàng tại http://localhost:8000${NC}"

    # 5. Khởi động Cloudflare Tunnel chạy ngầm vĩnh viễn (setsid độc lập)
    echo -e "${CYAN}⚡ [2/2] Đang kết nối đường hầm Cloudflare Tunnel...${NC}"
    setsid cloudflared tunnel run edusams-tunnel </dev/null >"$TUNNEL_LOG" 2>&1 &
    local t_pid=$!
    echo "$t_pid" > "$TUNNEL_PID_FILE"
    sleep 2

    if ! is_running_tunnel; then
        echo -e "${RED}❌ Cloudflare Tunnel gặp sự cố khi khởi động! Chi tiết xem tại:${NC} $TUNNEL_LOG"
        tail -n 20 "$TUNNEL_LOG"
        exit 1
    fi
    echo -e "${GREEN}✅ Cloudflare Tunnel đã kết nối thành công!${NC}"

    echo ""
    echo -e "${BLUE}============================================================${NC}"
    echo -e "${GREEN}🎉 HỆ THỐNG ĐÃ KHỞI ĐỘNG VÀ CHẠY NGẦM THÀNH CÔNG 24/7!${NC}"
    echo -e "${BLUE}============================================================${NC}"
    echo -e "🌐 Website chính thức:  ${CYAN}https://edusams.io.vn${NC}"
    echo -e "📊 Trang Dashboard:     ${CYAN}https://edusams.io.vn/app/index.html?school_id=1${NC}"
    echo -e "👑 Quản trị tối cao:    ${YELLOW}admin / Admin@EduSams2026#Secure${NC}"
    echo -e "📝 File nhật ký (Log):  Backend: ${CYAN}logs/backend.log${NC} | Tunnel: ${CYAN}logs/tunnel.log${NC}"
    echo -e "${BLUE}------------------------------------------------------------${NC}"
    echo -e "💡 ${GREEN}Ghi chú quan trọng:${NC} Các dịch vụ đang chạy ngầm hoàn toàn."
    echo -e "   Bạn có thể ${GREEN}tắt cửa sổ Terminal này${NC}, website vẫn hoạt động liên tục!"
    echo -e "   - Kiểm tra trạng thái: ${YELLOW}./start_edusams.sh status${NC}"
    echo -e "   - Tắt hệ thống:       ${YELLOW}./start_edusams.sh stop${NC}"
    echo -e "   - Khởi động lại:      ${YELLOW}./start_edusams.sh restart${NC}"
    echo -e "   - Xem nhật ký sống:   ${YELLOW}./start_edusams.sh logs${NC}"
    echo -e "${BLUE}============================================================${NC}"
    echo ""
}

# ── LỆNH: STOP ──
stop_services() {
    echo -e "${YELLOW}🛑 Đang dừng toàn bộ dịch vụ Điểm danh STEM...${NC}"

    # Dừng Backend
    if [ -f "$BACKEND_PID_FILE" ]; then
        local b_pid=$(cat "$BACKEND_PID_FILE" 2>/dev/null || true)
        if [ -n "$b_pid" ]; then
            kill "$b_pid" 2>/dev/null || true
            sleep 1
            kill -9 "$b_pid" 2>/dev/null || true
        fi
        rm -f "$BACKEND_PID_FILE"
    fi
    free_port 8000
    pkill -f "run.py" 2>/dev/null || true

    # Dừng Cloudflare Tunnel
    if [ -f "$TUNNEL_PID_FILE" ]; then
        local t_pid=$(cat "$TUNNEL_PID_FILE" 2>/dev/null || true)
        if [ -n "$t_pid" ]; then
            kill "$t_pid" 2>/dev/null || true
            sleep 1
            kill -9 "$t_pid" 2>/dev/null || true
        fi
        rm -f "$TUNNEL_PID_FILE"
    fi
    pkill -f "cloudflared tunnel run edusams-tunnel" 2>/dev/null || true

    echo -e "${GREEN}✅ Toàn bộ dịch vụ Backend và Cloudflare Tunnel đã được dừng an toàn.${NC}"
}

# ── LỆNH: STATUS ──
status_services() {
    echo -e "${BLUE}============================================================${NC}"
    echo -e "${CYAN}🔍 TRẠNG THÁI HỆ THỐNG EDUSAMS.IO.VN${NC}"
    echo -e "${BLUE}============================================================${NC}"

    # Backend
    if is_running_backend; then
        local b_pid=$(lsof -ti:8000 2>/dev/null | head -n 1)
        echo -e "🔹 Backend FastAPI:     ${GREEN}● ĐANG CHẠY${NC} (PID: ${b_pid:-'Active'}, Port: 8000)"
    else
        echo -e "🔹 Backend FastAPI:     ${RED}○ ĐÃ DỪNG${NC}"
    fi

    # Cloudflare Tunnel
    if is_running_tunnel; then
        local t_pid=$(pgrep -f "cloudflared tunnel run edusams-tunnel" 2>/dev/null | head -n 1)
        echo -e "🔹 Cloudflare Tunnel:   ${GREEN}● ĐANG KẾT NỐI${NC} (PID: ${t_pid:-'Active'})"
    else
        echo -e "🔹 Cloudflare Tunnel:   ${RED}○ ĐÃ DỪNG${NC}"
    fi

    # Kiểm tra cổng 8000
    local port_user=$(lsof -ti:8000 2>/dev/null || true)
    if [ -n "$port_user" ]; then
        echo -e "🔹 Cổng mạng 8000:       ${GREEN}Đang lắng nghe${NC} (PID: $port_user)"
    else
        echo -e "🔹 Cổng mạng 8000:       ${YELLOW}Đang trống${NC}"
    fi

    echo -e "${BLUE}------------------------------------------------------------${NC}"
    if is_running_backend && is_running_tunnel; then
        echo -e "🌐 Website hoạt động tại: ${CYAN}https://edusams.io.vn${NC}"
    else
        echo -e "💡 Dùng lệnh: ${YELLOW}./start_edusams.sh start${NC} để khởi động lại hệ thống."
    fi
    echo -e "${BLUE}============================================================${NC}"
}

# ── LỆNH: LOGS ──
show_logs() {
    echo -e "${CYAN}📜 Đang hiển thị nhật ký Backend (Ấn Ctrl+C để thoát)...${NC}"
    tail -n 40 -f "$BACKEND_LOG"
}

# ── XỬ LÝ LỆNH TRUYỀN VÀO ──
case "${1:-start}" in
    start)
        start_services
        ;;
    stop)
        stop_services
        ;;
    restart)
        stop_services
        sleep 1
        start_services
        ;;
    status)
        status_services
        ;;
    logs)
        show_logs
        ;;
    *)
        echo "Cách sử dụng: $0 {start|stop|restart|status|logs}"
        echo "Mặc định (không gõ tham số): tự động chạy start"
        exit 1
        ;;
esac
