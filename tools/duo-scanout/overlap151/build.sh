#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
out=$(mktemp -d /dev/shm/overlap151.XXXXXXXX)
trap 'rm -rf "$out"' EXIT
cache=/mnt/g/Duo-Front-raw-cache18/overlap151b
mkdir -p "$cache"
test ! -e "$cache/dc.so" && test ! -e "$cache/sat.so" || exit 1
for family in dc sat;do
 tree=$out/$family
 cp -a "portrait135/$family" "$tree"
 python3 -B "$here/apply.py" "$tree"
 unshare -m --propagation private bash -ec 'mount --bind "$1" "$2";make -C "$2" -j2 build/libSDL2.la' bash "$tree" "$PWD/portrait135/$family"
 lib="$tree/build/.libs/libSDL2-2.0.so.0"
 grep -aq 'BANANA_OVERLAP151' "$lib"
 cp "$lib" "$cache/$family.so"
 sha256sum "$cache/$family.so"
done
