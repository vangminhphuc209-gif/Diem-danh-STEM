@echo off
chcp 65001 > nul
title DU AN ANDROID - DIEM DANH STEM
color 0B

set "ROOT=%~dp0"
cd /d "%ROOT%"

echo ============================================================
echo   DỰ ÁN ANDROID — ĐIỂM DANH THÔNG MINH STEM
echo ============================================================
echo.
echo [*] Đồng bộ mã nguồn Web mới nhất vào ứng dụng Android...
cd /d "%ROOT%frontend-web"
call npm.cmd run build >nul 2>&1
call npx.cmd cap sync android

echo.
echo [*] Kiểm tra Android Studio trên máy...

set "STUDIO_PATH="
if exist "C:\Program Files\Android\Android Studio\bin\studio64.exe" (
    set "STUDIO_PATH=C:\Program Files\Android\Android Studio\bin\studio64.exe"
) else if exist "C:\Program Files (x86)\Android\android-studio\bin\studio64.exe" (
    set "STUDIO_PATH=C:\Program Files (x86)\Android\android-studio\bin\studio64.exe"
) else if exist "%LOCALAPPDATA%\Android\android-studio\bin\studio64.exe" (
    set "STUDIO_PATH=%LOCALAPPDATA%\Android\android-studio\bin\studio64.exe"
)

if defined STUDIO_PATH (
    echo [OK] Đã tìm thấy Android Studio!
    echo [*] Đang khởi động Android Studio và mở thư mục Android...
    start "" "%STUDIO_PATH%" "%ROOT%frontend-web\android"
    echo.
    echo   -> Bạn chỉ cần bấm nút Run (Tam giác xanh) hoặc Build APK!
) else (
    echo [!] Máy tính của bạn chưa cài đặt Android Studio.
    echo.
    echo   1. ĐỂ BUILD FILE .APK TRÊN MÁY TÍNH:
    echo      - Tải Android Studio miễn phí tại: https://developer.android.com/studio
    echo      - Sau khi cài xong, mở thư mục:
    echo        "%ROOT%frontend-web\android"
    echo      - Bấm menu: Build -^> Build Bundle(s) / APK(s) -^> Build APK(s)
    echo.
    echo   2. HOẶC DÙNG NGAY TRÊN ĐIỆN THOẠI ANDROID (KHÔNG CẦN CÀI ĐẶT):
    echo      - Mở trình duyệt Chrome trên điện thoại
    echo      - Vào địa chỉ: http://172.20.10.3:8000
    echo      - Bấm nút 3 chấm (...) -^> Chọn "Cài đặt ứng dụng" (Install App)
    echo        Ứng dụng sẽ tự động cài vào màn hình chính như một App Native!
)

echo.
echo ============================================================
pause
