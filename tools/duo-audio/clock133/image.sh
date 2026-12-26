#!/bin/bash
# Build with unshare -m --propagation private in the existing Lite workspace.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/root-Clock133.squashfs"
test ! -e /mnt/g/Duo-Front-Clock133-PRIVATE-1226
mkdir lite133
cd lite133
mkdir root readback
cp -a ../lite131/{*.py,*.sha256,*.patch,*.h,lite-cores.json,engine,ps2,qa-ota,profile-arm,neon,test-surface,qa.sh,image.sh} .
cp "$here/../../../system/rootfs/usr/bin/banana-perf" clock133.sh
sed -i 's/Focus131/Clock133/g;s/0\.8\.0\.131-beta7/0.8.0.133-beta7/g;s/0\.8\.0\.130-beta7/0.8.0.131-beta7/g' image.sh compose.py
sed -i "s/receipt=dict(focus131/receipt=dict(clock133=sha('clock133.sh'),focus131/" compose.py
work=$(mktemp -d)
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid "$cache/root-Focus131.squashfs" "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
cmp ../pad131/banana-ui root/usr/bin/banana-ui
test "$(sha256sum root/usr/bin/banana-perf | cut -d' ' -f1)" = 890e1e9ded6ef5328c4cca6939804e9b764d88cd346136f38c5cbdaa4078362c
install -m 0755 clock133.sh root/usr/bin/banana-perf
cmp qa-ota/duolite-leaf-online root/usr/libexec/banana/duolite-leaf-online
bash qa.sh root >qa2.log 2>&1
bash image.sh >image.log 2>&1
