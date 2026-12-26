#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
root=$(mktemp -d)
mount -t squashfs -o loop,ro,nodev,nosuid /mnt/g/Duo-Front-raw-cache18/root-Arcade140.squashfs "$root"
trap 'umount "$root" && rmdir "$root"' EXIT
python3 -B "$here/route.py" "$root"
