#!/bin/bash
# Private namespace, existing shared 131 build workspace. Keep B exactly 131.
set -euo pipefail
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/Lab182.sqfs"
test ! -e /mnt/g/Duo-Front-SM7750-Lab182-PRIVATE-1226
here=$(dirname "$(realpath "$0")")
mkdir sm182
ln -s "$cache/profile169/shared" sm182/direct
cd sm182
mkdir root boot
cp ../sm131/boot/*.{h,c,sh} boot/
cp ../sm131/{esp.py,pins.py,verify-data-image.py,verify-esp.py,image.py,qa98.sh,integrated.sh,profile.sh,profiles.py,pack.sh} .
sed -i 's/Lab131/Lab182/g;s/sm131/sm182/g;s/Pad131/Pad182/g;s/lab-131/lab-182/g;s/trial131/trial182/g;s/LAB131-/LAB182-/g' boot/build.sh esp.py pins.py verify-esp.py image.py qa98.sh pack.sh
ln -s ../sm131/A.sqfs B.sqfs
ln -s ../sm-launch48/data.exfat .
work=$(mktemp -d)
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid ../sm169/A.sqfs "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
cmp direct root/usr/bin/banana-ui
python3 -B "$here/shared.py" root "$cache/native182-final/shared.arm" >"$work/list"
cmp "$work/list" "$here/shared.sha256"
(cd root && sha256sum -c "$here/shared.sha256")
source pack.sh
