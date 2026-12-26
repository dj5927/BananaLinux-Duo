#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/root-Lead165.squashfs"
test ! -e /mnt/g/Duo-Front-Lead165-PRIVATE-1226
grep -qx DONE build165.log
grep -qx DONE lead165.log
grep -qx DONE priority165.log
grep -qx DONE race165.log
mkdir lite165
cd lite165
mkdir root readback
cp -a ../lite152/{*.py,*.sha256,*.patch,*.h,lite-cores.json,qa-ota,neon,test-surface,qa.sh,image.sh,clock133.sh} .
ln -s ../lite152/{ps2,engine,profile-arm} .
(cd "$cache/lead165" && sha256sum -c "$here/ui.sha256")
cp "$here/ui.sha256" lead165.sha256
hash=$(cut -d' ' -f1 lead165.sha256)
sed -i "s/^98cd3b85f797168195bacb1e260e70a5f9cff165586e78ebb07365afd1ddb3f0  /$hash  /" cadence150.sha256
diff -u ../lite152/cadence150.sha256 cadence150.sha256 >lead165.diff || test $? = 1
test "$(grep -c "^+[0-9a-f]" lead165.diff)" = 1
sed -i 's/Flip152/Lead165/g;s/0\.8\.0\.152-beta7/0.8.0.165-beta7/g;s/0\.8\.0\.150-beta7/0.8.0.152-beta7/g' image.sh compose.py
sed -i "s/receipt=dict(flip152/receipt=dict(lead165=sha('lead165.sha256'),flip152/;s/98cd3b85f797168195bacb1e260e70a5f9cff165586e78ebb07365afd1ddb3f0/$hash/" compose.py
sed -i "s|../ui149/banana-ui|$cache/lead165/banana-ui|" qa.sh
work=$(mktemp -d)
export ARCADE_SQ="$work/root.squashfs"
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid "$cache/root-Flip152.squashfs" "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
cmp ../ui149/banana-ui root/usr/bin/banana-ui
test ! -L root/usr/bin/banana-ui
cat "$cache/lead165/banana-ui" >root/usr/bin/banana-ui
bash qa.sh root >qa2.log 2>&1
bash image.sh >image.log 2>&1
