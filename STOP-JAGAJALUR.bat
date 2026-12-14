@echo off
cd /d "%~dp0"
if exist ".jagajalur\env\python.exe" (
  ".jagajalur\env\python.exe" "%~dp0tools\jagajalur.py" stop
) else (
  echo JagaJalur belum pernah dijalankan di folder ini.
)
pause
