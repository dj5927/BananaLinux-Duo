#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d /dev/shm/pad139.XXXXXX)
root=$tmp/root
mkdir "$root"
trap 'if mountpoint -q "$root";then umount "$root" || exit 1;fi;rm -rf "$tmp"' EXIT
case "$1" in
stage) img=sm137/A.sqfs;src=$tmp/out;;
installed) img=sm139/A.sqfs;src=$root;;
*) exit 1;;
esac
mount -o loop,ro,nodev,nosuid -t squashfs "$img" "$root"
if [[ $1 == stage ]];then python3 -B "$here/stage.py" "$root" "$src";fi
(cd "$src";sha256sum usr/libexec/banana/sm7750/{ps2,psp}/{face139,supervisor}.py)
for system in psp ps2;do
    for board in retroid-duo retroid-duo-lite-plus;do
        for mode in nintendo xbox;do
            PYTHONHOME="$root/usr" SDL_VIDEO_DRIVER=dummy SDL_AUDIO_DRIVER=dummy qemu-aarch64 -L "$root" "$root/usr/bin/python3.14" -B "$here/test.py" "$root" "$src" "$system" "$board" "$mode"
        done
    done
done
