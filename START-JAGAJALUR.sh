#!/usr/bin/env bash
# JagaJalur - satu klik untuk Linux.
#
#   bash START-JAGAJALUR.sh
#
# Sama seperti versi klik-dua-kali di macOS: unduh kedua repository, cek dependency,
# pasang semuanya, isi database, lalu jalankan API dan aplikasi di lingkup lokal.

set -uo pipefail

WORKDIR="${WORKDIR:-$HOME/jagajalur}"
BACKEND_DIR="$WORKDIR/jagajalur-backend"
FRONTEND_DIR="$WORKDIR/jagajalur-frontend"
BACKEND_REPO="${BACKEND_REPO:-https://github.com/Nandra-png/jagajalur-backend.git}"
FRONTEND_REPO="${FRONTEND_REPO:-https://github.com/Nandra-png/jagajalur-frontend.git}"

say() { printf '  %s\n' "$1"; }

printf '\n  ============================================\n'
printf '   JagaJalur - setup dan jalankan\n'
printf '  ============================================\n\n'

if ! command -v git >/dev/null 2>&1; then
  say "Git tidak ditemukan. Pasang dulu:"
  say "  Debian/Ubuntu: sudo apt install git"
  say "  Fedora:        sudo dnf install git"
  exit 1
fi

mkdir -p "$WORKDIR"

fetch_repo() {
  local repo=$1 dir=$2 name=$3
  if [ -d "$dir/.git" ]; then
    say "$name sudah ada, memperbarui..."
    git -C "$dir" fetch --quiet origin || say "  tidak bisa menghubungi origin; memakai yang ada di disk"
    git -C "$dir" pull --ff-only --quiet || say "  tidak bisa fast-forward; memakai yang ada di disk"
  else
    say "mengunduh $name..."
    git clone --quiet "$repo" "$dir" || {
      printf '\n  Gagal mengunduh %s. Periksa koneksi internet, lalu jalankan lagi.\n\n' "$name"
      exit 1
    }
  fi
}

fetch_repo "$BACKEND_REPO" "$BACKEND_DIR" "backend"
fetch_repo "$FRONTEND_REPO" "$FRONTEND_DIR" "frontend"

if [ ! -f "$BACKEND_DIR/scripts/bootstrap.sh" ]; then
  printf '\n  scripts/bootstrap.sh tidak ditemukan di %s\n' "$BACKEND_DIR"
  printf '  Repository backend tampaknya tidak lengkap.\n\n'
  exit 1
fi

cd "$BACKEND_DIR" || exit 1
WORKDIR="$WORKDIR" FRONTEND_DIR="$FRONTEND_DIR" exec bash scripts/bootstrap.sh
