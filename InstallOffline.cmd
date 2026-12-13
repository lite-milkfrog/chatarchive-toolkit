@echo off
setlocal
powershell.exe -NoProfile -File "%~dp0InstallOffline.ps1" %*
set "RC=%ERRORLEVEL%"
pause
exit /b %RC%
