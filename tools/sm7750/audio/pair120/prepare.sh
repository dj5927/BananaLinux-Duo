#!/bin/bash
# Use the existing private build tree. Never modify either input.
set -euo pipefail
here=$(realpath "$(dirname "$0")")
cache=/mnt/g/Duo-Front-raw-cache18
test ! -e /mnt/g/Duo-Front-SM7750-Lab120-PRIVATE-1226
for f in "$cache"/{Lab120.fat,Pad120-check-init-65.arm,Pad120-check-init-66.arm};do
    test ! -e "$f" && test ! -L "$f" || exit 1
done
mkdir sm120
cd sm120
mkdir boot
cp ../sm118/boot/*.{c,h,sh} boot/
cp ../sm118/{esp.py,verify-esp.py,verify-data-image.py,image.py,pins.py,qa98.sh,integrated.sh,profile.sh,profiles.py} .
grep -q '^python3 -B pins.py$' ../sm118/pack.sh
sed -n '/^python3 -B pins.py$/,$p' ../sm118/pack.sh >pack.sh
ln -s ../sm118/A.sqfs A.sqfs
ln -s ../sm116/A.sqfs B.sqfs
ln -s ../sm-launch48/data.exfat .
sed -i 's/118/120/g' boot/build.sh pins.py qa98.sh pack.sh esp.py image.py verify-esp.py
sed 's/A.sqfs/B.sqfs/g' profile.sh >profileB.sh
cp "$here"/{build120.sh,checkB.sh} .
