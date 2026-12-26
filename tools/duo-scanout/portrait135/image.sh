#!/bin/bash
# Build with unshare -m --propagation private in the existing Lite workspace.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/root-Gpu136.squashfs"
test ! -e /mnt/g/Duo-Front-Gpu136-PRIVATE-1226
mkdir lite136
cd lite136
mkdir root readback
cp -a ../lite133/{*.py,*.sha256,*.patch,*.h,lite-cores.json,engine,ps2,qa-ota,profile-arm,neon,test-surface,qa.sh,image.sh} .
cp ../lite133/clock133.sh .
cp "$here/files.sha256" gpu135.sha256
sed -i 's@../perf-satdc/lite-overlay/@../portrait135/overlay/@' qa.sh
sed -i '3i (cd "$r" \&\& sha256sum -c ../gpu135.sha256)' qa.sh
sed -i 's/Clock133/Gpu136/g;s/0\.8\.0\.133-beta7/0.8.0.136-beta7/g;s/0\.8\.0\.131-beta7/0.8.0.133-beta7/g' image.sh compose.py
sed -i "s/receipt=dict(clock133/receipt=dict(gpu135=sha('gpu135.sha256'),clock133/" compose.py
work=$(mktemp -d)
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid "$cache/root-Clock133.squashfs" "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
cmp ../pad131/banana-ui root/usr/bin/banana-ui
cmp clock133.sh root/usr/bin/banana-perf
(cd ../portrait135/overlay && sha256sum -c "$here/files.sha256")
while read -r hash file;do
    test -f "root/$file" && test ! -L "root/$file"
    install -m "$(stat -c %a "root/$file")" "../portrait135/overlay/$file" "root/$file"
done <gpu135.sha256
cmp qa-ota/duolite-leaf-online root/usr/libexec/banana/duolite-leaf-online
bash qa.sh root >qa2.log 2>&1
bash image.sh >image.log 2>&1
