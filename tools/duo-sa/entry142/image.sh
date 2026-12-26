#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/root-Entry142.squashfs"
test ! -e /mnt/g/Duo-Front-Entry142-PRIVATE-1226
mkdir lite142
cd lite142
mkdir root readback
cp -a ../lite141/{*.py,*.sha256,*.patch,*.h,lite-cores.json,engine,ps2,qa-ota,profile-arm,neon,test-surface,qa.sh,image.sh,clock133.sh} .
sed -i 's/Start141/Entry142/g;s/0\.8\.0\.141-beta7/0.8.0.142-beta7/g;s/0\.8\.0\.140-beta7/0.8.0.141-beta7/g' image.sh compose.py
old=0410e4d4e2f0bdc496b9d35342df239a0690c3a00321bad02f75a7f8b00601f7
new=e2a5bdf5c966e090bf67dda6f5b87ee3afa24a77c6f6def31752b5fc82a99225
echo "$new  ../ui142/banana-ui" |sha256sum -c -
sed -i "s/receipt=dict(start141/receipt=dict(entry142=sha('entry142.sha256'),start141/;s/$old/$new/g" compose.py
sed "s/$old/$new/g" start141.sha256 >entry142.sha256
sed -i 's/start141.sha256/entry142.sha256/g;s/ui140/ui142/g' qa.sh
work=$(mktemp -d)
export ARCADE_SQ="$work/root.squashfs"
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid "$cache/root-Start141.squashfs" "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
(cd root && sha256sum -c ../start141.sha256)
install -m755 ../ui142/banana-ui root/usr/bin/banana-ui
bash qa.sh root >qa2.log 2>&1
bash image.sh >image.log 2>&1
