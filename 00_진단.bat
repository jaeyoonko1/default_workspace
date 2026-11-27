@echo off
chcp 65001 > nul
cd /d "%~dp0"
where py > nul 2>&1
if errorlevel 1 (
  echo Python launcher py.exe is not installed or not on PATH.
  pause
  exit /b 1
)
py -3 scripts\workspace.py doctor
echo.
pause

