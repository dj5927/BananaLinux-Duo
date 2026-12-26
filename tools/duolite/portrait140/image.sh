#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/root-Arcade140.squashfs"
test ! -e /mnt/g/Duo-Front-Arcade140-PRIVATE-1226
(cd portrait140/overlay && sha256sum -c "$here/files.sha256")
mkdir lite140
cd lite140
mkdir root readback
cp -a ../lite138/{*.py,*.sha256,*.patch,*.h,lite-cores.json,engine,ps2,qa-ota,profile-arm,neon,test-surface,qa.sh,image.sh,clock133.sh} .
cp "$here/files.sha256" arcade140.sha256
sed -i '3i (cd "$r" \&\& sha256sum -c ../arcade140.sha256)' qa.sh
sed -i 's@lite137-release/banana-ui@ui140/banana-ui@' qa.sh
sed -i 's/Face138/Arcade140/g;s/0\.8\.0\.138-beta7/0.8.0.140-beta7/g;s/0\.8\.0\.137-beta7/0.8.0.138-beta7/g' image.sh compose.py
sed -i "s/receipt=dict(layout138/receipt=dict(arcade140=sha('arcade140.sha256'),layout138/;s/bd680dacdf5bd81bf9a81f7ca32947d753d1318ca21beea18219e3e22903e3bb/0410e4d4e2f0bdc496b9d35342df239a0690c3a00321bad02f75a7f8b00601f7/" compose.py
work=$(mktemp -d)
mkdir "$work"/{base,upper,work}
# Keep compression scratch local to WSL. Copy in small blocks before use.
sed -i '/^subprocess.run(\["mksquashfs"/s@"/mnt/g/Duo-Front-raw-cache18/root-Arcade140.squashfs"@os.environ["ARCADE_SQ"],"-mem","128M"@' compose.py
export ARCADE_SQ="$work/root.squashfs"
sed -i '/^new=P(.*root-Arcade140.squashfs/a with open(os.environ["ARCADE_SQ"],"rb") as f,new.open("xb") as g:shutil.copyfileobj(f,g,65536)\nchecked(sha(new)==sha(os.environ["ARCADE_SQ"]))' compose.py
sed -i 's/4\*1024\*1024/128*1024/g' compose.py
mount -t squashfs -o ro,loop,nodev,nosuid "$cache/root-Face138.squashfs" "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
while read -r hash path;do
    source=../portrait140/overlay/$path
    install -m "$(stat -c %a "$source")" "$source" "root/$path"
done <arcade140.sha256
bash qa.sh root >qa2.log 2>&1
bash image.sh >image.log 2>&1
