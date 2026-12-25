#!/bin/bash
set -euo pipefail
ulimit -c 0
root=$(realpath "$1")
lib=$(realpath "$2")
cc=$3
engine=${4:-./yabasanshiro}
"$cc" -Wall -Werror -O2 -std=c++17 test-display.cpp -o test-display
qemu-aarch64 -cpu cortex-a53 -L "$root" ./test-display
cmd=(qemu-aarch64 -cpu cortex-a53 -L "$root" "$root/lib/ld-linux-aarch64.so.1" --inhibit-cache --library-path "$lib:$root/usr/lib:$root/lib")
"${cmd[@]}" --list "$engine" | grep -F "libSDL2-2.0.so.0 => $lib/libSDL2-2.0.so.0 "
"${cmd[@]}" "$engine" --version |grep -F 'YabaSanshiro version 1.6.4'
h=$(mktemp -d)
trap 'rmdir "$h"' EXIT
for model in retroid-duo retroid-duo-lite-plus duolite;do
    rc=0
    env -i HOME="$h" PATH="$PATH" BANANA_BOARD="$model" BANANA_SM7750_SA_TOP_LEASE="$model" \
        BANANA_TOP=DSI-1 BANANA_BOTTOM=DSI-2 BANANA_TOP_ROTATION=270 BANANA_SYSTEM=saturn \
        BANANA_SATURN_SM7750_NATIVE=1 BANANA_SATURN_OWNER_TEST=1 \
        BANANA_SATURN_OWNER_TEST_SESSION=sm7750-pirry-owner-test-v1 \
        SDL_BANANA_PANELS=top SDL_BANANA_TOP=DSI-1 SDL_VIDEODRIVER=offscreen \
        timeout 10 "${cmd[@]}" "$engine" -i "$h/fixture.iso" 2>"$model.log" || rc=$?
    test "$rc" = 78
    grep -F 'immutable SM7750 markers' "$model.log"
    test -z "$(ls -A "$h")"
done
echo 'PASS unqualified launches stopped before storage'
