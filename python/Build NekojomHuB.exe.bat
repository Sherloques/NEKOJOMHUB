@echo off
chcp 65001 >nul
title Build NekojomHuB.exe
cd /d "%~dp0"

echo ============================================
echo   Building NekojomHuB.exe (one-file app)
echo ============================================

where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python not found. Install Python 3.10+ first.
    pause
    exit /b 1
)

python -m pip install -q -r requirements.txt pyinstaller
if errorlevel 1 (
    echo [ERROR] pip install failed.
    pause
    exit /b 1
)

python -m PyInstaller --onefile --windowed --name NekojomHuB NekojomHuB.pyw
if errorlevel 1 (
    echo [ERROR] Build failed.
    pause
    exit /b 1
)

echo.
echo [OK] Done! Your app is here:
echo   %cd%\dist\NekojomHuB.exe
pause
