@echo off
chcp 65001 > nul
title TRAM CAMERA AI DIEM DANH STEM
color 0B
echo ============================================================
echo   TRAM CAMERA AI (OPENCV + FACE RECOGNITION + QR CODE)
echo ============================================================
echo.

cd /d "%~dp0edge"

echo [*] Dang khoi dong module Camera AI...
python main.py

pause
