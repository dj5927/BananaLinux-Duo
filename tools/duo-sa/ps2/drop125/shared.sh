#!/bin/bash
# Private namespace, existing shared 123 build workspace. Keep B exactly 123.
set -euo pipefail
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/Lab125.sqfs"
test ! -e /mnt/g/Duo-Front-SM7750-Lab125-PRIVATE-1226
cd sm125
mkdir root boot
cp ../sm123/boot/*.{h,c,sh} boot/
cp ../sm123/{esp.py,pins.py,verify-data-image.py,verify-esp.py,image.py,qa98.sh,integrated.sh,profile.sh,profiles.py,pack.sh} .
sed -i 's/Lab123/Lab125/g;s/sm123/sm125/g;s/Pad123/Pad125/g;s/lab-123/lab-125/g;s/trial123/trial125/g;s/LAB123-/LAB125-/g' boot/build.sh esp.py pins.py verify-esp.py image.py qa98.sh pack.sh
ln -s ../sm123/A.sqfs B.sqfs
ln -s ../sm-launch48/data.exfat .
work=$(mktemp -d)
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid B.sqfs "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
cmp ../sm121/direct root/usr/bin/banana-ui
install -m 0755 direct root/usr/bin/banana-ui
cmp direct root/usr/bin/banana-ui
source pack.sh
