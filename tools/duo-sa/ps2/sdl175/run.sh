#!/bin/bash
set -euo pipefail
ulimit -c 0
export TMPDIR=/dev/shm
here=$(dirname "$(realpath "$0")")
src=$(realpath "$here/../../../sm7750/ps2/input98")
tmp=$(mktemp -d)
mkdir "$tmp/root"
trap 'if mountpoint -q "$tmp/root";then umount "$tmp/root" || exit 1;fi;rm -rf "$tmp"' EXIT
cmp "$src/menu-pad.h" lite98/ps2/menu-pad.h
cmp "$src/menu-pad.h" ps98/final/menu-pad.h
cp "$src/menu-pad.h" "$tmp/"
sed '/^int main()/,$d' "$src/test-pad.cpp" >"$tmp/test-pad.cpp"
cat "$here/virtual.inc" >>"$tmp/test-pad.cpp"
sed -e '/^sp.run(.*qemu/d' -e "s|exe.with_suffix('.o'),'-o'|exe.with_suffix('.o'),'-lSDL3','-o'|" "$src/test-pad.py" >"$tmp/build.py"
out=$(realpath ../lite-734*/work/out)
(cd "$tmp";python3 -B build.py "$out")
for target in owner-gpu-test sm7750-ps2-test;do
    image=sm169/A.sqfs
    if [[ $target == owner-gpu-test ]];then image=/mnt/g/Duo-Front-raw-cache18/root-Route170.squashfs;fi
    mount -t squashfs -o loop,ro,nosuid,nodev "$image" "$tmp/root"
    lib="$tmp/root/usr/lib/banana/$target"
    sha256sum "$lib/libSDL3.so.0"
    SDL_JOYSTICK_HIDAPI=0 SDL_VIDEODRIVER=dummy timeout 30 qemu-aarch64 -cpu cortex-a53 -L "$tmp/root" -E LD_LIBRARY_PATH="$lib" "$tmp/test-pad98"
    umount "$tmp/root"
done
