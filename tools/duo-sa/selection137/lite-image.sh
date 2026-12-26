#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/root-Select137.squashfs"
test ! -e /mnt/g/Duo-Front-Select137-PRIVATE-1226
cmp lite137-{fixed,release}/src/settings_gamepanel.cpp
mkdir lite137
cd lite137
mkdir root readback
cp -a ../lite136/{*.py,*.sha256,*.patch,*.h,lite-cores.json,engine,ps2,qa-ota,profile-arm,neon,test-surface,qa.sh,image.sh,clock133.sh} .
cp "$here/apply.py" selection137.py
sed -i "s/375c6354d326dda360dbe9a60a27b776214392811bad5f08e3b40b7190897b06/bd680dacdf5bd81bf9a81f7ca32947d753d1318ca21beea18219e3e22903e3bb/" compose.py
sed -i 's@../pad131/banana-ui@../lite137-release/banana-ui@g' qa.sh
sed -i 's/Gpu136/Select137/g;s/0\.8\.0\.136-beta7/0.8.0.137-beta7/g;s/0\.8\.0\.133-beta7/0.8.0.136-beta7/g' image.sh compose.py
sed -i "s/receipt=dict(gpu135/receipt=dict(selection137=sha('selection137.py'),gpu135/" compose.py
work=$(mktemp -d)
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid "$cache/root-Gpu136.squashfs" "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
cmp ../pad131/banana-ui root/usr/bin/banana-ui
install -m 0755 ../lite137-release/banana-ui root/usr/bin/banana-ui
bash qa.sh root >qa2.log 2>&1
bash image.sh >image.log 2>&1
