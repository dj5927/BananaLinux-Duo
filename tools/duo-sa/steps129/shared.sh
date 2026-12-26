#!/bin/bash
# Private namespace, existing shared 125 build workspace. Keep B exactly 125.
set -euo pipefail
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/Lab129.sqfs"
test ! -e /mnt/g/Duo-Front-SM7750-Lab129-PRIVATE-1226
cd sm129
mkdir root boot
cp ../sm125/boot/*.{h,c,sh} boot/
cp ../sm125/{esp.py,pins.py,verify-data-image.py,verify-esp.py,image.py,qa98.sh,integrated.sh,profile.sh,profiles.py,pack.sh} .
sed -i 's/Lab125/Lab129/g;s/sm125/sm129/g;s/Pad125/Pad129/g;s/lab-125/lab-129/g;s/trial125/trial129/g;s/LAB125-/LAB129-/g' boot/build.sh esp.py pins.py verify-esp.py image.py qa98.sh pack.sh
ln -s ../sm125/A.sqfs B.sqfs
ln -s ../sm-launch48/data.exfat .
work=$(mktemp -d)
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid B.sqfs "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
cmp ../sm125/direct root/usr/bin/banana-ui
install -m 0755 direct root/usr/bin/banana-ui
cmp direct root/usr/bin/banana-ui
source pack.sh
