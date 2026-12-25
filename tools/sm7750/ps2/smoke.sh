#!/bin/bash
set -eu
ulimit -c 0
r=$(realpath "$1")
bin=$(realpath "$2")
lib="$r/usr/lib/banana/offline-abi/armsx2-sdl"
run() {
 timeout 12 qemu-aarch64 -cpu cortex-a53 -L "$r" -E LD_LIBRARY_PATH="$lib:$r/usr/lib:$r/lib" "$bin" "$@"
}
run --version 2>&1 | grep -F "PCSX2 SDL frontend source-28dba6071d25398032d830eda9ce3f675ac0e645"
for size in 640x360 960x540 1920x1080;do
 rc=0
 msg=$(BANANA_OWNER_ARMSX2_OUTPUT=$size BANANA_OWNER_ARMSX2_HEADLESS=sm7750-headless-v1 run --headless "$size" /nonexistent.iso 2>&1) || rc=$?
 [ "$rc" = 1 ] && [ "$msg" = "ARMSX2 source/link qualification only; runtime is not admitted." ] || exit 1
 echo "$size rc=$rc"
done
