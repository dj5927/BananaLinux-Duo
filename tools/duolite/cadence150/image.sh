#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/root-Cadence150.squashfs"
test ! -e /mnt/g/Duo-Front-Cadence150-PRIVATE-1226
mkdir lite150
cd lite150
mkdir root readback
cp -a ../lite149/{*.py,*.sha256,*.patch,*.h,lite-cores.json,qa-ota,neon,test-surface,qa.sh,image.sh,clock133.sh} .
ln -s ../lite149/{ps2,engine,profile-arm} .
sed -i 's/Rows149/Cadence150/g;s/0\.8\.0\.149-beta7/0.8.0.150-beta7/g;s/0\.8\.0\.148-beta7/0.8.0.149-beta7/g' image.sh compose.py
sed -i "s/receipt=dict(rows149/receipt=dict(cadence150=sha('cadence150.sha256'),rows149/" compose.py
grep -vE '  ./usr/bin/(banana-ui|bananafront)$|  ./etc/banana/duolite-owner-bf-test.json$' rows149.sha256 >cadence150.sha256
cat "$here/files.sha256" >>cadence150.sha256
sed -i 's/rows149.sha256/cadence150.sha256/g' qa.sh
work=$(mktemp -d)
export ARCADE_SQ="$work/root.squashfs"
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid "$cache/root-Rows149.squashfs" "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
(cd root && sha256sum -c ../rows149.sha256)
python3 -B "$here/update.py" root "$cache/cadence150"
(cd root && sha256sum -c "$here/files.sha256")
bash qa.sh root >qa2.log 2>&1
bash image.sh >image.log 2>&1
