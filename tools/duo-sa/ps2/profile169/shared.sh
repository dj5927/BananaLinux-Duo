#!/bin/bash
# Private namespace, existing shared 131 build workspace. Keep B exactly 131.
set -euo pipefail
export TMPDIR=/dev/shm
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e "$cache/Lab169.sqfs"
test ! -e /mnt/g/Duo-Front-SM7750-Lab169-PRIVATE-1226
here=$(dirname "$(realpath "$0")")
mkdir sm169
ln -s "$cache/profile169/shared" sm169/direct
cd sm169
mkdir root boot
cp ../sm131/boot/*.{h,c,sh} boot/
cp ../sm131/{esp.py,pins.py,verify-data-image.py,verify-esp.py,image.py,qa98.sh,integrated.sh,profile.sh,profiles.py,pack.sh} .
sed -i 's/Lab131/Lab169/g;s/sm131/sm169/g;s/Pad131/Pad169/g;s/lab-131/lab-169/g;s/trial131/trial169/g;s/LAB131-/LAB169-/g' boot/build.sh esp.py pins.py verify-esp.py image.py qa98.sh pack.sh
ln -s ../sm131/A.sqfs B.sqfs
ln -s ../sm-launch48/data.exfat .
work=$(mktemp -d)
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid ../sm168/A.sqfs "$work/base"
trap 'if mountpoint -q root;then umount root;fi;umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
cmp ../sm168/direct root/usr/bin/banana-ui
ln -s "$cache/profile169/shared-files" "$work/stage"
(cd "$work/stage";sha256sum -c "$here/shared.sha256")
cmp direct "$work/stage/usr/bin/banana-ui"
while read -r digest path;do
    test -f "root/$path" && test ! -L "root/$path" || exit 1
    install -m "$(stat -c %a "root/$path")" "$work/stage/$path" "root/$path"
done <"$here/shared.sha256"
(cd root;sha256sum -c "$here/shared.sha256")
source pack.sh
