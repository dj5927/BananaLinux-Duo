#!/bin/bash
set -euo pipefail
export TMPDIR=/dev/shm
test -f ../replay121/test.log
grep -qx PASS-RECONNECT121 ../replay121/test.log
work=$(mktemp -d)
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,nodev,nosuid,loop "$1" "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
cmp ../audio103/banana-ui root/usr/bin/banana-ui
cmp ../lite113/ps2/armsx2-sdl root/usr/lib/banana/owner-gpu-test/armsx2/armsx2-sdl
install -m755 ../pad121/banana-ui root/usr/bin/banana-ui.pad121
mv root/usr/bin/banana-ui.pad121 root/usr/bin/banana-ui
bash qa.sh root >qa2.log 2>&1
bash menu104.sh root >menu.log 2>&1
bash image.sh >image.log 2>&1
