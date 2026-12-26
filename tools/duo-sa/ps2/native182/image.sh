#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/root-Native182.squashfs"
test ! -e /mnt/g/Duo-Front-Native182-PRIVATE-1226
mkdir lite182
cd lite182
mkdir root readback
cp -a ../lite181/{*.py,*.sha256,*.patch,*.h,lite-cores.json,qa-ota,neon,test-surface,qa.sh,image.sh,clock133.sh} .
ln -s ../lite181/{ps2,engine,profile-arm} .
sed -i 's/Writer181/Native182/g;s/0\.8\.0\.181-beta7/0.8.0.182-beta7/g;s/0\.8\.0\.179-beta7/0.8.0.181-beta7/g' image.sh compose.py
sed -i "s/receipt=dict(writer181/receipt=dict(native182=sha('native182.sha256'),writer181/" compose.py
cp "$here/files.sha256" native182.sha256
sed -i '/^r=\$1/a (cd "$r" \&\& sha256sum -c ../native182.sha256)' qa.sh
work=$(mktemp -d)
export ARCADE_SQ="$work/root.squashfs"
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid "$cache/root-Writer181.squashfs" "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
engine=$cache/native182-final/lite.arm
(cd root && sha256sum -c ../psp167.sha256)
python3 -B "$here/stage.py" root "$engine" >"$work/list"
cmp native182.sha256 "$work/list"
sed -i '/armsx2-owner-manifest.json/d' psp167.sha256
sed -i "s@../perf-pair/lite2/armsx2-sdl@$engine@" image.sh
bash qa.sh root >qa2.log 2>&1
bash image.sh >image.log 2>&1
