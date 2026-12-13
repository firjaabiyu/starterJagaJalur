#!/usr/bin/env bash
# JagaJalur - setup otomatis untuk Linux.
#
#   bash START-JAGAJALUR.sh
#
# Sama seperti versi klik-dua-kali: clone backend (branch nimoja) ke ~/jagajalur,
# lalu jalankan scripts/bootstrap.sh dari repo itu.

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
  printf '    Debian/Ubuntu: sudo apt install git\n'
  printf '    Fedora:        sudo dnf install git\n\n'
  exit 1
fi

mkdir -p "$WORKDIR"

if [ -d "$BACKEND_DIR/.git" ]; then
  printf '  Repository backend sudah ada, memperbarui...\n'
  git -C "$BACKEND_DIR" checkout "$BACKEND_BRANCH" >/dev/null 2>&1 || true
  git -C "$BACKEND_DIR" pull --ff-only || printf '  Tidak bisa memperbarui; memakai yang ada di disk.\n'
else
  printf '  Mengambil repository backend...\n'
  git clone --branch "$BACKEND_BRANCH" "$BACKEND_REPO" "$BACKEND_DIR" || {
    printf '\n  Gagal clone. Periksa koneksi internet, lalu jalankan lagi.\n\n'
    exit 1
  }
fi

if [ ! -f "$BACKEND_DIR/scripts/bootstrap.sh" ]; then
  printf '\n  scripts/bootstrap.sh tidak ditemukan di %s\n' "$BACKEND_DIR"
  printf '  Pastikan branch %s ada di repository.\n\n' "$BACKEND_BRANCH"
  exit 1
fi

cd "$BACKEND_DIR" || exit 1
exec bash scripts/bootstrap.sh