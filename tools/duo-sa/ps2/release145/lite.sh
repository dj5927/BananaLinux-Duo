#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/root-Release145.squashfs"
test ! -e /mnt/g/Duo-Front-Release145-PRIVATE-1226
mkdir ui145
ln -s "$cache/release145/lite" ui145/banana-ui
mkdir lite145
cd lite145
mkdir root readback
cp -a ../lite143/{*.py,*.sha256,*.patch,*.h,lite-cores.json,engine,qa-ota,profile-arm,neon,test-surface,qa.sh,image.sh,clock133.sh} .
ln -s ../lite143/ps2 ps2
sed -i 's/Ready143/Release145/g;s/0\.8\.0\.143-beta7/0.8.0.145-beta7/g;s/0\.8\.0\.142-beta7/0.8.0.143-beta7/g' image.sh compose.py
old=6a544418cd4685a20c889dedb978c9c82d7367edacfbfd3c83c6ef2f0dc97a46
new=e31f1ba30d263d8cf72f86d1e6b3a84d0e294e1e15091f37d1f37199467e9926
echo "$new  ../ui145/banana-ui" |sha256sum -c -
sed -i "s/receipt=dict(ready143/receipt=dict(release145=sha('release145.sha256'),ready143/;s/$old/$new/g" compose.py
sed "s/$old/$new/g" ready143.sha256 >release145.sha256
sed -i 's/ready143.sha256/release145.sha256/g;s/ui143/ui145/g' qa.sh
work=$(mktemp -d)
export ARCADE_SQ="$work/root.squashfs"
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid "$cache/root-Ready143.squashfs" "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
(cd root && sha256sum -c ../ready143.sha256)
install -m755 ../ui145/banana-ui root/usr/bin/banana-ui
bash qa.sh root >qa2.log 2>&1
bash image.sh >image.log 2>&1
