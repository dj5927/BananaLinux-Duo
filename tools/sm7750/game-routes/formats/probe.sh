#!/bin/bash
# Use trusted private roots only. Each QEMU process loads one core and exits.
set -euo pipefail
ulimit -c 0
src=$(realpath "$(dirname "$0")")
tmp=$(mktemp -d /dev/shm/retro-info-XXXXXX)
trap 'rm -f "$tmp/probe"; rmdir "$tmp"' EXIT
TMPDIR="$tmp" "$CC" -O2 -Wall -Werror "$src/probe.c" -ldl -o "$tmp/probe"
for model in sm lite; do
    r=$(realpath "$1")
    shift
    test "$r" != /
    for core in "$r"/usr/lib/libretro/*_libretro.so; do
        test -f "$core" && test ! -L "$core" || exit 1
        printf '%s\t' "$(basename "$core" _libretro.so)"
        timeout 10 qemu-aarch64 -cpu cortex-a53 -L "$r" -E LD_LIBRARY_PATH="$r/usr/lib:$r/lib" "$tmp/probe" "$core"
    done >"$model.tsv"
    test "$(wc -l <"$model.tsv")" -eq 21
done
