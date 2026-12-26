#!/bin/bash
# Run inside a private mount namespace from the independent sm121 workspace.
set -euo pipefail
v="$P/tools/sm7750/rpg118"
U="$P/tools/sm7750/psp"
cache=/mnt/g/Duo-Front-raw-cache18
export TMPDIR=/dev/shm
grep -qx HOME121-PASS home.log
test ! -e "$cache/Lab121.sqfs"
test ! -e "$cache/Lab121.fat"
test ! -e /mnt/g/Duo-Front-SM7750-Lab121-PRIVATE-1226
mkdir root boot
cp ../sm120/boot/*.{h,c,sh} boot/
cp ../sm120/{esp.py,pins.py,verify-data-image.py,verify-esp.py,image.py,qa98.sh,integrated.sh,profile.sh,profiles.py} .
cp ../sm118/{gate.py,gate101.py,library.sh,pack.sh} .
sed -i 's/120/121/g' boot/build.sh esp.py pins.py verify-esp.py image.py qa98.sh
sed -i 's/118/121/g' pack.sh
ln -s ../sm118/A.sqfs B.sqfs
ln -s ../sm-launch48/data.exfat .
sha256sum -c <<'SUMS'
2ed24b7d961fb472a2e6162646dfc3aa4ad42c16a951ef68d6c0fe53a5ff2a7a  B.sqfs
205c8736acf02dad4a79896ab9018d7758d7394b66153f78baea62c0a875a442  direct
SUMS
work=$(mktemp -d)
mkdir "$work"/{base,upper,work}
mount -t squashfs -o ro,loop,nodev,nosuid B.sqfs "$work/base"
trap 'if mountpoint -q root;then umount root;fi; umount "$work/base" && rm -rf "$work"' EXIT
mount -t overlay overlay -o "lowerdir=$work/base,upperdir=$work/upper,workdir=$work/work" root
cmp ../sm118/direct root/usr/bin/banana-ui
install -m755 direct root/usr/bin/banana-ui.new121
mv root/usr/bin/banana-ui.new121 root/usr/bin/banana-ui
bash "$v/../dc116/check.sh" "$PWD/root" ui/src "$work/scanDC"
bash "$v/check.sh" "$PWD/root" ui/src "$work/scan114"
bash "$v/../scumm114/check.sh" "$PWD/root" ui/src "$work/scanScumm"
cmp direct root/usr/bin/banana-ui
python3 -B gate101.py root ui/src
python3 -B gate.py root ui/src
python3 -B ../sm-ui65/gate.py root ui/src
python3 -B ../sm-pirry64/test_routes.py root ui/src
timeout 30 python3 -B "$U/test100.py" root ../psp99/probe99 "$PWD/root"
bash library.sh root "$work/scan"
echo QA-PASS
source pack.sh
