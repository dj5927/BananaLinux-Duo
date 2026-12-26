#!/bin/bash
# Build with unshare -m --propagation private in the existing Lite workspace.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/root-Focus131.squashfs"
test ! -e /mnt/g/Duo-Front-Focus131-PRIVATE-1226
mkdir lite131
cd lite131
mkdir root readback
cp -a ../lite130/{*.py,*.sha256,*.patch,*.h,lite-cores.json,engine,ps2,qa-ota,profile-arm,neon,test-surface,qa.sh,image.sh} .
cp "$here/apply.py" focus131.py
sed -i 's/Retry130/Focus131/g;s/0\.8\.0\.130-beta7/0.8.0.131-beta7/g;s/0\.8\.0\.129-beta7/0.8.0.130-beta7/g' image.sh compose.py
sed -i 's@../pad129/banana-ui@../pad131/banana-ui@' qa.sh
sed -i "s/receipt=dict(retry130/receipt=dict(focus131=sha('focus131.py'),retry130/;s/7c1b5215a34c4cd6f8bdb8c5d527ff0bdd2fc30a9893cb5ed0940c93b805d0f8/375c6354d326dda360dbe9a60a27b776214392811bad5f08e3b40b7190897b06/" compose.py
work=$(mktemp -d)
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid "$cache/root-Retry130.squashfs" "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
cmp ../pad129/banana-ui root/usr/bin/banana-ui
install -m 0755 ../pad131/banana-ui root/usr/bin/banana-ui
cmp qa-ota/duolite-leaf-online root/usr/libexec/banana/duolite-leaf-online
bash qa.sh root >qa2.log 2>&1
bash image.sh >image.log 2>&1
