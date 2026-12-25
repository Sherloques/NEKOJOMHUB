@echo off
chcp 65001 >nul
title NekojomHuB
cd /d "%~dp0"

echo ============================================
echo   NekojomHuB - starting...
echo ============================================

where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python not found. Please install Python 3.10+ from https://www.python.org
    echo Remember to tick "Add python.exe to PATH" during setup.
    pause
    exit /b 1
)

echo Installing/checking dependencies...
python -m pip install -q -r requirements.txt
if errorlevel 1 (
    echo [WARN] Some optional packages failed to install - the app will still start.
)

echo Launching NekojomHuB...
start "" pythonw NekojomHuB.pyw
exit /b 0
