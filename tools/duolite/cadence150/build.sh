#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
work=$(mktemp -d /dev/shm/front150.XXXXXXXX)
trap 'rm -rf "$work"' EXIT
mkdir "$work/front"
cp -a bf140/{src,Makefile,build} "$work/front/"
python3 -B "$here/../rows149/render.py" "$work/front/src/fbneo-dual-picture.h"
python3 -B "$here/apply.py" "$work/front/src"
out=$(realpath ../lite-734*/work/out)
rev=1e087ab262b0eacf093eb20a7061b620ce7d7e43
inc=$(realpath "$out"/host/aarch64*/sysroot/usr/include/libdrm)
make -C "$work/front" device OUT=build/target CC="$out/host/bin/aarch64-linux-gcc" AR="$out/host/bin/aarch64-linux-ar" A55_CFLAGS="-D_LARGEFILE_SOURCE -D_LARGEFILE64_SOURCE -D_FILE_OFFSET_BITS=64 -O2 -g0 -D_FORTIFY_SOURCE=1 -mcpu=cortex-a73 -O2" A55_DRM_CFLAGS="-I$inc" VERSION="$rev"
"$out/host/bin/aarch64-linux-strip" -R .comment -o "$work/front"/bananafront "$work/front"/build/target/bananafront
bin="$work/front/bananafront"
grep -aq 'duolite-fbneo-portrait-lab-v1' "$bin"
if grep -aq 'duolite-fbneo-dual-qualified' "$bin";then exit 1;fi
cache=/mnt/g/Duo-Front-raw-cache18/cadence150
mkdir "$cache"
cp "$bin" "$cache/"
sha256sum "$cache/bananafront"
