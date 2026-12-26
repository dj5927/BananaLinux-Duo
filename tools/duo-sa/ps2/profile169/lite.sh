#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/root-Profile169.squashfs"
test ! -e /mnt/g/Duo-Front-Profile169-PRIVATE-1226
mkdir lite169
cd lite169
mkdir root readback
cp -a ../lite167/{*.py,*.sha256,*.patch,*.h,lite-cores.json,qa-ota,neon,test-surface,qa.sh,image.sh,clock133.sh} .
ln -s ../lite167/{ps2,engine,profile-arm} .
sed -i 's/Psp167/Profile169/g;s/0\.8\.0\.167-beta7/0.8.0.169-beta7/g;s/0\.8\.0\.166-beta7/0.8.0.167-beta7/g' image.sh compose.py
sed -i "s/receipt=dict(psp167/receipt=dict(profile169=sha('profile169.sha256'),psp167/" compose.py
cp "$here/lite.sha256" profile169.sha256
(cd "$cache/profile169/lite-files" && sha256sum -c "$here/lite.sha256")
hash=$(awk '$2=="usr/bin/banana-ui"{print $1}' profile169.sha256)
sed -i "s/d7add4704ae75932fbbb6a616adf1b06d9c7f9ba9ff822356084a7a561a4ce21/$hash/g" compose.py cadence150.sha256 psp167.sha256
sed -i 's|psp167/banana-ui|profile169/lite|; /^r=\$1/a (cd "$r" \&\& sha256sum -c ../profile169.sha256)' qa.sh
work=$(mktemp -d)
export ARCADE_SQ="$work/root.squashfs"
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid "$cache/root-Psp167.squashfs" "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
(cd root && sha256sum -c ../../lite167/cadence150.sha256)
while read -r hash file;do
    test -f "root/$file" && test ! -L "root/$file" || exit 1
    cat "$cache/profile169/lite-files/$file" >"root/$file"
done <profile169.sha256
bash qa.sh root >qa2.log 2>&1
bash image.sh >image.log 2>&1
