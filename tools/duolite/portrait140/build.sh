#!/bin/bash
# Isolated Lite lab. Do not generate any hardware qualification receipt.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
unshare -m --propagation private bash "$here/check.sh"
out=$(realpath ../lite-734*/work/out)
rev=1e087ab262b0eacf093eb20a7061b620ce7d7e43
src=../lite-bf-refresh-timing-7343c6-20261225/source
mkdir bf140 ui140 ui140/obj
cp -a "$src"/{Makefile,src,build} bf140/
cp -a lite137-release/{src,rnds,third_party,build.py} ui140/
cp lite137-release/obj/{carts,input,settings_gamepanel,sound-a1}.o ui140/obj/
sha256sum -c <<'SUMS'
2ad0af060ee721bf04230921f0d4dd68ba405499de51431e75c61d2ac754b608  bf140/src/kms.c
55f671165f4570ee5b59f1f3ae5e6a528a16fb3fd35a563f5ad19fd622763603  ui140/src/duo-fbneo-owner.h
65159e98a5ab2b21a29ad3633e4b707a23f786d1f7a6a6dee229d0436a09ed53  ui140/src/main.cpp
SUMS
inc=$(realpath "$out"/host/aarch64*/sysroot/usr/include/libdrm)
compile_front() {
make -C bf140 device OUT=build/target CC="$out/host/bin/aarch64-linux-gcc" AR="$out/host/bin/aarch64-linux-ar" A55_CFLAGS="-D_LARGEFILE_SOURCE -D_LARGEFILE64_SOURCE -D_FILE_OFFSET_BITS=64 -O2 -g0 -D_FORTIFY_SOURCE=1 -mcpu=cortex-a73 -O2" A55_DRM_CFLAGS="-I$inc" VERSION="$rev"
"$out/host/bin/aarch64-linux-strip" -R .comment -o bf140/bananafront bf140/build/target/bananafront
}
touch bf140/src/kms.c
compile_front
echo "dfcce1c9204cc6a28bf0eefe9adde70a895cec8d247b7f5c807c7a9943304841  bf140/bananafront" | sha256sum -c -
sed -i 's/duolite-fbneo-dual-qualified/duolite-fbneo-portrait-lab/g;s/duolite-fbneo-dual-owner-v2/duolite-fbneo-portrait-lab-v1/g' bf140/src/kms.c ui140/src/duo-fbneo-owner.h
compile_front
(cd ui140;python3 -B build.py "$PWD/obj")
for f in ui140/banana-ui bf140/bananafront;do
    grep -aq 'duolite-fbneo-portrait-lab-v1' "$f"
    if grep -aq 'duolite-fbneo-dual-qualified' "$f";then exit 1;fi
    sha256sum "$f"
done
