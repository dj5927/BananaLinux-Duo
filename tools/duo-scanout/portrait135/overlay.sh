#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
d=$(mktemp -d)
trap 'if mountpoint -q "$d";then umount "$d";fi;rmdir "$d"' EXIT
mount -t squashfs -o ro,nodev,nosuid,loop /mnt/g/Duo-Front-raw-cache18/root-Clock133.squashfs "$d"
python3 -B "$here/overlay.py" "$d" "$PWD/portrait135"
