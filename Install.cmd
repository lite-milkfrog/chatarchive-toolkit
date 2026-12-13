@echo off
setlocal
if exist "%~dp0ChatArchive-Offline-Windows-v1.4.0.zip" (
  powershell.exe -NoProfile -File "%~dp0InstallOffline.ps1" %*
) else (
  powershell.exe -NoProfile -File "%~dp0ChatArchive-Toolkit.ps1" -Action Configure %*
)
set "RC=%ERRORLEVEL%"
pause
exit /b %RC%
