#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/root-Route170.squashfs"
test ! -e /mnt/g/Duo-Front-Route170-PRIVATE-1226
mkdir lite170
cd lite170
mkdir root readback
cp -a ../lite169/{*.py,*.sha256,*.patch,*.h,lite-cores.json,qa-ota,neon,test-surface,qa.sh,image.sh,clock133.sh} .
ln -s ../lite169/{ps2,engine,profile-arm} .
sed -i 's/Profile169/Route170/g;s/0\.8\.0\.169-beta7/0.8.0.170-beta7/g;s/0\.8\.0\.167-beta7/0.8.0.169-beta7/g' image.sh compose.py
sed -i "s/receipt=dict(profile169/receipt=dict(route170=sha('route170.sha256'),profile169/" compose.py
cp "$here/ui.sha256" route170.sha256
hash=$(awk '$2=="usr/bin/banana-ui"{print $1}' route170.sha256)
test "${#hash}" = 64
echo "$hash  $cache/route170/banana-ui" | sha256sum -c -
sed -i "s/acd8821b569aa47d9ee96f6216efdfe459a8ccb708a12275d130e01d588c1f08/$hash/g" compose.py cadence150.sha256 psp167.sha256 profile169.sha256
sed -i 's|profile169/lite|route170/banana-ui|; /^r=\$1/a (cd "$r" \&\& sha256sum -c ../route170.sha256)' qa.sh
work=$(mktemp -d)
export ARCADE_SQ="$work/root.squashfs"
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid "$cache/root-Profile169.squashfs" "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
(cd root && sha256sum -c ../../lite169/cadence150.sha256)
test -f root/usr/bin/banana-ui && test ! -L root/usr/bin/banana-ui || exit 1
cat "$cache/route170/banana-ui" >root/usr/bin/banana-ui
bash qa.sh root >qa2.log 2>&1
bash image.sh >image.log 2>&1
