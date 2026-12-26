#!/bin/bash
set -euo pipefail
export TMPDIR=/dev/shm
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
here=$(dirname "$(realpath "$0")")
ps2=$(realpath "$here/..")
rows=$(realpath "$ps2/../../duolite/rows149")
board=$(realpath "$ps2/../../../buildroot/board/duolite")
ln -s "$PWD/horizontal59" "$work/horizontal59"
mkdir -p "$work/lite/obj" "$work/selection137" "$work/entry142"
cp -a ui142/{src,build.py,rnds,third_party} "$work/lite/"
cp ui142/final/{input,carts,sound-a1}.o "$work/lite/obj/"
python3 -B "$ps2/ready143/apply.py" "$work/lite/src" lite
cp "$ps2/release145/ps2-release.h" "$work/lite/src/"
cp "$board"/fbneo-dual-{picture,transport}.h "$work/lite/src/"
python3 -B "$rows/render.py" "$work/lite/src/fbneo-dual-picture.h"
sed -i "s|c=c.copy()|c=c.copy();c.insert(1,'-ffile-prefix-map=$work=/dev/shm/rows149.KbkqDKWs')|" "$work/lite/build.py"
(cd "$work/lite";python3 -B build.py "$PWD/obj")
unsquashfs -cat /mnt/g/Duo-Front-raw-cache18/root-Flip152.squashfs usr/bin/banana-ui | cmp - "$work/lite/banana-ui"
echo 'PASS exact Flip152 UI'
export candidate=$work/lite
cp "$ps2/../selection137/probe.inc" "$work/selection137/"
cp "$ps2/../entry142/"{probe.inc,test.sh,pad.inc} "$work/entry142/"
sed '/if(sys=="ps2" \&\& !pad(Key::RIGHT))return 8;/r '"$here/extra.inc" "$ps2/../entry142/probe.inc" >"$work/entry142/probe.inc"
sed -i '/grep -E .*ps2_resolution/a\    python3 -B "$VERIFY161" "$out/data/rpg-per-game.conf"' "$work/entry142/test.sh"
export VERIFY161=$here/verify.py
sed -e 's|^here=.*|here=$1|' -e 's|cp -a ui142/|cp -a "$candidate"/|' \
    -e 's|cp ui142/final/|cp "$candidate"/obj/|' -e 's/root-Entry142/root-Flip152/g' \
    "$ps2/../entry142/edges.sh" >"$work/run.sh"
bash "$work/run.sh" "$work/entry142"
