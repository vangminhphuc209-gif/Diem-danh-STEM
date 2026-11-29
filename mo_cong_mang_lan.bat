@echo off
chcp 65001 > nul
title MO CONG TUONG LUA WINDOWS CHO HE THONG STEM
echo ============================================================
echo   🛡️ MỞ CỔNG TƯỜNG LỬA WINDOWS CHO MÁY KHÁC TRUY CẬP (LAN / WI-FI)
echo ============================================================
echo.
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo [!] Vui lòng nhấp chuột phải vào file này và chọn:
    echo     "Run as administrator" (Chạy với quyền Quản trị viên)
    echo     để Windows cho phép mở cổng mạng cho các thiết bị khác kết nối.
    echo.
    pause
    exit /b 1
)

echo [*] Đang cho phép cổng 8000 (Backend API & Dashboard Quản Trị)...
netsh advfirewall firewall add rule name="STEM_Backend_8000" dir=in action=allow protocol=TCP localport=8000 >nul 2>&1

echo [*] Đang cho phép cổng 5173 (Frontend Web React Vite)...
netsh advfirewall firewall add rule name="STEM_Frontend_5173" dir=in action=allow protocol=TCP localport=5173 >nul 2>&1

echo [*] Đang cho phép cổng 8081 (Trạm Camera AI Streaming)...
netsh advfirewall firewall add rule name="STEM_Camera_8081" dir=in action=allow protocol=TCP localport=8081 >nul 2>&1

echo.
echo ============================================================
echo   ✅ ĐÃ MỞ THÀNH CÔNG CÁC CỔNG 8000, 5173, 8081 TRÊN FIREWALL!
echo   Mọi điện thoại, máy tính cùng mạng Wi-Fi có thể kết nối ngay lập tức.
echo ============================================================
echo.
pause
