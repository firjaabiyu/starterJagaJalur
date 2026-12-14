#!/bin/sh
# Linux (and macOS Terminal): bash START-JAGAJALUR.sh   |   stop: sh START-JAGAJALUR.sh stop
cd "$(dirname "$0")" || exit 1
sh tools/bootstrap.sh "$@"
rc=$?
if [ -t 0 ] && [ "${1:-}" != "stop" ]; then printf '\nTekan Enter untuk menutup jendela ini (JagaJalur tetap berjalan).'; read -r _; fi
exit $rc
