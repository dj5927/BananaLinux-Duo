#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d /dev/shm/pairs179.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT
cc=$(echo ../lite-734*/work/out/host/bin/aarch64-linux-gcc)
cmp portrait135/{dc,sat}/src/video/dummy/duolite-neon.h
cp portrait135/dc/src/video/dummy/duolite-neon.h "$tmp/"
python3 -B "$here/../strip166/apply.py" "$tmp"
cp "$tmp/duolite-neon.h" "$tmp/original.h"
python3 -B "$here/apply.py" "$tmp"
cp "$here/../test-neon.c" "$tmp/"
for src in "$tmp/test-neon.c" "$here/../strip166/compare.c";do
    "$cc" -O3 -Wall -Wextra -Werror -static -I"$tmp" "$src" -o "$tmp/test"
    qemu-aarch64 -cpu cortex-a53 "$tmp/test"
done
for h in original duolite-neon;do
    echo "#include \"$h.h\"" >"$tmp/kernel.c"
    echo 'int run(void *o, const void *i,int bgra){return duo_lite_rotate(o,4320,1080,1920,i,3840,960,540,1,bgra);}' >>"$tmp/kernel.c"
    "$cc" -O3 -mcpu=cortex-a73 -S "$tmp/kernel.c" -o "$tmp/$h.s"
    echo "$h"
    grep -Ec '^[[:space:]]+(zip1|zip2|trn1|trn2)' "$tmp/$h.s"
done
for h in original duolite-neon;do
    awk '/^[[:space:]]+[a-z]/{print $1}' "$tmp/$h.s" | sort | uniq -c >"$tmp/$h.count"
    grep -vE ' zip[12]$' "$tmp/$h.count" >"$tmp/$h.other"
done
cmp "$tmp/original.other" "$tmp/duolite-neon.other"
grep -Eq '^ *16 zip1$' "$tmp/original.count"
grep -Eq '^ *16 zip2$' "$tmp/original.count"
grep -Eq '^ *12 zip1$' "$tmp/duolite-neon.count"
grep -Eq '^ *12 zip2$' "$tmp/duolite-neon.count"
echo PASS179
