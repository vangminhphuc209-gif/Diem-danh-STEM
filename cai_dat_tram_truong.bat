@echo off
chcp 65001 > nul
title CAI DAT TRAM CAMERA O TRUONG
setlocal
set "ROOT=%~dp0"
cd /d "%ROOT%edge"

echo ============================================================
echo   CAI DAT TRAM CAMERA DAT O TRUONG
echo   May nay phai cung mang LAN voi camera IP va co Internet.
echo ============================================================
echo.

set "PY=%ROOT%edge\venv\Scripts\python.exe"
if exist "%PY%" goto have_venv

where py >nul 2>&1 && (set "BASEPY=py -3") || (set "BASEPY=python")
%BASEPY% --version >nul 2>&1
if errorlevel 1 (
    echo [!] Chua cai Python. Tai Python 3.11/3.12 64-bit tai python.org,
    echo     khi cai nho tick "Add python.exe to PATH", roi chay lai file nay.
    pause
    exit /b 1
)
echo [1/3] Tao moi truong Python rieng cho tram (edge\venv)...
%BASEPY% -m venv "%ROOT%edge\venv"
if errorlevel 1 (
    echo [!] Khong tao duoc venv.
    pause
    exit /b 1
)

:have_venv
echo [2/3] Cai thu vien cho tram camera...
"%PY%" -m pip install --upgrade pip >nul
"%PY%" -m pip install -r requirements-station.txt
if errorlevel 1 (
    echo [!] Cai thu vien bi loi. Kiem tra Internet roi chay lai.
    pause
    exit /b 1
)

echo.
echo [3/3] Nhap thong tin tram (lay tren Web Dashboard ^> Quan ly Camera)...
"%PY%" tools\setup_school_station.py %*
if errorlevel 1 (
    pause
    exit /b 1
)

echo.
echo Hoan tat. Bay gio chay: chay_tram_truong.bat
pause
