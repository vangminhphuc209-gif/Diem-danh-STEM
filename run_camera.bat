@echo off
chcp 65001 > nul
title TRAM CAMERA AI DIEM DANH STEM
color 0D

set "ROOT=%~dp0"
cd /d "%ROOT%edge"

:: ---- Cau hinh (co the dat bien moi truong truoc khi chay de ghi de) ----
if not defined SCHOOL_ID set "SCHOOL_ID=10"

set "PYTHON=%ROOT%backend\venv\Scripts\python.exe"
if not exist "%PYTHON%" set "PYTHON=python"

:: ---- Lay Camera Station ID / Secret tu CSDL (KHONG hardcode secret trong file nay) ----
set "ACT_CAM_ID="
set "ACT_CAM_SECRET="
set "ACT_CAM_NAME=Camera"
for /f "tokens=1,2,*" %%a in ('"%PYTHON%" tools\get_active_camera.py 2^>nul') do (
    set "ACT_CAM_ID=%%a"
    if /i not "%%b"=="NONE" set "ACT_CAM_SECRET=%%b"
    set "ACT_CAM_NAME=%%c"
)

:: ---- Giai phong cong stream cu (8081-8084) va go2rtc (1984) ----
for %%p in (8081 8082 8083 8084 1984) do (
    for /f "tokens=5" %%a in ('netstat -aon 2^>nul ^| findstr :%%p ^| findstr LISTENING') do (
        if "%%a" neq "0" if "%%a" neq "4" taskkill /f /pid %%a >nul 2>&1
    )
)

:: ---- Khoi dong go2rtc (WebRTC). Backend goi cong 1984; thieu cai nay -> loi 502 khi xem camera ----
set "GO2RTC=%ROOT%edge\tools\bin\go2rtc.exe"
"%PYTHON%" tools\gen_go2rtc_config.py >nul 2>&1
if not exist "%GO2RTC%" goto no_go2rtc
if not exist "%ROOT%edge\go2rtc.yaml" goto no_go2rtc
echo [*] Dang khoi dong WebRTC Engine go2rtc (cong 1984)...
start "STEM go2rtc" /min "%GO2RTC%" -c "%ROOT%edge\go2rtc.yaml"
goto go2rtc_done
:no_go2rtc
echo [!] Khong tim thay go2rtc.exe hoac go2rtc.yaml trong edge\tools\bin va edge\.
echo     Xem WebRTC se loi 502. Tai go2rtc_win64.zip tu github.com/AlexxIT/go2rtc/releases,
echo     giai nen go2rtc.exe vao edge\tools\bin\ roi chay lai.
:go2rtc_done

echo ============================================================
echo   TRAM CAMERA AI DIEM DANH STEM (OPENCV + TRACKER + ANTI-SPOOF)
echo   Tram Camera: #%ACT_CAM_ID% (%ACT_CAM_NAME%) - Truong ID: %SCHOOL_ID%
echo ============================================================
echo.

if not "%~1"=="" (
    echo [*] Dang khoi chay Camera voi tham so tuy chinh: %*
    "%PYTHON%" main.py %*
    goto end
)

:menu
echo   CHON CHE DO KHOI CHAY CAMERA AI:
echo ------------------------------------------------------------
echo   [1] Mo truc tiep Webcam 0 (Co cua so hinh anh GUI)
echo   [2] Tram Da Camera Tu Dong (Supervisor) [Mac dinh]
echo   [3] Mo truc tiep Webcam 1 (Webcam USB cam ngoai)
echo   [4] Chay Camera 0 che do chay ngam (Headless - Web Stream 8081)
echo   [5] Thoat
echo ============================================================
echo.

choice /c 12345 /t 5 /d 2 /m "Nhap lua chon (Tu dong mo [2] sau 5 giay): "
set "SEL=%errorlevel%"

if "%SEL%"=="5" (
    echo Thoat.
    exit /b 0
)

:: Che do 1,3,4 chay 1 camera don: can cam-id hop le
if "%SEL%"=="2" goto supervisor
if not defined ACT_CAM_ID (
    echo [!] Khong lay duoc Camera Station ID tu CSDL. Hay them camera tren Dashboard truoc,
    echo     hoac dung che do [2] Supervisor.
    pause
    exit /b 1
)

set "SECRET_ARG="
if defined ACT_CAM_SECRET set "SECRET_ARG=--secret=%ACT_CAM_SECRET%"

if "%SEL%"=="4" (
    echo [*] Camera 0 chay ngam - Tram #%ACT_CAM_ID% - Stream: http://localhost:8081
    "%PYTHON%" main.py --school %SCHOOL_ID% --cam-id %ACT_CAM_ID% %SECRET_ARG% --camera 0 --port 8081 --headless --auto-reconnect
    goto end
)
if "%SEL%"=="3" (
    echo [*] Webcam 1 GUI - Tram #%ACT_CAM_ID%
    "%PYTHON%" main.py --school %SCHOOL_ID% --cam-id %ACT_CAM_ID% %SECRET_ARG% --camera 1 --port 8081 --auto-reconnect
    goto end
)
echo [*] Webcam 0 GUI - Tram #%ACT_CAM_ID%
"%PYTHON%" main.py --school %SCHOOL_ID% --cam-id %ACT_CAM_ID% %SECRET_ARG% --camera 0 --port 8081 --auto-reconnect
goto end

:supervisor
echo [*] Dang khoi chay Tram Da Camera AI (Supervisor), Truong #%SCHOOL_ID%...
"%PYTHON%" supervisor.py --school %SCHOOL_ID%

:end
echo.
echo [*] Da dung tram Camera AI.
pause
