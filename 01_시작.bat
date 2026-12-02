@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 (
  echo Python launcher py.exe not found. Install Python 3.11+ with Tcl/Tk.
  pause
  exit /b 1
)
py -3 scripts\launcher.py
if errorlevel 1 pause
