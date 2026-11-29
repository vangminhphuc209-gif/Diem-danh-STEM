#!/usr/bin/env bash
# =============================================================================
#  KHỞI ĐỘNG TRẠM CAMERA AI ĐIỂM DANH (OPENCV + YUNET + SFACE) + go2rtc WebRTC
# =============================================================================
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR/edge"

# Tìm python có sẵn OpenCV
if [ -f "$DIR/venv/bin/python" ]; then
    PYTHON="$DIR/venv/bin/python"
elif [ -f "$DIR/.venv/bin/python" ]; then
    PYTHON="$DIR/.venv/bin/python"
elif [ -f "$DIR/backend/venv/bin/python" ]; then
    PYTHON="$DIR/backend/venv/bin/python"
else
    PYTHON="python3"
fi

SCHOOL_ID="${STEM_SCHOOL_ID:-10}"

# Khởi động go2rtc (WebRTC, cổng 1984) nếu chưa chạy.
# Thiếu go2rtc -> backend báo 502 khi xem camera trên web.
if ! (command -v ss >/dev/null && ss -ltn | grep -q ':1984 ') ; then
    "$PYTHON" tools/gen_go2rtc_config.py >/dev/null 2>&1 || true
    if [ -x "$DIR/edge/tools/bin/go2rtc" ] && [ -f "$DIR/edge/go2rtc.yaml" ]; then
        nohup "$DIR/edge/tools/bin/go2rtc" -c "$DIR/edge/go2rtc.yaml" >/tmp/go2rtc.log 2>&1 &
        echo "🎥 Đã bật go2rtc (cổng 1984). Log: /tmp/go2rtc.log"
        trap 'kill $! 2>/dev/null || true' EXIT
    else
        echo "⚠️  Không thấy edge/tools/bin/go2rtc hoặc edge/go2rtc.yaml -> xem WebRTC sẽ lỗi 502."
    fi
fi

echo "============================================================"
echo "📷 ĐANG KHỞI ĐỘNG HỆ THỐNG ĐA CAMERA AI ĐIỂM DANH STEM..."
echo "============================================================"
echo "🌐 Tự động nạp cấu hình và đồng bộ toàn bộ camera từ Dashboard."
echo "💡 Nhấn Ctrl+C để dừng toàn bộ hệ thống camera an toàn."
echo "============================================================"

if [ "$#" -gt 0 ]; then
    "$PYTHON" main.py "$@"
else
    "$PYTHON" supervisor.py --school "$SCHOOL_ID"
fi
