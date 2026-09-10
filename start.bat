@echo off
chcp 65001 > nul
title DIEM DANH STEM - WINDOWS 1-CLICK LAUNCHER
color 0A

echo ============================================================
echo   🎓 HE THONG DIEM DANH STEM — WINDOWS 1-CLICK LAUNCHER
echo ============================================================
echo.

set ROOT_DIR=%~dp0

:: 1. Kiem tra Python
where python >nul 2>nul
if %errorlevel% neq 0 (
    color 0C
    echo [LOI] Khong tim thay Python tren he thong!
    echo Vui long cai dat Python 3.10+ tu https://www.python.org/downloads/
    echo Nho tich chon "Add Python to PATH" khi cai dat.
    pause
    exit /b 1
)

:: 2. Kiem tra Node.js & npm
where npm >nul 2>nul
if %errorlevel% neq 0 (
    echo [CANH BAO] Khong tim thay Node.js / npm tren he thong.
    echo Frontend se chay tren cong 8000 All-in-One boi Backend FastAPI.
    echo Neu can che do phat trien React Vite day du, hay cai Node.js tu: https://nodejs.org/
    echo.
)

:: 3. Khoi dong Backend API Server tren cua so rieng
echo [*] Dang khoi dong Backend API Server (Port 8000)...
start "STEM - Backend API Server" cmd /k "cd /d %ROOT_DIR%backend && if exist venv\Scripts\activate.bat (call venv\Scripts\activate.bat) && python run.py"

:: 4. Khoi dong Frontend Web Vite tren cua so rieng neu co npm
where npm >nul 2>nul
if %errorlevel% equ 0 (
    echo [*] Dang khoi dong Frontend Web Vite (Port 5173)...
    start "STEM - Frontend Web Vite" cmd /k "cd /d %ROOT_DIR%frontend-web && if not exist node_modules (echo [Frontend] Dang cai dat node_modules... && npm install) && npm run dev"
)

:: 5. Doi server khoi dong va tu dong mo trinh duyet
echo [*] Dang cho cac dich vu san sang (3 giay)...
timeout /t 3 /nobreak > nul

echo [*] Dang mo trinh duyet Web...
where npm >nul 2>nul
if %errorlevel% equ 0 (
    start http://localhost:5173
) else (
    start http://localhost:8000
)

cls
color 0B
echo ============================================================
echo   🎉 TOAN BO HE THONG DA DUOC KHOI DONG THANH CONG!
echo ============================================================
echo.
echo   🌐 Trang Chu Web:           http://localhost:5173
echo   🚀 Dashboard 5 Vai Tro:      http://localhost:5173/app/index.html
echo   ⚡ Backend REST API:        http://localhost:8000
echo   📚 Tai Lieu Swagger Docs:   http://localhost:8000/docs
echo.
echo   👑 Tai Khoan Master Admin:   admin / Admin@2026
echo ============================================================
echo   📷 DE CHAY TRAM CAMERA AI DIEM DANH (WEBCAM/RTSP):
echo      Chay file: run_camera.bat
echo ============================================================
echo.
echo Cac cua so Backend va Frontend dang chay ngam.
echo De dong he thong, ban chi can dong cac cua so do hoac cua so nay.
echo.
pause
