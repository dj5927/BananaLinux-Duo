#!/bin/bash
# Private namespace, existing shared 131 build workspace. Keep B exactly 131.
set -euo pipefail
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/Lab144.sqfs"
test ! -e /mnt/g/Duo-Front-SM7750-Lab144-PRIVATE-1226
here=$(dirname "$(realpath "$0")")
mkdir sm144
ln -s "$cache/ready143/shared" sm144/direct
cd sm144
mkdir root boot
cp ../sm131/boot/*.{h,c,sh} boot/
cp ../sm131/{esp.py,pins.py,verify-data-image.py,verify-esp.py,image.py,qa98.sh,integrated.sh,profile.sh,profiles.py,pack.sh} .
sed -i 's/Lab131/Lab144/g;s/sm131/sm144/g;s/Pad131/Pad144/g;s/lab-131/lab-144/g;s/trial131/trial144/g;s/LAB131-/LAB144-/g' boot/build.sh esp.py pins.py verify-esp.py image.py qa98.sh pack.sh
ln -s ../sm131/A.sqfs B.sqfs
ln -s ../sm-launch48/data.exfat .
work=$(mktemp -d)
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid ../sm139/A.sqfs "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
cmp ../sm139/direct root/usr/bin/banana-ui
echo "42ebc3d8efa4fb42aab5163f4f7e5a3d9829c39742c2e6d3d5600a61bc4b09b1  direct" |sha256sum -c -
install -m755 direct root/usr/bin/banana-ui
source pack.sh
