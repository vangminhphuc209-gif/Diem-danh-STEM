@echo off
chcp 65001 > nul
title TRAM CAMERA O TRUONG - DIEM DANH STEM
set "ROOT=%~dp0"
cd /d "%ROOT%edge"

set "PY=%ROOT%edge\venv\Scripts\python.exe"
if not exist "%PY%" set "PY=%ROOT%backend\venv\Scripts\python.exe"
if not exist "%PY%" (
    echo [!] Chua cai dat tram. Hay chay cai_dat_tram_truong.bat truoc.
    pause
    exit /b 1
)
findstr /c:"\"mode\": \"remote\"" data\cameras.json >nul 2>&1
if errorlevel 1 (
    echo [!] Chua cau hinh tram o truong. Hay chay cai_dat_tram_truong.bat truoc.
    pause
    exit /b 1
)

:: Giai phong cong stream cu (8081-8084) va go2rtc (1984)
for %%p in (8081 8082 8083 8084 1984) do (
    for /f "tokens=5" %%a in ('netstat -aon 2^>nul ^| findstr :%%p ^| findstr LISTENING') do (
        if "%%a" neq "0" if "%%a" neq "4" taskkill /f /pid %%a >nul 2>&1
    )
)

:: Khoi dong go2rtc: xem luong RAW goc cua camera (muot, net) trong mang truong tai cong 1984
set "GO2RTC=%ROOT%edge\tools\bin\go2rtc.exe"
"%PY%" tools\gen_go2rtc_config.py >nul 2>&1
if exist "%GO2RTC%" if exist "%ROOT%edge\go2rtc.yaml" (
    start "STEM go2rtc" /min "%GO2RTC%" -c "%ROOT%edge\go2rtc.yaml"
    set "GO2RTC_OK=1"
)

echo ============================================================
echo   TRAM CAMERA O TRUONG - gui diem danh len may chu qua Internet
echo   Mat Internet: van diem danh, ket qua luu tam va gui bu sau.
echo   Xem hinh tai may nay: http://localhost:8081
if defined GO2RTC_OK echo   Xem RAW muot trong mang truong: http://^<IP-may-nay^>:1984  (tai khoan: edge\data\go2rtc_auth.json)
echo ============================================================
:loop
"%PY%" supervisor.py %*
echo [!] Tram dung bat thuong, tu khoi dong lai sau 5 giay... (Ctrl+C de thoat)
timeout /t 5 /nobreak >nul
goto loop
