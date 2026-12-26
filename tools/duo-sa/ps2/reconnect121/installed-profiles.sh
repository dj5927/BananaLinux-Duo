#!/bin/bash
# Supply both final, read-only system images. No ROM or BIOS required.
set -euo pipefail
here=$(realpath "$(dirname "$0")")
r=$(mktemp -d)
trap 'if mountpoint -q "$r";then umount "$r";fi;rmdir "$r"' EXIT
for image in "$1" "$2";do
    mount -t squashfs -o loop,ro,nodev,nosuid "$image" "$r"
    PYTHONHOME="$r/usr" qemu-aarch64 -L "$r" "$r/usr/bin/python3.14" -B \
        "$here/../evdev/profile106.py" "$r" /mnt/g/Duo-Front-raw-cache18/Pad121-menu-{ko,en}
    umount "$r"
done
