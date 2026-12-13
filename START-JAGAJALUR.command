#!/usr/bin/env bash
# JagaJalur - satu klik untuk macOS.
#
# Klik dua kali di Finder. Yang dilakukan, berurutan:
#   1. cek dependency (git, node, python, postgresql), pasang yang kurang
#   2. pakai folder backend dan frontend yang ada, di mana pun berkas ini berada
#      (hasil clone atau hasil unduh ZIP sama-sama dipakai); unduh hanya kalau
#      foldernya benar-benar belum ada
#   3. pasang dependency proyek, isi database, jalankan API dan aplikasi
#   4. tampilkan alamat dan akun login
#
# Tidak ada yang disalin ke folder lain: backend dan frontend dijalankan dari folder
# tempat keduanya berada.

set -uo pipefail

# Folder tempat berkas ini berada. Kalau backend, frontend dan berkas ini ditaruh
# dalam satu folder, ketiganya dipakai dari situ.
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKDIR="${WORKDIR:-$HERE}"

BACKEND_REPO="${BACKEND_REPO:-https://github.com/Nandra-png/jagajalur-backend.git}"
FRONTEND_REPO="${FRONTEND_REPO:-https://github.com/Nandra-png/jagajalur-frontend.git}"

say() { printf '  %s\n' "$1"; }

printf '\n  ============================================\n'
printf '   JagaJalur - setup dan jalankan\n'
printf '  ============================================\n\n'

if ! command -v git >/dev/null 2>&1; then
  say "Git tidak ditemukan. Pasang dulu:"
  say "  macOS: xcode-select --install"
  printf '\n  Tekan Enter untuk menutup.\n'
  read -r _
  exit 1
fi

# A folder counts as one of the two apps by what it contains, not by its name and not
# by having a .git directory: a zip downloaded from GitHub has no .git.
looks_backend()  { [ -f "$1/scripts/bootstrap.sh" ] && [ -d "$1/services/api" ]; }
looks_frontend() { [ -f "$1/package.json" ] && [ -d "$1/src/app" ]; }

# Search this folder and one level below it.
find_app() {
  local kind=$1 dir
  for dir in "$WORKDIR" "$WORKDIR"/*/; do
    dir="${dir%/}"
    [ -d "$dir" ] || continue
    if [ "$kind" = "backend" ] && looks_backend "$dir"; then printf '%s\n' "$dir"; return 0; fi
    if [ "$kind" = "frontend" ] && looks_frontend "$dir"; then printf '%s\n' "$dir"; return 0; fi
  done
  return 1
}

BACKEND_DIR="$(find_app backend || true)"
FRONTEND_DIR="$(find_app frontend || true)"

# Download only what is genuinely missing, and put it here rather than in a folder of
# the script's own choosing.
if [ -z "$BACKEND_DIR" ]; then
  say "backend belum ada di $WORKDIR, mengunduh..."
  if ! git clone --quiet "$BACKEND_REPO" "$WORKDIR/jagajalur-backend"; then
    printf '\n  Gagal mengunduh backend. Periksa koneksi internet, lalu jalankan lagi.\n\n'
    printf '  Tekan Enter untuk menutup.\n'
    read -r _
    exit 1
  fi
  BACKEND_DIR="$WORKDIR/jagajalur-backend"
fi

if [ -z "$FRONTEND_DIR" ]; then
  say "frontend belum ada di $WORKDIR, mengunduh..."
  if ! git clone --quiet "$FRONTEND_REPO" "$WORKDIR/jagajalur-frontend"; then
    printf '\n  Gagal mengunduh frontend. Periksa koneksi internet, lalu jalankan lagi.\n\n'
    printf '  Tekan Enter untuk menutup.\n'
    read -r _
    exit 1
  fi
  FRONTEND_DIR="$WORKDIR/jagajalur-frontend"
fi

say "backend  $BACKEND_DIR"
say "frontend $FRONTEND_DIR"

if [ ! -f "$BACKEND_DIR/scripts/bootstrap.sh" ]; then
  printf '\n  scripts/bootstrap.sh tidak ditemukan di %s\n' "$BACKEND_DIR"
  printf '  Folder backend tampaknya tidak lengkap.\n\n'
  printf '  Tekan Enter untuk menutup.\n'
  read -r _
  exit 1
fi

cd "$BACKEND_DIR" || exit 1
WORKDIR="$WORKDIR" FRONTEND_DIR="$FRONTEND_DIR" bash scripts/bootstrap.sh
STATUS=$?

printf '\n'
if [ $STATUS -ne 0 ]; then
  printf '  Setup berhenti. Baca pesan di atas, lalu jalankan lagi.\n'
fi
printf '  Tekan Enter untuk menutup jendela ini.\n'
read -r _
exit $STATUS