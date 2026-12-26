#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/root-Clock147.squashfs"
test ! -e /mnt/g/Duo-Front-Clock147-PRIVATE-1226
mkdir lite147
cd lite147
mkdir root readback
cp -a ../lite145/{*.py,*.sha256,*.patch,*.h,lite-cores.json,engine,qa-ota,profile-arm,neon,test-surface,qa.sh,image.sh,clock133.sh} .
ln -s ../lite145/ps2 ps2
sed -i 's/Release145/Clock147/g;s/0\.8\.0\.145-beta7/0.8.0.147-beta7/g;s/0\.8\.0\.143-beta7/0.8.0.145-beta7/g' image.sh compose.py
sed -i "s/receipt=dict(release145/receipt=dict(clock147=sha('clock147.sha256'),release145/" compose.py
cat release145.sha256 "$here/files.sha256" >clock147.sha256
sed -i 's/release145.sha256/clock147.sha256/g' qa.sh
work=$(mktemp -d)
export ARCADE_SQ="$work/root.squashfs"
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid "$cache/root-Release145.squashfs" "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
(cd root && sha256sum -c ../release145.sha256)
python3 -B "$here/apply.py" root
(cd root && sha256sum -c "$here/files.sha256")
PYTHONHOME="$PWD/root/usr" qemu-aarch64 -L "$PWD/root" "$PWD/root/usr/bin/python3.14" -B "$here/test.py" "$PWD/root" "$work/test"
bash qa.sh root >qa2.log 2>&1
bash image.sh >image.log 2>&1
