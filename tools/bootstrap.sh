#!/bin/sh
# macOS and Linux: put Python 3.12, Node 24, PostgreSQL and PostGIS into
# .jagajalur/env (conda-forge, no admin rights, nothing outside this folder), then
# hand over to tools/jagajalur.py. micromamba is pinned by version and SHA-256.
set -eu
HERE=$(cd "$(dirname "$0")/.." && pwd)
JJ="$HERE/.jagajalur"
MM="$JJ/bin/micromamba"
mkdir -p "$JJ/bin" "$JJ/logs"

case "$(uname -s)/$(uname -m)" in
  Linux/x86_64)          PLAT=linux-64;      SHA=9a97976244929bbae28fb1fae504e74a3e7e6d1932870e3a03321f01b7fbd07b ;;
  Linux/aarch64|Linux/arm64) PLAT=linux-aarch64; SHA=890bc4906e6ab17f1b393f0da21547f75e000078e573a156316ec925b92a4a4c ;;
  Darwin/x86_64)         PLAT=osx-64;        SHA=17b20c4271d65c030a5c86788f5ca86eb575187209f626edabdb8c6a875c6838 ;;
  Darwin/arm64)          PLAT=osx-arm64;     SHA=acef4eaab19ec2174ad5a449e5aad981ca326270db819502ff096a92fc31caa6 ;;
  *) echo "  STOP  Sistem ini belum didukung: $(uname -s) $(uname -m)"; exit 1 ;;
esac

sha256() {
  if command -v sha256sum >/dev/null 2>&1; then sha256sum "$1" | cut -d' ' -f1
  else shasum -a 256 "$1" | cut -d' ' -f1; fi
}
fetch() {
  if command -v curl >/dev/null 2>&1; then curl -fsSL --retry 3 -o "$2" "$1"
  else wget -q -O "$2" "$1"; fi
}

if [ ! -x "$MM" ]; then
  echo "  ..    mengunduh micromamba 2.10.0 ($PLAT)"
  tmp="$JJ/micromamba.tar.bz2"
  fetch "https://conda.anaconda.org/conda-forge/$PLAT/micromamba-2.10.0-0.tar.bz2" "$tmp" \
    || { echo "  STOP  Gagal mengunduh micromamba. Periksa koneksi internet."; exit 1; }
  [ "$(sha256 "$tmp")" = "$SHA" ] || { echo "  STOP  Checksum micromamba tidak cocok."; rm -f "$tmp"; exit 1; }
  tar -xjf "$tmp" -C "$JJ" bin/micromamba
  rm -f "$tmp"
fi

SPEC="python=3.12 nodejs=24 postgresql>=17,<19 postgis>=3.5"
if [ ! -x "$JJ/env/bin/python" ] || [ ! -x "$JJ/env/bin/pg_ctl" ] || [ "$(cat "$JJ/env.spec" 2>/dev/null)" != "$SPEC" ]; then
  echo "  ..    memasang Python, Node, PostgreSQL dan PostGIS ke folder ini (sekali, 1-5 menit)"
  rm -rf "$JJ/env"
  MAMBA_ROOT_PREFIX="$JJ/mamba" "$MM" create -y -q -p "$JJ/env" -c conda-forge --override-channels \
    "python=3.12" "nodejs=24" "postgresql>=17,<19" "postgis>=3.5" \
    || { echo "  STOP  Gagal memasang alat. Periksa koneksi internet, lalu jalankan lagi."; exit 1; }
  MAMBA_ROOT_PREFIX="$JJ/mamba" "$MM" clean -a -y -q >/dev/null 2>&1 || true
  printf '%s\n' "$SPEC" > "$JJ/env.spec"
fi

exec "$JJ/env/bin/python" "$HERE/tools/jagajalur.py" "$@"
