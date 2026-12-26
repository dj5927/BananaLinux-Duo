#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/root-Flip152.squashfs"
test ! -e /mnt/g/Duo-Front-Flip152-PRIVATE-1226
mkdir lite152
cd lite152
mkdir root readback
cp -a ../lite150/{*.py,*.sha256,*.patch,*.h,lite-cores.json,qa-ota,neon,test-surface,qa.sh,image.sh,clock133.sh} .
ln -s ../lite150/{ps2,engine,profile-arm} .
sed -i 's/Cadence150/Flip152/g;s/0\.8\.0\.150-beta7/0.8.0.152-beta7/g;s/0\.8\.0\.149-beta7/0.8.0.150-beta7/g' image.sh compose.py
sed -i "s/receipt=dict(cadence150/receipt=dict(flip152=sha('flip152.sha256'),cadence150/" compose.py
cp "$here/files.sha256" flip152.sha256
sed -i 's|gpu135.sha256|flip152.sha256|g;s|../portrait135/overlay/|/mnt/g/Duo-Front-raw-cache18/flip152/stage/|g' qa.sh
work=$(mktemp -d)
export ARCADE_SQ="$work/root.squashfs"
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid "$cache/root-Cadence150.squashfs" "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
(cd root && sha256sum -c ../cadence150.sha256 && sha256sum -c "$here/base.sha256")
(cd "$cache/flip152/stage" && sha256sum -c "$here/files.sha256")
while read -r hash file;do
    test -f "root/$file" && test ! -L "root/$file" || exit 1
    cat "$cache/flip152/stage/$file" >"root/$file"
done <flip152.sha256
(cd root && sha256sum -c "$here/files.sha256")
bash qa.sh root >qa2.log 2>&1
bash image.sh >image.log 2>&1
