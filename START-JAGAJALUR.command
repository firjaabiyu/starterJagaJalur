#!/usr/bin/env bash
# JagaJalur - setup otomatis untuk macOS.
#
# Klik dua kali di Finder. Terminal akan terbuka dan menjalankan:
#   1. clone jagajalur-backend (branch nimoja) ke ~/jagajalur
#   2. scripts/bootstrap.sh dari repo itu
#
# Hasil akhir: API di http://127.0.0.1:4000 dan aplikasi di http://localhost:3000.

set -uo pipefail

WORKDIR="${WORKDIR:-$HOME/jagajalur}"
BACKEND_DIR="$WORKDIR/jagajalur-backend"
BACKEND_REPO="${BACKEND_REPO:-https://github.com/Nandra-png/jagajalur-backend.git}"
BACKEND_BRANCH="${BACKEND_BRANCH:-nimoja}"

printf '\n  ============================================\n'
printf '   JagaJalur - setup otomatis\n'
printf '  ============================================\n\n'

if ! command -v git >/dev/null 2>&1; then
  printf '  Git tidak ditemukan. Pasang dulu:\n'
  printf '    macOS: xcode-select --install\n\n'
  printf '  Tekan Enter untuk menutup.\n'
  read -r _
  exit 1
fi

mkdir -p "$WORKDIR"

if [ -d "$BACKEND_DIR/.git" ]; then
  printf '  Repository backend sudah ada, memperbarui...\n'
  git -C "$BACKEND_DIR" checkout "$BACKEND_BRANCH" >/dev/null 2>&1 || true
  git -C "$BACKEND_DIR" pull --ff-only || printf '  Tidak bisa memperbarui; memakai yang ada di disk.\n'
else
  printf '  Mengambil repository backend...\n'
  if ! git clone --branch "$BACKEND_BRANCH" "$BACKEND_REPO" "$BACKEND_DIR"; then
    printf '\n  Gagal clone. Periksa koneksi internet, lalu jalankan lagi.\n\n'
    printf '  Tekan Enter untuk menutup.\n'
    read -r _
    exit 1
  fi
fi

if [ ! -f "$BACKEND_DIR/scripts/bootstrap.sh" ]; then
  printf '\n  scripts/bootstrap.sh tidak ditemukan di %s\n' "$BACKEND_DIR"
  printf '  Pastikan branch %s ada di repository.\n\n' "$BACKEND_BRANCH"
  printf '  Tekan Enter untuk menutup.\n'
  read -r _
  exit 1
fi

cd "$BACKEND_DIR" || exit 1
bash scripts/bootstrap.sh
STATUS=$?

printf '\n'
if [ $STATUS -ne 0 ]; then
  printf '  Setup gagal. Baca pesan di atas, lalu jalankan lagi.\n'
fi
printf '  Tekan Enter untuk menutup jendela ini.\n'
read -r _
exit $STATUS