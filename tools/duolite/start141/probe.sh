#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d /dev/shm/start141.XXXXXX)
root=$tmp/root
mkdir "$root"
trap 'if mountpoint -q "$root";then umount "$root" || exit 1;fi;rm -rf "$tmp"' EXIT
mount -o ro,loop,nodev,nosuid -t squashfs /mnt/g/Duo-Front-raw-cache18/root-Arcade140.squashfs "$root"
mkdir -p start141
cp "$root/usr/libexec/banana/ra-settings.py" "$tmp/ra-settings.py"
python3 -B "$here/apply.py" "$tmp/ra-settings.py"
if test -e start141/ra-settings.py;then cmp "$tmp/ra-settings.py" start141/ra-settings.py;else cp "$tmp/ra-settings.py" start141/;fi
export PYTHONHOME=$root/usr BANANA_RA_ROOT=$root QEMU_LD_PREFIX=$root
export BANANA_DUO_BF_OWNER_TEST_APPROVED=1 BANANA_BF_PROBE_PID=111 BANANA_BF_PROBE_RECEIPT=/run/banana/test-only
export TMPDIR=$tmp
qemu-aarch64 -L "$root" "$root/usr/bin/python3.14" -B "$here/probe.py" "$root" "$tmp" "$PWD/start141/ra-settings.py"
