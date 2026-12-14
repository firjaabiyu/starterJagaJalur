@echo off
rem Windows: double-click. Stop: STOP-JAGAJALUR.bat
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\bootstrap.ps1" %*
echo.
echo Jendela ini boleh ditutup; JagaJalur tetap berjalan.
pause
