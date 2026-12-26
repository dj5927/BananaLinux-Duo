#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/root-Face138.squashfs"
test ! -e /mnt/g/Duo-Front-Face138-PRIVATE-1226
mkdir lite138
cd lite138
mkdir root readback
cp -a ../lite137/{*.py,*.sha256,*.patch,*.h,lite-cores.json,engine,ps2,qa-ota,profile-arm,neon,test-surface,qa.sh,image.sh,clock133.sh} .
cp "$here/files.sha256" face138.sha256
sed -i '3i (cd "$r/usr/libexec/banana" \&\& sha256sum -c "$OLDPWD/face138.sha256")' qa.sh
sed -i 's/Select137/Face138/g;s/0\.8\.0\.137-beta7/0.8.0.138-beta7/g;s/0\.8\.0\.136-beta7/0.8.0.137-beta7/g' image.sh compose.py
sed -i "s/receipt=dict(selection137/receipt=dict(layout138=sha('face138.sha256'),selection137/" compose.py
work=$(mktemp -d)
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid "$cache/root-Select137.squashfs" "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
python3 -B "$here/stage.py" root "$work/out"
(cd "$work/out" && sha256sum -c "$here/files.sha256")
bin=root/usr/libexec/banana
test ! -e "$bin/face138.py"
install -m 0644 "$work/out/face138.py" "$bin/"
for f in run-owner-ppsspp run-owner-armsx2;do
    install -m "$(stat -c %a "$bin/$f")" "$work/out/$f" "$bin/$f"
done
bash qa.sh root >qa2.log 2>&1
bash image.sh >image.log 2>&1
