#!/bin/bash
set -euo pipefail
ulimit -c 0
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d)
trap 'if mountpoint -q "$tmp/root";then umount "$tmp/root" || exit 1;fi;rm -rf "$tmp"' EXIT
mkdir "$tmp/root"
mount -t squashfs -o ro,nodev,nosuid,loop /mnt/g/Duo-Front-raw-cache18/root-Clock133.squashfs "$tmp/root"
for engine in sat dc;do
    tree=$PWD/portrait135/$engine
    src=$tree/src/video/dummy
    sed -n '/^#define PORTRAIT_OWNER /p' "$src/SDL_bananapanels.c" >"$tmp/owner.h"
    if [[ $engine == sat ]];then echo 'static unsigned long long read_ticks;' >>"$tmp/owner.h";fi
    sed -n '/^static int bp_test_present(/,/^}/p; /^int BP_PortraitFrame(int w,int h)$/,/^}/p' "$src/SDL_bananapanels.c" >"$tmp/present.inc"
    ../lite-734*/work/out/host/bin/aarch64-linux-gcc -std=gnu11 -Wall -Wextra -O2 -I"$tmp" -I"$src" -include "$tmp/owner.h" "$here/test-panel.c" -o "$tmp/probe"
    qemu-aarch64 -L "$tmp/root" "$tmp/probe"
    PYTHONHOME="$tmp/root/usr" qemu-aarch64 -L "$tmp/root" "$tmp/root/usr/bin/python3.14" -B -c 'import ctypes,sys;lib=ctypes.CDLL(sys.argv[1]);lib.SDL_GetVersion;print("PASS SDL load",sys.argv[1])' "$tree/build/.libs/libSDL2-2.0.so.0"
done
