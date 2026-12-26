#!/bin/bash
set -euo pipefail
export TMPDIR=/dev/shm
here=$(dirname "$(realpath "$0")")
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/root-Resume177.squashfs"
test ! -e /mnt/g/Duo-Front-Resume177-PRIVATE-1226
mkdir lite177
cd lite177
mkdir root readback
cp -a ../lite176/{*.py,*.sha256,*.patch,*.h,lite-cores.json,qa-ota,neon,test-surface,qa.sh,image.sh,clock133.sh} .
ln -s ../lite176/{ps2,engine,profile-arm} .
sed -i 's/Guest176/Resume177/g;s/0\.8\.0\.176-beta7/0.8.0.177-beta7/g;s/0\.8\.0\.170-beta7/0.8.0.176-beta7/g' image.sh compose.py
sed -i "s/receipt=dict(guest176/receipt=dict(resume177=sha('resume177.sha256'),guest176/" compose.py
cp "$here/ui.sha256" resume177.sha256
hash=$(cut -d' ' -f1 resume177.sha256)
old=$(cut -d' ' -f1 "$here/../guest176/ui.sha256")
test "${#hash}" = 64
echo "$hash  $cache/resume177/banana-ui" | sha256sum -c -
sed -i "s/$old/$hash/g" compose.py cadence150.sha256 psp167.sha256 profile169.sha256 route170.sha256 guest176.sha256
sed -i 's|guest176/banana-ui|resume177/banana-ui|; /^r=\$1/a (cd "$r" \&\& sha256sum -c ../resume177.sha256)' qa.sh
work=$(mktemp -d)
export ARCADE_SQ="$work/root.squashfs"
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid "$cache/root-Guest176.squashfs" "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
(cd root && sha256sum -c ../../lite176/cadence150.sha256)
test -f root/usr/bin/banana-ui && test ! -L root/usr/bin/banana-ui || exit 1
cat "$cache/resume177/banana-ui" >root/usr/bin/banana-ui
bash qa.sh root >qa2.log 2>&1
bash image.sh >image.log 2>&1
