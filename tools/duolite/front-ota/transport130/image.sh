#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/root-Retry130.squashfs"
test ! -e /mnt/g/Duo-Front-Retry130-PRIVATE-1226
mkdir lite130
cd lite130
mkdir root readback
cp -a ../lite129/{*.py,*.sha256,*.patch,*.h,lite-cores.json,engine,ps2,qa-ota,profile-arm,neon,test-surface,qa.sh,image.sh} .
cp "$here/apply.py" retry130-stage.py
cp "$here/retry.py" retry130.py
sed -i 's/Step129/Retry130/g;s/0\.8\.0\.129-beta7/0.8.0.130-beta7/g;s/0\.8\.0\.127-beta7/0.8.0.129-beta7/g' image.sh compose.py
sed -i "s/receipt=dict(step129/receipt=dict(retry130=sha('retry130.py'),stage130=sha('retry130-stage.py'),step129/" compose.py
work=$(mktemp -d)
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid "$cache/root-Step129.squashfs" "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
for base in qa-ota root/usr/libexec/banana;do
    python3 -B "$here/apply.py" "$base/duolite-leaf-online"
done
cmp ../pad129/banana-ui root/usr/bin/banana-ui
cmp qa-ota/duolite-leaf-online root/usr/libexec/banana/duolite-leaf-online
bash qa.sh root >qa2.log 2>&1
bash image.sh >image.log 2>&1
