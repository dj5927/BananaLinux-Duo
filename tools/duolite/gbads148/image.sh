#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/root-Gba148.squashfs"
test ! -e /mnt/g/Duo-Front-Gba148-PRIVATE-1226
mkdir lite148
cd lite148
mkdir root readback
cp -a ../lite147/{*.py,*.sha256,*.patch,*.h,lite-cores.json,qa-ota,neon,test-surface,qa.sh,image.sh,clock133.sh} .
ln -s ../lite147/{ps2,engine,profile-arm} .
sed -i 's/Clock147/Gba148/g;s/0\.8\.0\.147-beta7/0.8.0.148-beta7/g;s/0\.8\.0\.145-beta7/0.8.0.147-beta7/g' image.sh compose.py
sed -i "s/receipt=dict(clock147/receipt=dict(gba148=sha('gba148.sha256'),clock147/" compose.py
cat clock147.sha256 "$here/files.sha256" >gba148.sha256
sed -i 's/clock147.sha256/gba148.sha256/g' qa.sh
work=$(mktemp -d)
export ARCADE_SQ="$work/root.squashfs"
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid "$cache/root-Clock147.squashfs" "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
(cd root && sha256sum -c ../clock147.sha256)
target=usr/libexec/banana/run-gbads-lite
python3 -B "$here/apply.py" "root/$target"
(cd root && sha256sum -c "$here/files.sha256")
PYTHONHOME="$PWD/root/usr" qemu-aarch64 -L "$PWD/root" "$PWD/root/usr/bin/python3.14" -B "$here/fields.py" "$work/base/$target" "$PWD/root/$target"
bash qa.sh root >qa2.log 2>&1
bash image.sh >image.log 2>&1
