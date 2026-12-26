#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/root-Writer181.squashfs"
test ! -e /mnt/g/Duo-Front-Writer181-PRIVATE-1226
mkdir lite181
cd lite181
mkdir root readback
cp -a ../lite179/{*.py,*.sha256,*.patch,*.h,lite-cores.json,qa-ota,neon,test-surface,qa.sh,image.sh,clock133.sh} .
ln -s ../lite179/{ps2,engine,profile-arm} .
sed -i 's/Pairs179/Writer181/g;s/0\.8\.0\.179-beta7/0.8.0.181-beta7/g;s/0\.8\.0\.177-beta7/0.8.0.179-beta7/g' image.sh compose.py
sed -i "s/receipt=dict(pairs179/receipt=dict(writer181=sha('writer181.sha256'),pairs179/" compose.py
cp "$here/files.sha256" writer181.sha256
sed -i '/^r=\$1/a (cd "$r" \&\& sha256sum -c ../writer181.sha256)' qa.sh
sed -i 's/for f in duolite-leaf-online/for f in duolite-leaf-root-writer duolite-leaf-online/' image.sh
work=$(mktemp -d)
export ARCADE_SQ="$work/root.squashfs"
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid "$cache/root-Pairs179.squashfs" "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
python3 -B "$here/apply.py" qa-ota "$work/new"
while read -r hash file;do
    f=${file##*/}
    test -f "root/$file" && test ! -L "root/$file" && test ! -L "qa-ota/$f" || exit 1
    cmp "root/$file" "qa-ota/$f"
    cmp "$work/new/$f" "$cache/writer181/$f"
    cat "$work/new/$f" >"root/$file"
    cat "$work/new/$f" >"qa-ota/$f"
done <writer181.sha256
bash qa.sh root >qa2.log 2>&1
bash image.sh >image.log 2>&1
