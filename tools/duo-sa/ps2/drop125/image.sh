#!/bin/bash
# Build with unshare -m --propagation private in the existing Lite workspace.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/root-Pad125.squashfs"
test ! -e /mnt/g/Duo-Front-Pad125-PRIVATE-1226
mkdir lite125
cd lite125
mkdir root readback
cp -a ../lite124/{*.py,*.sha256,*.patch,*.h,lite-cores.json,engine,ps2,qa-ota,profile-arm,neon,test-surface,qa.sh,image.sh} .
cp "$here/apply.py" drop125.py
sed -i 's/Ota124/Pad125/g;s/0\.8\.0\.124-beta7/0.8.0.125-beta7/g;s/0\.8\.0\.123-beta7/0.8.0.124-beta7/g' image.sh compose.py
sed -i 's@../pad121/banana-ui@../pad125/banana-ui@' qa.sh
sed -i "s/receipt=dict(ps2_123/receipt=dict(drop125=sha('drop125.py'),ps2_123/;s/bf9cc00e426b7497333384ed50cebcbe9b8df832ad877bdf1ad67443c692cb12/85424857b4028d93613aa8e39accb05d9e0e9f5d1a009e82cee1e1aa2751d261/" compose.py
work=$(mktemp -d)
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid "$cache/root-Ota124.squashfs" "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
cmp ../pad121/banana-ui root/usr/bin/banana-ui
install -m 0755 ../pad125/banana-ui root/usr/bin/banana-ui
cmp qa-ota/duolite-leaf-online root/usr/libexec/banana/duolite-leaf-online
bash qa.sh root >qa2.log 2>&1
bash image.sh >image.log 2>&1
