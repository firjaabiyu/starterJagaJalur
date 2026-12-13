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
set "BACKEND_REPO=https://github.com/Nandra-png/jagajalur-backend.git"
REM Skrip setup ada di branch ini, bukan di branch default repo.
set "BACKEND_BRANCH=nimoja"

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

if not exist "%BACKEND_DIR%\.git" (
  echo   Mengambil repository backend...
  git clone --branch "%BACKEND_BRANCH%" "%BACKEND_REPO%" "%BACKEND_DIR%"
  if errorlevel 1 (
    echo.
    echo   Gagal clone. Periksa koneksi internet, lalu jalankan lagi.
    echo.
    pause
    exit /b 1
  )
) else (
  echo   Repository backend sudah ada, memperbarui...
  git -C "%BACKEND_DIR%" checkout "%BACKEND_BRANCH%" 2>nul
  git -C "%BACKEND_DIR%" pull --ff-only
)

REM Git Bash dan WSL sama-sama memakai garis miring biasa.
set "BACKEND_POSIX=%BACKEND_DIR:\=/%"

REM ---------------------------------------------------------------- jalankan setup
echo.
echo   Menjalankan setup. Percobaan pertama mengunduh dependency dan mengisi
echo   database, jadi bisa makan beberapa menit.
echo.

if defined USE_WSL (
  set "WSLPATH="
  for /f "usebackq delims=" %%p in (`wsl.exe wslpath -a "%BACKEND_POSIX%"`) do set "WSLPATH=%%p"
  wsl.exe bash -lc "cd '!WSLPATH!' && bash scripts/bootstrap.sh"
) else (
  "%BASH%" --login -c "cd '%BACKEND_POSIX%' && bash scripts/bootstrap.sh"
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