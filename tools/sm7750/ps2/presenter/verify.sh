#!/bin/bash
set -euo pipefail
r=$(realpath "$1")
export QEMU_LD_PREFIX="$r"
args=(-cpu cortex-a53 -E LD_LIBRARY_PATH="$PWD:$r/usr/lib:$r/lib")
qemu-aarch64 "${args[@]}" "$r/lib/ld-linux-aarch64.so.1" --list ./presenter | grep -F "libSDL2-2.0.so.0 => $PWD/libSDL2-2.0.so.0 "
for size in 640x360 960x540 0x0;do
 rc=0
 BANANA_OWNER_ARMSX2_OUTPUT="$size" timeout 5 qemu-aarch64 "${args[@]}" ./presenter || rc=$?
 [ "$rc" -eq 69 ]
done
echo 'PASS missing session refused'
