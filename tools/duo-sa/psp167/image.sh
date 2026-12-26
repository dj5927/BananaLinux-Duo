#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/root-Psp167.squashfs"
test ! -e /mnt/g/Duo-Front-Psp167-PRIVATE-1226
bash "$here/test.sh"
mkdir lite167
cd lite167
mkdir root readback
cp -a ../lite166/{*.py,*.sha256,*.patch,*.h,lite-cores.json,qa-ota,neon,test-surface,qa.sh,image.sh,clock133.sh} .
ln -s ../lite166/{ps2,engine,profile-arm} .
sed -i 's/Strip166/Psp167/g;s/0\.8\.0\.166-beta7/0.8.0.167-beta7/g;s/0\.8\.0\.165-beta7/0.8.0.166-beta7/g' image.sh compose.py
sed -i "s/receipt=dict(strip166/receipt=dict(psp167=sha('psp167.sha256'),strip166/" compose.py
cp "$here/files.sha256" psp167.sha256
(cd "$cache/psp167/stage" && sha256sum -c "$here/files.sha256")
hash=$(awk '$2=="usr/bin/banana-ui"{print $1}' psp167.sha256)
launch=$(awk '$2=="usr/libexec/banana/run-owner-ppsspp"{print $1}' psp167.sha256)
sed -i "s/55457fa2e4b40d07f1d4caea5592fc3cf8948633dbe33b01999f846db6ec0ebd/$hash/g" compose.py cadence150.sha256
sed -i "s/503e72b9d05ba599c688e24d3717fb6e56cb0914aca6aaaebe0a854e301c43a3/$launch/g" face138.sha256
sed -i 's|lead165/banana-ui|psp167/banana-ui|; /^r=\$1/a (cd "$r" \&\& sha256sum -c ../psp167.sha256)\npython3 -B verify-psp.py "$r"' qa.sh
work=$(mktemp -d)
export ARCADE_SQ="$work/root.squashfs"
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid "$cache/root-Strip166.squashfs" "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
(cd root && sha256sum -c ../../lite166/cadence150.sha256)
while read -r hash file;do
    test -f "root/$file" && test ! -L "root/$file" || exit 1
    cat "$cache/psp167/stage/$file" >"root/$file"
done <psp167.sha256
bash qa.sh root >qa2.log 2>&1
bash image.sh >image.log 2>&1
