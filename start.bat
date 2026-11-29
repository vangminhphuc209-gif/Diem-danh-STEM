@echo off
chcp 65001 > nul
title HE THONG DIEM DANH STEM
color 0A

set "ROOT=%~dp0"
cd /d "%ROOT%"

set "PYTHON=%ROOT%backend\venv\Scripts\python.exe"
if not exist "%PYTHON%" (
    set "PYTHON=python"
)

echo ============================================================
echo   HE THONG DIEM DANH THONG MINH STEM - WINDOWS LAUNCHER
echo ============================================================
echo.

echo [*] Dang giai phong cong 8000, 5173 va 8081 neu bi chiem...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr :8000 ^| findstr LISTENING 2^>nul') do (
    taskkill /f /pid %%a >nul 2>&1
)
for /f "tokens=5" %%a in ('netstat -aon ^| findstr :5173 ^| findstr LISTENING 2^>nul') do (
    taskkill /f /pid %%a >nul 2>&1
)
for /f "tokens=5" %%a in ('netstat -aon ^| findstr :8081 ^| findstr LISTENING 2^>nul') do (
    taskkill /f /pid %%a >nul 2>&1
)

echo [*] Dang khoi dong Backend FastAPI (Port 8000)...
start "STEM Backend" cmd /k "chcp 65001 >nul && cd /d "%ROOT%backend" && "%PYTHON%" run.py"

echo [*] Dang khoi dong Frontend Vite (Port 5173)...
start "STEM Frontend" cmd /k "chcp 65001 >nul && cd /d "%ROOT%frontend-web" && call npm.cmd run dev -- --host 0.0.0.0"

echo [*] Dang khoi dong Tram Camera AI (Port 8081)...
start "STEM Camera AI" cmd /k "chcp 65001 >nul && cd /d "%ROOT%" && call run_camera.bat"

echo [*] Dang cho he thong san sang...
ping 127.0.0.1 -n 5 > nul

echo [*] Dang mo trinh duyet...
start http://localhost:8000/app/index.html

cls
color 0B
echo ============================================================
echo   HE THONG DA KHOI DONG THANH CONG!
echo ============================================================
echo.
echo   1. TREN MAY TINH NAY (LOCAL):
echo      - Dashboard Quan Tri:    http://localhost:8000/app/index.html
echo      - Web React (Vite):      http://localhost:5173
echo.
echo   2. CHO DIEN THOAI VA MAY KHAC CUNG WI-FI:
"%PYTHON%" -c "import socket; s=socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.connect(('8.8.8.8', 80)); ip=s.getsockname()[0]; s.close(); print('      - Dashboard Quan Tri:    http://' + ip + ':8000/app/index.html'); print('      - Web React (Vite):      http://' + ip + ':5173')" 2>nul
echo.
echo   Tai khoan quan tri: admin / StemAdmin@2026!
echo ============================================================
echo   De chay camera: chay file run_camera.bat
echo   De tat he thong: chay file stop.bat
echo ============================================================
echo.
pause
