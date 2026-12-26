#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/root-Strip166.squashfs"
test ! -e /mnt/g/Duo-Front-Strip166-PRIVATE-1226
mkdir lite166
cd lite166
mkdir root readback
cp -a ../lite165/{*.py,*.sha256,*.patch,*.h,lite-cores.json,qa-ota,neon,test-surface,qa.sh,image.sh,clock133.sh} .
ln -s ../lite165/{ps2,engine,profile-arm} .
sed -i 's/Lead165/Strip166/g;s/0\.8\.0\.165-beta7/0.8.0.166-beta7/g;s/0\.8\.0\.152-beta7/0.8.0.165-beta7/g' image.sh compose.py
sed -i "s/receipt=dict(lead165/receipt=dict(strip166=sha('strip166.sha256'),lead165/" compose.py
cp "$here/files.sha256" strip166.sha256
sed -i 's|flip152.sha256|strip166.sha256|g;s|/mnt/g/Duo-Front-raw-cache18/flip152/stage/|/mnt/g/Duo-Front-raw-cache18/strip166/stage/|g' qa.sh
work=$(mktemp -d)
export ARCADE_SQ="$work/root.squashfs"
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid "$cache/root-Lead165.squashfs" "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
(cd root && sha256sum -c ../cadence150.sha256 && sha256sum -c "$here/../flip152/files.sha256")
(cd "$cache/strip166/stage" && sha256sum -c "$here/files.sha256")
while read -r hash file;do
    test -f "root/$file" && test ! -L "root/$file" || exit 1
    cat "$cache/strip166/stage/$file" >"root/$file"
done <strip166.sha256
(cd root && sha256sum -c "$here/files.sha256")
bash qa.sh root >qa2.log 2>&1
bash image.sh >image.log 2>&1
