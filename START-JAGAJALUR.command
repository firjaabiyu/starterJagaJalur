#!/usr/bin/env bash
# JagaJalur - satu klik untuk macOS.
#
# Klik dua kali di Finder. Terminal terbuka dan menjalankan seluruh alur:
#   1. cek dependency (git, node, python, postgresql), pasang yang kurang
#   2. unduh kedua repository: backend dan frontend
#   3. pasang dependency proyek (venv Python, npm ci untuk API dan aplikasi)
#   4. isi database dengan data uji
#   5. jalankan API dan aplikasi, keduanya di lingkup lokal
#   6. tampilkan alamat aplikasi beserta akun untuk masuk
#
# Hasil akhir: aplikasi di http://127.0.0.1:3000, API di http://127.0.0.1:4000.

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
  say "  macOS: xcode-select --install"
  printf '\n  Tekan Enter untuk menutup.\n'
  read -r _
  exit 1
fi

mkdir -p "$WORKDIR"

# Both repositories are downloaded here, so whoever runs this never clones anything
# by hand. An existing clone is updated instead of duplicated.
fetch_repo() {
  local repo=$1 dir=$2 name=$3
  if [ -d "$dir/.git" ]; then
    say "$name sudah ada, memperbarui..."
    git -C "$dir" fetch --quiet origin || say "  tidak bisa menghubungi origin; memakai yang ada di disk"
    git -C "$dir" pull --ff-only --quiet || say "  tidak bisa fast-forward; memakai yang ada di disk"
  else
    say "mengunduh $name..."
    if ! git clone --quiet "$repo" "$dir"; then
      printf '\n  Gagal mengunduh %s. Periksa koneksi internet, lalu jalankan lagi.\n\n' "$name"
      printf '  Tekan Enter untuk menutup.\n'
      read -r _
      exit 1
    fi
  fi
}

fetch_repo "$BACKEND_REPO" "$BACKEND_DIR" "backend"
fetch_repo "$FRONTEND_REPO" "$FRONTEND_DIR" "frontend"

# The backend's bootstrap does the rest: dependency check, install, database, then
# starting both servers with the frontend pointed at the local API.
if [ ! -f "$BACKEND_DIR/scripts/bootstrap.sh" ]; then
  printf '\n  scripts/bootstrap.sh tidak ditemukan di %s\n' "$BACKEND_DIR"
  printf '  Repository backend tampaknya tidak lengkap.\n\n'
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
