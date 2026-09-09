@echo off
chcp 65001 > nul
title TRAM CAMERA AI DIEM DANH STEM
color 0D
echo ============================================================
echo   📷 TRAM CAMERA AI DIEM DANH STEM (OPENCV + TRACKER + QR)
echo ============================================================
echo.

cd /d "%~dp0edge"

if exist ..\backend\venv\Scripts\activate.bat (
    call ..\backend\venv\Scripts\activate.bat
) else (
    if exist ..\venv\Scripts\activate.bat (
        call ..\venv\Scripts\activate.bat
    )
)

echo [*] Dang khoi dong module Camera AI...
echo [Luu y] Bam phim 'Q' tren cua so camera de thoat.
python main.py

pause
