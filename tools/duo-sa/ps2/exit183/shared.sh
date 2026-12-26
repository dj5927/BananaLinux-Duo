#!/bin/bash
# Private namespace, existing shared 131 build workspace. Keep B exactly 131.
set -euo pipefail
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/Lab183.sqfs"
test ! -e /mnt/g/Duo-Front-SM7750-Lab183-PRIVATE-1226
here=$(dirname "$(realpath "$0")")
mkdir sm183
ln -s "$cache/profile169/shared" sm183/direct
cd sm183
mkdir root boot
cp ../sm131/boot/*.{h,c,sh} boot/
cp ../sm131/{esp.py,pins.py,verify-data-image.py,verify-esp.py,image.py,qa98.sh,integrated.sh,profile.sh,profiles.py,pack.sh} .
sed -i 's/Lab131/Lab183/g;s/sm131/sm183/g;s/Pad131/Pad183/g;s/lab-131/lab-183/g;s/trial131/trial183/g;s/LAB131-/LAB183-/g' boot/build.sh esp.py pins.py verify-esp.py image.py qa98.sh pack.sh
ln -s ../sm131/A.sqfs B.sqfs
ln -s ../sm-launch48/data.exfat .
work=$(mktemp -d)
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid ../sm182/A.sqfs "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
cmp direct root/usr/bin/banana-ui
python3 -B "$here/shared.py" root "$cache/exit183-r2/shared.arm" >"$work/list"
cmp "$work/list" "$here/shared.sha256"
(cd root && sha256sum -c "$here/shared.sha256")
source pack.sh
