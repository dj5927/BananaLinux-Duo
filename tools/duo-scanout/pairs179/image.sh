#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/root-Pairs179.squashfs"
test ! -e /mnt/g/Duo-Front-Pairs179-PRIVATE-1226
mkdir lite179
cd lite179
mkdir root readback
cp -a ../lite177/{*.py,*.sha256,*.patch,*.h,lite-cores.json,qa-ota,neon,test-surface,qa.sh,image.sh,clock133.sh} .
ln -s ../lite177/{ps2,engine,profile-arm} .
sed -i 's/Resume177/Pairs179/g;s/0\.8\.0\.177-beta7/0.8.0.179-beta7/g;s/0\.8\.0\.176-beta7/0.8.0.177-beta7/g' image.sh compose.py
sed -i "s/receipt=dict(resume177/receipt=dict(pairs179=sha('pairs179.sha256'),resume177/" compose.py
cp "$here/files.sha256" pairs179.sha256
sed -i 's|strip166.sha256|pairs179.sha256|g;s|/mnt/g/Duo-Front-raw-cache18/strip166/stage/|/mnt/g/Duo-Front-raw-cache18/pairs179/stage/|g' qa.sh
work=$(mktemp -d)
export ARCADE_SQ="$work/root.squashfs"
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid "$cache/root-Resume177.squashfs" "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
(cd root && sha256sum -c ../cadence150.sha256 && sha256sum -c "$here/../strip166/files.sha256")
(cd "$cache/pairs179/stage" && sha256sum -c "$here/files.sha256")
while read -r hash file;do
    test -f "root/$file" && test ! -L "root/$file" || exit 1
    cat "$cache/pairs179/stage/$file" >"root/$file"
done <pairs179.sha256
(cd root && sha256sum -c "$here/files.sha256")
bash qa.sh root >qa2.log 2>&1
bash image.sh >image.log 2>&1
