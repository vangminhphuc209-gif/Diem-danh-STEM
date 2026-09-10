#!/usr/bin/env bash
# =============================================================================
#  KHỞI ĐỘNG TRẠM CAMERA AI ĐIỂM DANH (OPENCV + YUNET + SFACE)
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

echo "============================================================"
echo "📷 ĐANG KHỞI ĐỘNG TRẠM CAMERA AI ĐIỂM DANH STEM..."
echo "============================================================"
echo "💡 Nhấn phím 'Q' trên cửa sổ camera để đóng."
echo "🌐 Luồng xem trực tiếp qua mạng: http://localhost:8080"
echo "============================================================"

$PYTHON main.py "$@"
