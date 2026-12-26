#!/bin/bash
# Private namespace, existing shared 131 build workspace. Keep B exactly 131.
set -euo pipefail
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/Lab139.sqfs"
test ! -e /mnt/g/Duo-Front-SM7750-Lab139-PRIVATE-1226
here=$(dirname "$(realpath "$0")")
mkdir sm139
ln -s ../sm137/direct sm139/direct
cd sm139
mkdir root boot
cp ../sm131/boot/*.{h,c,sh} boot/
cp ../sm131/{esp.py,pins.py,verify-data-image.py,verify-esp.py,image.py,qa98.sh,integrated.sh,profile.sh,profiles.py,pack.sh} .
sed -i 's/Lab131/Lab139/g;s/sm131/sm139/g;s/Pad131/Pad139/g;s/lab-131/lab-139/g;s/trial131/trial139/g;s/LAB131-/LAB139-/g' boot/build.sh esp.py pins.py verify-esp.py image.py qa98.sh pack.sh
ln -s ../sm131/A.sqfs B.sqfs
ln -s ../sm-launch48/data.exfat .
work=$(mktemp -d)
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid ../sm137/A.sqfs "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
cmp direct root/usr/bin/banana-ui
python3 -B "$here/stage.py" root "$work/out"
(cd "$work/out" && sha256sum -c "$here/files.sha256")
while read -r sha path;do
    install -m "$(stat -c %a "$work/out/$path")" "$work/out/$path" "root/$path"
done <"$here/files.sha256"
(cd root && sha256sum -c "$here/files.sha256")
source pack.sh
