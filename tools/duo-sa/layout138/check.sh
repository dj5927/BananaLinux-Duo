#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d /dev/shm/layout138.XXXXXXXX)
root=$tmp/root
mkdir "$root"
trap 'if mountpoint -q "$root";then umount "$root" || exit 1;fi;rm -rf "$tmp"' EXIT
mount -o loop,ro,nodev,nosuid -t squashfs /mnt/g/Duo-Front-raw-cache18/root-Select137.squashfs "$root"
python3 -B "$here/stage.py" "$root" "$tmp/out"
for mode in nintendo xbox;do
    PYTHONHOME="$root/usr" SDL_JOYSTICK_DEVICE=/dev/null SDL_AUDIO_DRIVER=dummy SDL_VIDEO_DRIVER=dummy qemu-aarch64 -L "$root" "$root/usr/bin/python3.14" -B "$here/test.py" "$root" "$tmp/out" "$mode"
done
(cd "$tmp/out" && sha256sum *)
