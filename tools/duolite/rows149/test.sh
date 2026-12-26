#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d /dev/shm/pixel149.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT
cp bf140/src/fbneo-dual-picture.h "$tmp/old.h"
cp "$tmp/old.h" "$tmp/new.h"
python3 -B "$here/render.py" "$tmp/new.h"
sed -n '/^static inline bool duo_fbneo_draw/,$p' "$tmp/new.h" | sed '1s/duo_fbneo_draw/candidate/;$d' >"$tmp/new.inc"
args=(-std=gnu11 -O2 -Wall -Werror -I"$tmp" "$here/pixels.c")
gcc "${args[@]}" -o "$tmp/native"
"$tmp/native"
out=$(realpath ../lite-734*/work/out)
"$out/host/bin/aarch64-linux-gcc" "${args[@]}" -mcpu=cortex-a73 -static -o "$tmp/arm"
qemu-aarch64 -cpu cortex-a53 "$tmp/arm"
gcc "${args[@]}" -O1 -fsanitize=address,undefined -fno-sanitize-recover=all -no-pie -o "$tmp/sanitized"
"$tmp/sanitized"
