#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
out=$(mktemp -d /dev/shm/flip152.XXXXXXXX)
trap 'rm -rf "$out"' EXIT
cache=/mnt/g/Duo-Front-raw-cache18/pairs179
mkdir -p "$cache"
test ! -e "$cache/dc.so" && test ! -e "$cache/sat.so" || exit 1
for family in dc sat;do
 tree=$out/$family
 cp -a "portrait135/$family" "$tree"
 python3 -B "$here/../flip152/apply.py" "$tree"
 python3 -B "$here/../strip166/apply.py" "$tree/src/video/dummy"
 python3 -B "$here/apply.py" "$tree/src/video/dummy"
 unshare -m --propagation private bash -ec 'mount --bind "$1" "$2";make -C "$2" -j2 build/libSDL2.la' bash "$tree" "$PWD/portrait135/$family"
 lib="$tree/build/.libs/libSDL2-2.0.so.0"
 grep -aq 'duo-flip submitted' "$lib"
 if cmp -s "$lib" "$cache/../strip166/$family.so";then exit 1;fi
 cp "$lib" "$cache/$family.so"
 sha256sum "$cache/$family.so"
done
