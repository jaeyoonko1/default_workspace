@echo off
setlocal
cd /d "%~dp0"
py -3 scripts\install_design_skills.py --update
if errorlevel 1 (pause & exit /b 1)
echo.
echo Install/update design skills? Changed skills will be backed up outside the active skills folders.
choice /C YN /N /M "Continue [Y/N]? "
if errorlevel 2 exit /b 0
py -3 scripts\install_design_skills.py --apply --update
if errorlevel 1 (pause & exit /b 1)
echo Restart Claude Code or Codex to discover the skills.
pause
