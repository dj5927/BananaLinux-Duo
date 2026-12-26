#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/root-Start141.squashfs"
test ! -e /mnt/g/Duo-Front-Start141-PRIVATE-1226
mkdir lite141
cd lite141
mkdir root readback
cp -a ../lite140/{*.py,*.sha256,*.patch,*.h,lite-cores.json,engine,ps2,qa-ota,profile-arm,neon,test-surface,qa.sh,image.sh,clock133.sh} .
cmp arcade140.sha256 "$here/../portrait140/files.sha256"
sed -i 's/Arcade140/Start141/g;s/0\.8\.0\.140-beta7/0.8.0.141-beta7/g;s/0\.8\.0\.138-beta7/0.8.0.140-beta7/g' image.sh compose.py
sed -i "s/receipt=dict(arcade140/receipt=dict(start141=sha('start141.sha256'),arcade140/" compose.py
sed 's/f0a21e99be1f1989c87815e36dd2c069795b59b00127eb44ea034ac1d5876886/ecb440bbf6d724bdf1c4c9b9777e416c90c3d0a44336f6a07a66b972949a442b/' arcade140.sha256 >start141.sha256
sed -i 's/arcade140.sha256/start141.sha256/g' qa.sh
work=$(mktemp -d)
export ARCADE_SQ="$work/root.squashfs"
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid "$cache/root-Arcade140.squashfs" "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
(cd root && sha256sum -c ../arcade140.sha256)
python3 -B "$here/apply.py" root/usr/libexec/banana/ra-settings.py
cmp root/usr/libexec/banana/ra-settings.py ../start141/ra-settings.py
bash qa.sh root >qa2.log 2>&1
bash image.sh >image.log 2>&1
