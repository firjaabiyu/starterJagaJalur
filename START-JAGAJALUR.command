#!/bin/sh
# macOS: double-click. First time, if macOS blocks it: System Settings > Privacy & Security >
# "Open Anyway", or in Terminal: sh START-JAGAJALUR.command
cd "$(dirname "$0")" || exit 1
xattr -dr com.apple.quarantine . 2>/dev/null || true
sh tools/bootstrap.sh "$@"
rc=$?
printf '\nTekan Enter untuk menutup jendela ini (JagaJalur tetap berjalan).'; read -r _
exit $rc
