#!/bin/bash
# Run in a private mount namespace from the Lite builds directory.
set -euo pipefail
export TMPDIR=/dev/shm
z=$(dirname "$(realpath "$0")")
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/root-Ota124.squashfs"
test ! -e /mnt/g/Duo-Front-Ota124-PRIVATE-1226
mkdir lite124
cd lite124
mkdir root readback
cp -a ../lite123/{*.py,*.sha256,*.patch,*.h,lite-cores.json,engine,ps2,qa-ota,profile-arm,neon,test-surface,qa.sh,image.sh} .
cp "$z/../fix.py" "$z/../test-factory.py" .
sed -i 's/Pair123/Ota124/g;s/0\.8\.0\.123-beta7/0.8.0.124-beta7/g;s/0\.8\.0\.122-beta7/0.8.0.123-beta7/g' image.sh compose.py
work=$(mktemp -d)
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid "$cache/root-Pair123.squashfs" "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
python3 -B - <<'PY'
from pathlib import Path
from fix import transport
for folder in ['qa-ota','root/usr/libexec/banana']:
    path = Path(folder)/'duolite-leaf-online'
    text = path.read_text()
    for old,new,n in transport:
        if text.count(old) != n:
            raise ValueError(old)
        text = text.replace(old,new)
    compile(text,str(path),'exec')
    path.write_text(text)
PY
cmp qa-ota/duolite-leaf-online root/usr/libexec/banana/duolite-leaf-online
python3 -B qa-ota/test-direct-prebuilt-root.py
bash qa.sh root >qa2.log 2>&1
bash image.sh >image.log 2>&1
