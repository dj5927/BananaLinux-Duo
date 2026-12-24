#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Buildroot-target frontend command adapter for exact staged developer source.
# No downloads, copying of original artwork/fonts/probe/firmware, install or runtime.
# A full vetted source stage and target sysroot remain prerequisites.
set -euo pipefail
[[ $# == 2 ]] || { echo 'usage: build-frontend.sh STAGED_SOURCE DONOR_DUOLITE_SOURCE' >&2; exit 64; }
stage=$(realpath -e "$1");profile=$(realpath -e "$2")
: "${TARGET_CC:?target compiler required}" "${TARGET_CXX:?target compiler required}"
: "${PKG_CONFIG:?target pkg-config wrapper required}"
: "${TARGET_SYSROOT:?target sysroot required}"
# Fail closed rather than fall through to Ubuntu host development files.
[[ $TARGET_CC = /* && $TARGET_CXX = /* && $PKG_CONFIG = /* && $TARGET_SYSROOT = /* ]]
[[ -x $TARGET_CC && -x $TARGET_CXX && -x $PKG_CONFIG && -d $TARGET_SYSROOT/usr/include ]]
export PKG_CONFIG_SYSROOT_DIR=$TARGET_SYSROOT
export PKG_CONFIG_LIBDIR=$TARGET_SYSROOT/usr/lib/pkgconfig:$TARGET_SYSROOT/usr/share/pkgconfig
unset PKG_CONFIG_PATH CPATH CPLUS_INCLUDE_PATH C_INCLUDE_PATH LIBRARY_PATH
cd "$stage"
for p in standalone/play-card/{keyboard,card,rooms}.cpp standalone/library.cpp          standalone/vendor/rom3ds_icon.cpp banana/ui/src/{kms,colors,input}.cpp          banana/ui/rnds/RndsRaster.cpp standalone/r25.2/cia/peel-cia.c          front/peel.c zest/light/framegen.c "$profile/duo-gl.c"          "$profile/duo-display.h" "$profile/duo-paths.h"; do
    [[ -f $p ]] || { echo "missing vetted frontend source: $p" >&2; exit 78; }
done
[[ -d build/zest && -d core/externals/xxHash && -d core/externals/libretro-common/libretro-common/include ]]
read -ra cflags <<<"$("$PKG_CONFIG" --cflags freetype2 libdrm libpng libzstd alsa glesv2)"
read -ra libs <<<"$("$PKG_CONFIG" --libs freetype2 libdrm libpng libzstd alsa glesv2)"
read -ra extra_c <<<"${TARGET_CFLAGS:-}";read -ra extra_cxx <<<"${TARGET_CXXFLAGS:-}"
read -ra extra_ld <<<"${TARGET_LDFLAGS:-}"
cpu=(--sysroot="$TARGET_SYSROOT" -DPEEL_DUOLITE -DPEEL_DISPLAY_CONFIG='"duo-display.h"'
     -DPEEL_PATH_CONFIG='"duo-paths.h"' -I"$profile" -march=armv8-a -mtune=cortex-a73 -mno-outline-atomics)
cxx=("$TARGET_CXX" "${extra_cxx[@]}" "${cpu[@]}" -Os -Wall -Wextra)
cc=("$TARGET_CC" "${extra_c[@]}" "${cpu[@]}" -O2 -Wall)
mkdir -p build
"${cxx[@]}" "${cflags[@]}" -std=c++20 -Icore/src -Icore/externals/fmt/include     -Icore/externals/xxHash -c standalone/play-card/keyboard.cpp -o build/keyboard.o
"${cxx[@]}" "${cflags[@]}" -std=c++17 -Ibanana/ui -Icore/externals/xxHash     standalone/library.cpp build/keyboard.o standalone/vendor/rom3ds_icon.cpp     banana/ui/src/{kms,colors,input}.cpp banana/ui/rnds/RndsRaster.cpp     "${extra_ld[@]}" "${libs[@]}" -pthread -ldl -Wl,--no-undefined -o build/library
"${cc[@]}" -Istandalone/include standalone/r25.2/cia/peel-cia.c     "${extra_ld[@]}" -Wl,--no-undefined -o build/peel-cia
"${cxx[@]}" "${cflags[@]}" -std=c++17 -c standalone/play-card/card.cpp -o build/card.o
"${cxx[@]}" "${cflags[@]}" -std=c++17 -Icore/externals -c standalone/play-card/rooms.cpp -o build/rooms.o
"${cc[@]}" "${cflags[@]}" -Istandalone/play-card -Izest -Ibuild/zest     -Icore/externals/libretro-common/libretro-common/include -Icore/externals/xxHash     -isystem mesa/include front/peel.c zest/light/framegen.c "$profile/duo-gl.c"     build/{card,rooms,keyboard}.o     "${extra_ld[@]}" "${libs[@]}" -ldl -lm -pthread -lstdc++ -Wl,--no-undefined     -Wl,--export-dynamic-symbol=peel_vk_scanout_acquire_v2,--export-dynamic-symbol=peel_vk_scanout_submit_v2     -Wl,--export-dynamic-symbol=peel_vk_overlay_v1,--export-dynamic-symbol=peel_vk_failed_v1 -o build/peel
# ELF type, no RPATH, actual NEEDED/provider and source/legal closure checks
# must run in the outer package-only gate before these files are accepted.
