@echo off
setlocal
cd /d "%~dp0"
title NEKOJOMHUB - open game directly
if not exist "%~dp0NEKOJOMHUB.exe" (
  call "%~dp0Build.bat"
  if errorlevel 1 exit /b 1
)
start "" "%~dp0NEKOJOMHUB.exe" --launch
