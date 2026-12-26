#!/bin/bash
# Private namespace, existing shared 131 build workspace. Keep B exactly 131.
set -euo pipefail
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/Lab146.sqfs"
test ! -e /mnt/g/Duo-Front-SM7750-Lab146-PRIVATE-1226
here=$(dirname "$(realpath "$0")")
mkdir sm146
ln -s "$cache/release145/shared" sm146/direct
cd sm146
mkdir root boot
cp ../sm131/boot/*.{h,c,sh} boot/
cp ../sm131/{esp.py,pins.py,verify-data-image.py,verify-esp.py,image.py,qa98.sh,integrated.sh,profile.sh,profiles.py,pack.sh} .
sed -i 's/Lab131/Lab146/g;s/sm131/sm146/g;s/Pad131/Pad146/g;s/lab-131/lab-146/g;s/trial131/trial146/g;s/LAB131-/LAB146-/g' boot/build.sh esp.py pins.py verify-esp.py image.py qa98.sh pack.sh
ln -s ../sm131/A.sqfs B.sqfs
ln -s ../sm-launch48/data.exfat .
work=$(mktemp -d)
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid ../sm144/A.sqfs "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
cmp ../sm144/direct root/usr/bin/banana-ui
echo "5a40bc117d9659f153d003a56cf9555d010f39f37ac40b33428bb8fb7463bd1e  direct" |sha256sum -c -
install -m755 direct root/usr/bin/banana-ui
source pack.sh
