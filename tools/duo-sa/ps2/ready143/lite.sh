#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/root-Ready143.squashfs"
test ! -e /mnt/g/Duo-Front-Ready143-PRIVATE-1226
mkdir ui143
ln -s "$cache/ready143/lite" ui143/banana-ui
mkdir lite143
cd lite143
mkdir root readback
cp -a ../lite142/{*.py,*.sha256,*.patch,*.h,lite-cores.json,engine,ps2,qa-ota,profile-arm,neon,test-surface,qa.sh,image.sh,clock133.sh} .
sed -i 's/Entry142/Ready143/g;s/0\.8\.0\.142-beta7/0.8.0.143-beta7/g;s/0\.8\.0\.141-beta7/0.8.0.142-beta7/g' image.sh compose.py
old=e2a5bdf5c966e090bf67dda6f5b87ee3afa24a77c6f6def31752b5fc82a99225
new=6a544418cd4685a20c889dedb978c9c82d7367edacfbfd3c83c6ef2f0dc97a46
echo "$new  ../ui143/banana-ui" |sha256sum -c -
sed -i "s/receipt=dict(entry142/receipt=dict(ready143=sha('ready143.sha256'),entry142/;s/$old/$new/g" compose.py
sed "s/$old/$new/g" entry142.sha256 >ready143.sha256
sed -i 's/entry142.sha256/ready143.sha256/g;s/ui142/ui143/g' qa.sh
work=$(mktemp -d)
export ARCADE_SQ="$work/root.squashfs"
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid "$cache/root-Entry142.squashfs" "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
(cd root && sha256sum -c ../entry142.sha256)
install -m755 ../ui143/banana-ui root/usr/bin/banana-ui
bash qa.sh root >qa2.log 2>&1
bash image.sh >image.log 2>&1
