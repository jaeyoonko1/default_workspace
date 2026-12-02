@echo off
setlocal
cd /d "%~dp0"
echo This installs the pinned pywebview package and dependencies.
echo Use only if package installation and network access are approved.
choice /C YN /N /M "Install now? [Y/N] "
if errorlevel 2 exit /b 0
py -3 -m pip install -r requirements-launcher.txt
if errorlevel 1 (pause & exit /b 1)
py -3 scripts\web_launcher.py
if errorlevel 1 pause
