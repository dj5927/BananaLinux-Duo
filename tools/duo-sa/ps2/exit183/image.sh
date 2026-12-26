#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/root-Exit183.squashfs"
test ! -e /mnt/g/Duo-Front-Exit183-PRIVATE-1226
mkdir lite183
cd lite183
mkdir root readback
cp -a ../lite182/{*.py,*.sha256,*.patch,*.h,lite-cores.json,qa-ota,neon,test-surface,qa.sh,image.sh,clock133.sh} .
ln -s ../lite182/{ps2,engine,profile-arm} .
sed -i 's/Native182/Exit183/g;s/0\.8\.0\.182-beta7/0.8.0.183-beta7/g;s/0\.8\.0\.181-beta7/0.8.0.182-beta7/g' image.sh compose.py
sed -i "s/native182.sha256/exit183.sha256/g;s/native182=/exit183=/g;s/native182-final/exit183-r2/g" image.sh compose.py qa.sh
cp "$here/files.sha256" exit183.sha256
work=$(mktemp -d)
export ARCADE_SQ="$work/root.squashfs"
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid "$cache/root-Native182.squashfs" "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
engine=$cache/exit183-r2/lite.arm
(cd root && sha256sum -c ../native182.sha256)
python3 -B "$here/stage.py" root "$engine" >"$work/list"
cmp exit183.sha256 "$work/list"
bash qa.sh root >qa2.log 2>&1
bash image.sh >image.log 2>&1
