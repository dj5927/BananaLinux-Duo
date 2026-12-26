#!/bin/bash
# Private namespace, existing shared 131 build workspace. Keep B exactly 131.
set -euo pipefail
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/Lab155.sqfs"
test ! -e /mnt/g/Duo-Front-SM7750-Lab155-PRIVATE-1226
here=$(dirname "$(realpath "$0")")
mkdir sm155
ln -s "$cache/lead155b/banana-ui" sm155/direct
cd sm155
mkdir root boot
cp ../sm131/boot/*.{h,c,sh} boot/
cp ../sm131/{esp.py,pins.py,verify-data-image.py,verify-esp.py,image.py,qa98.sh,integrated.sh,profile.sh,profiles.py,pack.sh} .
sed -i 's/Lab131/Lab155/g;s/sm131/sm155/g;s/Pad131/Pad155/g;s/lab-131/lab-155/g;s/trial131/trial155/g;s/LAB131-/LAB155-/g' boot/build.sh esp.py pins.py verify-esp.py image.py qa98.sh pack.sh
ln -s ../sm131/A.sqfs B.sqfs
ln -s ../sm-launch48/data.exfat .
work=$(mktemp -d)
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid ../sm146/A.sqfs "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
cmp ../sm146/direct root/usr/bin/banana-ui
echo "d4fbfd37f631903e41e64a3bc1b5544566ecc118b986b4c8794efaa4c4791e18  direct" |sha256sum -c -
install -m755 direct root/usr/bin/banana-ui
source pack.sh
