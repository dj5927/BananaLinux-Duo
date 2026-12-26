#!/bin/bash
set -euo pipefail
here=$(realpath "$(dirname "$0")")
export TMPDIR=/dev/shm
work=$(mktemp -d)
mkdir "$work"/{lite,shared}
trap 'umount "$work/shared" && umount "$work/lite" && rm -rf "$work"' EXIT
mount -t squashfs -o loop,ro,nodev,nosuid "$1" "$work/lite"
mount -t squashfs -o loop,ro,nodev,nosuid "$2" "$work/shared"
bash "$here/../evdev/run106.sh" "$work/lite" ./banana-ui "$work/out" "$3" "$work/shared"
test "$(grep -l 'PASS PS2 disconnect while F held pending pause' "$work"/out/*/result.log | wc -l)" = 12
echo PASS-RECONNECT121
