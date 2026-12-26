#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
mkdir -p portrait135
for engine in sat dc;do
    tree=portrait135/$engine
    test ! -e "$tree"
    cp -a "perf-satdc/$engine" "$tree"
    python3 -B "$here/stage.py" "$tree"
    make -C "$tree" -j2 build/libSDL2.la >"$tree.build" 2>&1
    lib="$tree/build/.libs/libSDL2-2.0.so.0"
    readelf -d "$lib" >"$tree.needed"
    grep -q libEGL "$tree.needed"
    grep -q libGLESv2 "$tree.needed"
    grep -aq 'portrait135: imported both upper' "$lib"
    grep -aq 'portrait135: stopped upper' "$lib"
    sha256sum "$lib"
done
