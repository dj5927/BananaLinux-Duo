#!/bin/bash
# For trusted workspaces and private, read-only SquashFS roots.
set -euo pipefail
here=$(realpath "$(dirname "$0")")
tmp=$(mktemp -d /dev/shm/check122-XXXXXX)
mkdir "$tmp/base" "$tmp/new"
trap 'for d in new base;do if mountpoint -q "$tmp/$d";then umount "$tmp/$d" || exit 1;fi;done;rm -rf "$tmp"' EXIT
mount -t squashfs -o ro,loop,nodev,nosuid "$2" "$tmp/new"
mount -t squashfs -o ro,loop,nodev,nosuid "$3" "$tmp/base"
r=$tmp/new
bash "$here/check.sh" "$1" "$r" "$tmp/base" "$D/perf-satdc"
if [[ $1 == lite ]];then
    bin=$(realpath "$D"/../lite-734*/work/out/host/bin)
    entry=$P/tools/duo-sa/flycast105
    cmp "$r/usr/bin/banana-ui" "$D/pad121/banana-ui"
else
    bin=$(realpath "$D"/../sm-full-sa-local-lock-v3-plan*/out/host/bin)
    entry=$P/tools/sm7750/dc115
    cmp "$r/usr/bin/banana-ui" "$D/sm121/direct"
fi
bash "$entry/test-entry.sh" "$r"
scan=$P/tools/duo-scanout
"$bin/aarch64-linux-g++" -std=c++17 -O2 "$scan/satdc/test-window.cpp" -o "$tmp/window"
qemu-aarch64 -cpu cortex-a53 -L "$r" "$tmp/window"
for name in sat dc;do
    path=$name
    if [[ $1 == sm ]];then path=shared/sdl;fi
    h=$D/perf-satdc/$path/src/video/dummy
    cp "$scan/test-neon.c" "$tmp/full.c"
    cp "$scan/saturn/test-saturn.c" "$tmp/half.c"
    if [[ $1 == lite ]];then
        sed -i 's/#include "saturn-2x.h"/#include "duolite-neon.h"\n#define saturn_expand(o,p,w,h,i,q,x,y,b) duo_lite_rotate(o,p,w,h,i,q,x,y,1,b)/' "$tmp/half.c"
    fi
    for size in full half;do
        "$bin/aarch64-linux-gcc" -O2 -I"$h" "$tmp/$size.c" -o "$tmp/$size"
        qemu-aarch64 -cpu cortex-a53 -L "$r" "$tmp/$size"
    done
done
python3 -B "$here/tree.py" "$1" "$tmp/base" "$r" "$D"
echo PASS-READBACK122-"$1"
