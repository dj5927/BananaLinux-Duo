#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/root-Rows149.squashfs"
test ! -e /mnt/g/Duo-Front-Rows149-PRIVATE-1226
ln -s "$cache/rows149" ui149
mkdir lite149
cd lite149
mkdir root readback
cp -a ../lite148/{*.py,*.sha256,*.patch,*.h,lite-cores.json,qa-ota,neon,test-surface,qa.sh,image.sh,clock133.sh} .
ln -s ../lite148/{ps2,engine,profile-arm} .
sed -i 's/Gba148/Rows149/g;s/0\.8\.0\.148-beta7/0.8.0.149-beta7/g;s/0\.8\.0\.147-beta7/0.8.0.148-beta7/g' image.sh compose.py
sed -i "s/receipt=dict(gba148/receipt=dict(rows149=sha('rows149.sha256'),gba148/" compose.py
grep -vE '  ./usr/bin/(banana-ui|bananafront)$|  ./etc/banana/duolite-owner-bf-test.json$' gba148.sha256 >rows149.sha256
cat "$here/files.sha256" >>rows149.sha256
sed -i 's/ui145/ui149/g' qa.sh
sed -i 's/e31f1ba30d263d8cf72f86d1e6b3a84d0e294e1e15091f37d1f37199467e9926/98cd3b85f797168195bacb1e260e70a5f9cff165586e78ebb07365afd1ddb3f0/g' compose.py
sed -i 's/gba148.sha256/rows149.sha256/g' qa.sh
work=$(mktemp -d)
export ARCADE_SQ="$work/root.squashfs"
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid "$cache/root-Gba148.squashfs" "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
(cd root && sha256sum -c ../gba148.sha256)
python3 -B "$here/update.py" root "$cache/rows149"
(cd root && sha256sum -c "$here/files.sha256")
bash qa.sh root >qa2.log 2>&1
bash image.sh >image.log 2>&1
