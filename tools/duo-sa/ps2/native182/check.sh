#!/bin/bash
set -euo pipefail
export TMPDIR=/dev/shm
ulimit -c 0
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d)
mkdir "$tmp/root"
trap 'if mountpoint -q "$tmp/root";then umount "$tmp/root" || exit 1;fi;rm -rf "$tmp"' EXIT
for kind in lite shared;do
    if [[ $kind == lite ]];then
        src=(../lite-734*/work/out/build/banana-armsx2-28*)
        image=/mnt/g/Duo-Front-raw-cache18/root-Writer181.squashfs
        lib=owner-gpu-test
    else
        src=(../sm-full-sa-local-lock*/out/build/banana-armsx2-28*)
        image=sm169/A.sqfs
        lib=sm7750-ps2-test
    fi
    test "${#src[@]}" = 1
    mkdir -p "$tmp/$kind/games"
    python3 -B "$here/build.py" "${src[0]}" "$tmp/$kind"
    DUO_FUSED_PUBLISH=1 python3 -B "$here/../publisher/check-link.py" "$tmp/$kind/armsx2-sdl" "$PWD/perf-pair/${kind/shared/sm}2/libpcsx2.a" "$tmp/$kind/engine.map" ../lite-734*/work/out/host/bin/aarch64-linux-objdump
    mount -t squashfs -o loop,ro,nodev,nosuid "$image" "$tmp/root"
    (cd "$tmp/$kind"
     HOME="$PWD" timeout 30 qemu-aarch64 -cpu cortex-a53 -L "$tmp/root" -E LD_LIBRARY_PATH="$tmp/root/usr/lib/banana/$lib" ./test "$PWD/games")
    umount "$tmp/root"
    echo "PASS $kind"
done
cmp "$tmp/lite/PCSX2.ini" "$tmp/shared/PCSX2.ini"
cache=/mnt/g/Duo-Front-raw-cache18/native182-final
mkdir -p "$cache"
for kind in lite shared;do
    file=$cache/$kind.arm
    if [[ -f $file ]];then cmp "$tmp/$kind/armsx2-sdl" "$file";else cp "$tmp/$kind/armsx2-sdl" "$file";fi
    sha256sum "$file"
done
