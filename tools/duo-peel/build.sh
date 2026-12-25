#!/usr/bin/env bash
# Local only. Read the developer source from issue 1, never the packaged executables.
set -euo pipefail
test "$#" = 5 || { echo "usage: $0 ALPHA04_PART2 BASE_TAR BUILDROOT_HOST LITE_ROOT NEW_DIRECTORY" >&2; exit 2; }
attachment=$(realpath -e "$1")
base_tar=$(realpath -e "$2")
H=$(realpath -e "$3")
r=$(realpath -e "$4")
test "$(cat "$r/etc/banana/board")" = duolite
mkdir "$5"
cd "$5"
check() { printf '%s  %s\n' "$1" "$2" | sha256sum -c -; }
check 4439a3d16fabb72188ec35530f0245613d716c691e31b95ac839c056d16e6fa7 "$attachment"
check 5a3d09b866f3db5ff977f45cba433994964ba39c40b3e7e1dc040b5208bad4e7 "$base_tar"
unzip -p "$attachment" Peel-DuoLite-Alpha-04-source.tar.gz >source.tar.gz
check b1de3e16b0cac4798035a05358a2ec74316898f32dcf5af15d6b45cfc66824d9 source.tar.gz
mkdir src base cache
tar xzf source.tar.gz --strip-components=1 -C src
tar --warning=no-timestamp -xzf "$base_tar" -C base
ln -s "$base_tar" cache/peel-source-v0.2.10
bash src/platforms/duolite/build.sh cache unused.zip --inputs-only
mkdir -p wrap
for n in gcc g++ strip readelf gcc-ar gcc-ranlib ar ranlib; do printf '#!/bin/sh\nexec "%s/bin/aarch64-linux-%s" "$@"\n' "$H" "$n" >"wrap/aarch64-linux-gnu-$n";chmod +x "wrap/aarch64-linux-gnu-$n";done
export PATH="$PWD/wrap:$PATH" PEEL_PGO=0 PEEL_CONFIGURE_ONLY=0 JOBS=4
sed -i "s|-mcpu=cortex-a55|-march=armv8-a -mtune=cortex-a73 -mno-outline-atomics|g;s|/usr/aarch64-linux-gnu|$H/aarch64-buildroot-linux-gnu/sysroot|g" base/r22/{aarch64.cmake,rt11-build-command.json}
bash src/test-device/state/build-core.sh base cores --duolite
(
S="$H/aarch64-buildroot-linux-gnu/sysroot"
export PATH="$PWD/wrap:$H/bin:$PATH" PKG_CONFIG_SYSROOT_DIR="$S" PKG_CONFIG_LIBDIR="$S/usr/lib/pkgconfig:$S/usr/share/pkgconfig" GLES_LIBDIR="$S/usr/lib"
here=$PWD/src/platforms/duolite
test -d app || python3 -B "$here/stage.py" src/test-device base cache app
sed -e '/^export PATH=/d' -e '/^here=/d' -e '/^export PKG_CONFIG_LIBDIR=/d' -e "s|/usr/lib/aarch64-linux-gnu|$S/usr/lib|g" "$here/frontend.sh" >front.sh
sed -i 's/-l:libzstd.a/-lzstd/' front.sh;sed -i "s|-isystem /usr/include |-isystem $S/usr/include |g;s|-isystem /usr/include/|-isystem $S/usr/include/|g" front.sh;cd app; source ../front.sh;echo FRONT-PASS
)
here=$PWD/src/platforms/duolite
sed -e '/^here=/d' -e "s|/usr/aarch64-linux-gnu|$r|g;s|/usr/lib/aarch64-linux-gnu|$r/usr/lib:$r/lib|g" "$here/verify.sh" >local-verify.sh
export PEEL_PROBE=1
unset GLES_LIBDIR
(set -- app base cores; source local-verify.sh)
python3 -B "$here/app-package.py" app base cache cores/azahar_libretro.so cores/azahar_vulkan_libretro.so local.zip
