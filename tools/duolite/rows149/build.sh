#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
ps2=$(realpath "$here/../../duo-sa/ps2")
work=$1
out=$(realpath ../lite-734*/work/out)
board=$(realpath "$here/../../../buildroot/board/duolite")
cache=/mnt/g/Duo-Front-raw-cache18/rows149
mkdir "$work"/{lite,front} "$work/lite/obj"
ln -s "$PWD/horizontal59" "$work/horizontal59"
cp -a ui142/{src,build.py,rnds,third_party} "$work/lite/"
cp ui142/final/{input,carts,sound-a1}.o "$work/lite/obj/"
python3 -B "$ps2/ready143/apply.py" "$work/lite/src" lite
cp "$ps2/release145/ps2-release.h" "$work/lite/src/"
cp -a bf140/{src,Makefile,build} "$work/front/"
cp "$board"/fbneo-dual-{picture,transport}.h "$work/lite/src/"
cmp "$work/lite/src/fbneo-dual-transport.h" "$work/front/src/fbneo-dual-transport.h"
for dir in lite front;do python3 -B "$here/render.py" "$work/$dir/src/fbneo-dual-picture.h";done
touch "$work/front/src/kms.c"
rev=1e087ab262b0eacf093eb20a7061b620ce7d7e43
inc=$(realpath "$out"/host/aarch64*/sysroot/usr/include/libdrm)
make -C "$work/front" device OUT=build/target CC="$out/host/bin/aarch64-linux-gcc" AR="$out/host/bin/aarch64-linux-ar" A55_CFLAGS="-D_LARGEFILE_SOURCE -D_LARGEFILE64_SOURCE -D_FILE_OFFSET_BITS=64 -O2 -g0 -D_FORTIFY_SOURCE=1 -mcpu=cortex-a73 -O2" A55_DRM_CFLAGS="-I$inc" VERSION="$rev"
"$out/host/bin/aarch64-linux-strip" -R .comment -o "$work/front"/bananafront "$work/front"/build/target/bananafront
(cd "$work/lite";python3 -B build.py "$PWD/obj")
for bin in "$work/lite/banana-ui" "$work/front/bananafront";do
    grep -aq 'duolite-fbneo-portrait-lab-v1' "$bin"
    if grep -aq 'duolite-fbneo-dual-qualified' "$bin";then exit 1;fi
    sha256sum "$bin"
done
mkdir "$cache"
cp "$work/lite/banana-ui" "$work/front/bananafront" "$cache/"
