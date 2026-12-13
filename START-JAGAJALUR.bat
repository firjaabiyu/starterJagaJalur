@echo off
REM JagaJalur - setup otomatis untuk Windows.
REM
REM Klik dua kali file ini. Ia akan:
REM   1. mencari bash (Git Bash atau WSL)
REM   2. meng-clone jagajalur-backend (branch nimoja) ke %USERPROFILE%\jagajalur
REM   3. menjalankan scripts/bootstrap.sh dari repo itu
REM
REM Hasil akhir: API di http://127.0.0.1:4000 dan aplikasi di http://localhost:3000.
REM Aman dijalankan berkali-kali: database yang sudah terisi tidak dihapus.

setlocal enabledelayedexpansion
title JagaJalur - setup dan jalankan

echo.
echo   ============================================
echo    JagaJalur - setup otomatis
echo   ============================================
echo.

set "WORKDIR=%USERPROFILE%\jagajalur"
set "BACKEND_DIR=%WORKDIR%\jagajalur-backend"
set "FRONTEND_DIR=%WORKDIR%\jagajalur-frontend"
set "BACKEND_REPO=https://github.com/Nandra-png/jagajalur-backend.git"
set "FRONTEND_REPO=https://github.com/Nandra-png/jagajalur-frontend.git"

REM ---------------------------------------------------------------- cari git
where git >nul 2>&1
if errorlevel 1 (
  echo   Git tidak ditemukan.
  echo.
  echo   Pasang Git for Windows dulu: https://git-scm.com/download/win
  echo   ^(sekalian memasang Git Bash yang dipakai skrip ini^)
  echo.
  pause
  exit /b 1
)

REM ---------------------------------------------------------------- cari bash
set "BASH="
if exist "%ProgramFiles%\Git\bin\bash.exe" set "BASH=%ProgramFiles%\Git\bin\bash.exe"
if not defined BASH if exist "%ProgramFiles(x86)%\Git\bin\bash.exe" set "BASH=%ProgramFiles(x86)%\Git\bin\bash.exe"
if not defined BASH if exist "%LOCALAPPDATA%\Programs\Git\bin\bash.exe" set "BASH=%LOCALAPPDATA%\Programs\Git\bin\bash.exe"

REM WSL sebagai cadangan.
set "USE_WSL="
if not defined BASH (
  where wsl.exe >nul 2>&1
  if not errorlevel 1 (
    set "USE_WSL=1"
    set "BASH=wsl.exe"
  )
)

if not defined BASH (
  echo   Git Bash tidak ditemukan.
  echo.
  echo   Pasang salah satu dulu:
  echo     1. Git for Windows  https://git-scm.com/download/win   ^(paling mudah^)
  echo     2. WSL 2            wsl --install
  echo.
  echo   Setelah terpasang, klik dua kali file ini lagi.
  echo.
  pause
  exit /b 1
)

REM ---------------------------------------------------------------- siapkan folder
if not exist "%WORKDIR%" mkdir "%WORKDIR%"

REM Kedua repository diunduh di sini, jadi panitia tidak perlu clone manual.
if not exist "%BACKEND_DIR%\.git" (
  echo   Mengunduh repository backend...
  git clone "%BACKEND_REPO%" "%BACKEND_DIR%"
  if errorlevel 1 (
    echo.
    echo   Gagal mengunduh backend. Periksa koneksi internet, lalu jalankan lagi.
    echo.
    pause
    exit /b 1
  )
) else (
  echo   Repository backend sudah ada, memperbarui...
  git -C "%BACKEND_DIR%" pull --ff-only
)

if not exist "%FRONTEND_DIR%\.git" (
  echo   Mengunduh repository frontend...
  git clone "%FRONTEND_REPO%" "%FRONTEND_DIR%"
  if errorlevel 1 (
    echo.
    echo   Gagal mengunduh frontend. Periksa koneksi internet, lalu jalankan lagi.
    echo.
    pause
    exit /b 1
  )
) else (
  echo   Repository frontend sudah ada, memperbarui...
  git -C "%FRONTEND_DIR%" pull --ff-only
)

REM Git Bash dan WSL sama-sama memakai garis miring biasa.
set "BACKEND_POSIX=%BACKEND_DIR:\=/%"
set "FRONTEND_POSIX=%FRONTEND_DIR:\=/%"

REM ---------------------------------------------------------------- jalankan setup
echo.
echo   Menjalankan setup. Percobaan pertama mengunduh dependency dan mengisi
echo   database, jadi bisa makan beberapa menit.
echo.

if defined USE_WSL (
  set "WSLPATH="
  for /f "usebackq delims=" %%p in (`wsl.exe wslpath -a "%BACKEND_POSIX%"`) do set "WSLPATH=%%p"
  set "WSLFE="
  for /f "usebackq delims=" %%p in (`wsl.exe wslpath -a "%FRONTEND_POSIX%"`) do set "WSLFE=%%p"
  wsl.exe bash -lc "cd '!WSLPATH!' && WORKDIR='%WORKDIR%' FRONTEND_DIR='!WSLFE!' bash scripts/bootstrap.sh"
) else (
  "%BASH%" --login -c "cd '%BACKEND_POSIX%' && FRONTEND_DIR='%FRONTEND_POSIX%' bash scripts/bootstrap.sh"
)

if errorlevel 1 (
  echo.
  echo   Setup berhenti dengan kesalahan. Baca pesan di atas.
  echo   Log lengkap ada di %WORKDIR%\logs
  echo.
  pause
  exit /b 1
)

echo.
echo   Selesai.
echo.
echo   Jendela ini boleh ditutup; server tetap jalan di latar belakang.
echo   Mematikan semuanya: bash %WORKDIR%/stop.sh
echo.
pause
endlocal