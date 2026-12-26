#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d /dev/shm/ko131.XXXXXXXX)
trap 'if mountpoint -q "$tmp";then umount "$tmp";fi;rmdir "$tmp"' EXIT
for img in /mnt/g/Duo-Front-raw-cache18/root-Focus131.squashfs sm131/A.sqfs sm131/B.sqfs;do
    mount -t squashfs -o ro,loop,nodev,nosuid "$img" "$tmp"
    PYTHONHOME="$tmp/usr" qemu-aarch64 -L "$tmp" "$tmp/usr/bin/python3.14" -B "$here/korean.py" "$tmp"
    umount "$tmp"
done
