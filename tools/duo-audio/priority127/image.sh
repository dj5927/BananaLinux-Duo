#!/bin/bash
# Build with unshare -m --propagation private in the existing Lite workspace.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/root-Priority127.squashfs"
test ! -e /mnt/g/Duo-Front-Priority127-PRIVATE-1226
mkdir lite127
cd lite127
mkdir root readback
cp -a ../lite125/{*.py,*.sha256,*.patch,*.h,lite-cores.json,engine,ps2,qa-ota,profile-arm,neon,test-surface,qa.sh,image.sh} .
cp "$here/apply.py" priority127.py
sed -i 's/Pad125/Priority127/g;s/0\.8\.0\.125-beta7/0.8.0.127-beta7/g;s/0\.8\.0\.124-beta7/0.8.0.125-beta7/g' image.sh compose.py
sed -i 's@../pad125/banana-ui@../pad127/banana-ui@' qa.sh
sed -i "s/receipt=dict(drop125/receipt=dict(priority127=sha('priority127.py'),drop125/;s/85424857b4028d93613aa8e39accb05d9e0e9f5d1a009e82cee1e1aa2751d261/a4b251b51b17a70741c41b02507e65f6355016ccc27f040c63eca2add9198018/" compose.py
work=$(mktemp -d)
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid "$cache/root-Pad125.squashfs" "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
cmp ../pad125/banana-ui root/usr/bin/banana-ui
install -m 0755 ../pad127/banana-ui root/usr/bin/banana-ui
cmp qa-ota/duolite-leaf-online root/usr/libexec/banana/duolite-leaf-online
bash qa.sh root >qa2.log 2>&1
bash image.sh >image.log 2>&1
