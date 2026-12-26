#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
board=$(realpath "$here/../../../buildroot/board/duolite")
tmp=$(mktemp -d)
root=$tmp/root
mkdir "$root"
trap 'if mountpoint -q "$root";then umount "$root" || exit 1;fi;rm -rf "$tmp"' EXIT
mount -t squashfs -o loop,ro,nodev,nosuid /mnt/g/Duo-Front-raw-cache18/root-Arcade140.squashfs "$root"
(cd "$root" && sha256sum -c "$here/files.sha256")
g++ -O2 -std=c++17 -DBANANA_DUO_FBNEO_OWNER -Iui140/src -I"$board" "$here/queue.cpp" -o "$tmp/queue"
"$tmp/queue"
python3 -B "$board/test-fbneo-producer.py" bf140/src
PYTHONHOME="$root/usr" qemu-aarch64 -L "$root" "$root/usr/bin/python3.14" -B "$here/verify.py" "$root"
lib=$root/usr/libexec/banana
sed "s@/etc/banana/duolite-fbneo-portrait-lab@$root/etc/banana/duolite-fbneo-portrait-lab@g" "$lib/duolite-launch-hardware" >"$tmp/functions"
. "$tmp/functions"
BF_OWNER_TEST=1
BANANA_SYSTEM=fbneo
CORE=/usr/lib/libretro/fbneo_libretro.so
BANANA_FBNEO_DUAL_FD=12
BANANA_FBNEO_DUAL_GENERATION=45
BANANA_DRM_LEASE_FD=10
duo_portrait_lab
if (BF_OWNER_TEST=0;duo_portrait_lab) || (BANANA_SYSTEM=gb;duo_portrait_lab) ||
   (BANANA_FBNEO_DUAL_FD=10;duo_portrait_lab) || (BANANA_FBNEO_DUAL_GENERATION=;duo_portrait_lab) ||
   (CORE=/tmp/core;duo_portrait_lab) || duo_nonprivate_core fbneo "$CORE";then exit 1;fi
echo PASS-140
