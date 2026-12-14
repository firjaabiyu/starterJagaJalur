#!/bin/sh
cd "$(dirname "$0")" || exit 1
if [ -x .jagajalur/env/bin/python ]; then .jagajalur/env/bin/python tools/jagajalur.py stop
else echo "JagaJalur belum pernah dijalankan di folder ini."; fi
printf '\nTekan Enter untuk menutup.'; read -r _
