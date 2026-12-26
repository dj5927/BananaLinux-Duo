#!/bin/bash
set -euo pipefail
export TMPDIR=/dev/shm
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cmp portrait135/{dc,sat}/src/video/dummy/duolite-neon.h
cp portrait135/dc/src/video/dummy/duolite-neon.h "$tmp/"
cp "$tmp/duolite-neon.h" "$tmp/original.h"
python3 -B "$here/apply.py" "$tmp"
cp "$here/../test-neon.c" "$tmp/"
for src in "$tmp/test-neon.c" "$here/compare.c";do
    ../lite-734*/work/out/host/bin/aarch64-linux-gcc -O3 -Wall -Wextra -Werror -static -I"$tmp" "$src" -o "$tmp/test"
    qemu-aarch64 -cpu cortex-a53 "$tmp/test"
done
for header in "$tmp/"{original,duolite-neon}.h;do
    sed -i '/uint32x4_t v = vreinterpretq_u32_u8(vld1q_u8(src));/i\    trace(src);' "$header"
done
../lite-734*/work/out/host/bin/aarch64-linux-gcc -O2 -Wall -Wextra -Werror -static -I"$tmp" "$here/cache.c" -o "$tmp/cache"
qemu-aarch64 -cpu cortex-a53 "$tmp/cache"
