@echo off
chcp 65001 >nul
title Install NekojomHuB shortcuts
cd /d "%~dp0"

echo ============================================
echo   Creating NekojomHuB shortcuts...
echo   (Desktop + Start menu, no admin needed)
echo ============================================

where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python not found. Install Python 3.10+ first.
    pause
    exit /b 1
)

python -m pip install -q -r requirements.txt

for /f "delims=" %%I in ('where pythonw 2^>nul') do set "PYW=%%I"
if "%PYW%"=="" set "PYW=python.exe"

powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$ws = New-Object -ComObject WScript.Shell;" ^
  "$desk = [Environment]::GetFolderPath('Desktop');" ^
  "$start = [Environment]::GetFolderPath('StartMenu') + '\Programs';" ^
  "$target = '%PYW%';" ^
  "$work = '%~dp0';" ^
  "foreach ($dir in @($desk, $start)) { $s = $ws.CreateShortcut((Join-Path $dir 'NekojomHuB.lnk')); $s.TargetPath = $target; $s.Arguments = '\"%~dp0NekojomHuB.pyw\"'; $s.WorkingDirectory = $work; $s.Description = 'NekojomHuB - Roblox Account Manager'; $s.Save() }"

echo.
echo [OK] Shortcuts created. Look for "NekojomHuB" on your Desktop / Start menu.
pause
