@echo off
setlocal
powershell.exe -NoProfile -File "%~dp0ChatArchive-Toolkit.ps1" -Action Scan %*
set "RC=%ERRORLEVEL%"
pause
exit /b %RC%
