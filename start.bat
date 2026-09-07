@echo off
chcp 65001 > nul
title DIEM DANH STEM - WINDOWS LAUNCHER
color 0A
echo ============================================================
echo   HE THONG DIEM DANH STEM (WINDOWS 1-CLICK LAUNCHER)
echo ============================================================
echo.

cd /d "%~dp0backend"

echo [*] Dang khoi dong Backend + Frontend Web tai http://localhost:8000 ...
python run.py

pause
