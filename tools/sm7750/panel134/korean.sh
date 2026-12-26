#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d /dev/shm/ko134.XXXXXXXX)
trap 'if mountpoint -q "$tmp";then umount "$tmp";fi;rmdir "$tmp"' EXIT
for img in sm134/A.sqfs sm134/B.sqfs;do
    mount -t squashfs -o ro,loop,nodev,nosuid "$img" "$tmp"
    PYTHONHOME="$tmp/usr" qemu-aarch64 -L "$tmp" "$tmp/usr/bin/python3.14" -B "$here/../../duo-sa/focus131/korean.py" "$tmp"
    umount "$tmp"
done
