#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
board=$(realpath "$here/../../../buildroot/board/duolite")
out=$(realpath ../lite-734*/work/out)
src=$(realpath ../lite-bf-refresh-timing-7343c6-20261225/source/src)
work=$(mktemp -d)
root=$work/root
mkdir "$root"
trap 'if mountpoint -q "$root";then umount "$root" || exit 1;fi;rm -rf "$work"' EXIT
mount -o loop,ro,nodev,nosuid -t squashfs /mnt/g/Duo-Front-raw-cache18/root-Face138.squashfs "$root"
for part in picture transport;do
    cmp "$board/fbneo-dual-$part.h" "$src/fbneo-dual-$part.h"
    gcc -O2 -Wall -Wextra -fsanitize=undefined -I"$src" "$board/test-fbneo-dual-$part.c" -o "$work/$part"
    "$work/$part"
done
python3 -B "$board/test-fbneo-producer.py" "$src"
"$out/host/bin/aarch64-linux-gcc" -O2 -I "$out"/build/retroarch-v*/libretro-common/include "$board/fbneo-no-rom-api.c" -ldl -o "$work/abi"
core=$root/usr/lib/libretro/fbneo_libretro.so
sha256sum "$root/usr/bin/bananafront" "$core"
timeout 100 qemu-aarch64 -L "$root" "$work/abi" "$core" 156ce7
