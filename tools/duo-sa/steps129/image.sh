#!/bin/bash
# Build with unshare -m --propagation private in the existing Lite workspace.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/root-Step129.squashfs"
test ! -e /mnt/g/Duo-Front-Step129-PRIVATE-1226
mkdir lite129
cd lite129
mkdir root readback
cp -a ../lite127/{*.py,*.sha256,*.patch,*.h,lite-cores.json,engine,ps2,qa-ota,profile-arm,neon,test-surface,qa.sh,image.sh} .
cp "$here/apply.py" step129.py
sed -i 's/Priority127/Step129/g;s/0\.8\.0\.127-beta7/0.8.0.129-beta7/g;s/0\.8\.0\.125-beta7/0.8.0.127-beta7/g' image.sh compose.py
sed -i 's@../pad127/banana-ui@../pad129/banana-ui@' qa.sh
sed -i "s/receipt=dict(priority127/receipt=dict(step129=sha('step129.py'),priority127/;s/a4b251b51b17a70741c41b02507e65f6355016ccc27f040c63eca2add9198018/7c1b5215a34c4cd6f8bdb8c5d527ff0bdd2fc30a9893cb5ed0940c93b805d0f8/" compose.py
work=$(mktemp -d)
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid "$cache/root-Priority127.squashfs" "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
cmp ../pad127/banana-ui root/usr/bin/banana-ui
install -m 0755 ../pad129/banana-ui root/usr/bin/banana-ui
cmp qa-ota/duolite-leaf-online root/usr/libexec/banana/duolite-leaf-online
bash qa.sh root >qa2.log 2>&1
bash image.sh >image.log 2>&1
