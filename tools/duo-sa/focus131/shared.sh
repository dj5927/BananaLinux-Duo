#!/bin/bash
# Private namespace, existing shared 129 build workspace. Keep B exactly 129.
set -euo pipefail
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/Lab131.sqfs"
test ! -e /mnt/g/Duo-Front-SM7750-Lab131-PRIVATE-1226
cd sm131
mkdir root boot
cp ../sm129/boot/*.{h,c,sh} boot/
cp ../sm129/{esp.py,pins.py,verify-data-image.py,verify-esp.py,image.py,qa98.sh,integrated.sh,profile.sh,profiles.py,pack.sh} .
sed -i 's/Lab129/Lab131/g;s/sm129/sm131/g;s/Pad129/Pad131/g;s/lab-129/lab-131/g;s/trial129/trial131/g;s/LAB129-/LAB131-/g' boot/build.sh esp.py pins.py verify-esp.py image.py qa98.sh pack.sh
ln -s ../sm129/A.sqfs B.sqfs
ln -s ../sm-launch48/data.exfat .
work=$(mktemp -d)
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid B.sqfs "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
cmp ../sm129/direct root/usr/bin/banana-ui
install -m 0755 direct root/usr/bin/banana-ui
cmp direct root/usr/bin/banana-ui
source pack.sh
