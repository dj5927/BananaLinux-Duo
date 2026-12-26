#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d)
trap 'if mountpoint -q "$tmp";then umount "$tmp";fi;rmdir "$tmp"' EXIT
cache=/mnt/g/Duo-Front-raw-cache18
mount -t squashfs -o ro,nodev,nosuid,loop "$cache/root-Focus131.squashfs" "$tmp"
python3 -B "$here/check.py" "$tmp/usr/bin/banana-perf" "$here/../../../system/rootfs/usr/bin/banana-perf" "$tmp"
python3 -B "$here/../test-perf.py"
