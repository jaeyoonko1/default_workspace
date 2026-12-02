@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 (
  echo Python 3.11+ launcher is required.
  pause
  exit /b 1
)
py -3 -c "import webview" >nul 2>&1
if errorlevel 1 (
  echo First run: run 02_install_launcher.bat once with approval.
  echo Offline/company: see README. Legacy GUI: 03_legacy_launcher.bat.
  pause
  exit /b 1
)
py -3 scripts\web_launcher.py
if errorlevel 1 pause
