#!/bin/bash
# Private namespace, existing shared 131 build workspace. Keep B exactly 131.
set -euo pipefail
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/Lab137.sqfs"
test ! -e /mnt/g/Duo-Front-SM7750-Lab137-PRIVATE-1226
cmp sm137-{fixed,release}/ui/src/settings_gamepanel.cpp
mkdir sm137
test ! -e "$cache/Select137-SM-direct"
../sm-full-sa-local-lock-v3-plan*/out/host/bin/aarch64-linux-strip -o "$cache/Select137-SM-direct" sm137-release/ui/banana-ui
ln -s "$cache/Select137-SM-direct" sm137/direct
cd sm137
mkdir root boot
cp ../sm131/boot/*.{h,c,sh} boot/
cp ../sm131/{esp.py,pins.py,verify-data-image.py,verify-esp.py,image.py,qa98.sh,integrated.sh,profile.sh,profiles.py,pack.sh} .
sed -i 's/Lab131/Lab137/g;s/sm131/sm137/g;s/Pad131/Pad137/g;s/lab-131/lab-137/g;s/trial131/trial137/g;s/LAB131-/LAB137-/g' boot/build.sh esp.py pins.py verify-esp.py image.py qa98.sh pack.sh
ln -s ../sm131/A.sqfs B.sqfs
ln -s ../sm-launch48/data.exfat .
work=$(mktemp -d)
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid B.sqfs "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
cmp ../sm131/direct root/usr/bin/banana-ui
install -m 0755 direct root/usr/bin/banana-ui
cmp direct root/usr/bin/banana-ui
source pack.sh
