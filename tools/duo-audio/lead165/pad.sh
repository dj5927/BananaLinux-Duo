#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
ps2=$(realpath "$here/../../duo-sa/ps2")
export TMPDIR=/dev/shm
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export audio164=$here
mkdir -p "$tmp/tools/duo-sa/ps2"
ln -s "$ps2/../../duolite" "$tmp/tools/duolite"
ln -s "$ps2/../../../buildroot" "$tmp/buildroot"
for d in entry142 selection137;do ln -s "$ps2/../$d" "$tmp/tools/duo-sa/$d";done
for d in ready143 release145;do ln -s "$ps2/$d" "$tmp/tools/duo-sa/ps2/$d";done
cp -a "$ps2"/{pending162,pad161} "$tmp/tools/duo-sa/ps2/"
sed -i '/^(cd "\$work\/lite"/i python3 -B "$audio164/apply.py" "$work/lite/src"\nrm "$work/lite/obj/sound-a1.o"
s/Flip152/Lead165/g' "$tmp/tools/duo-sa/ps2/pad161/check.sh"
bash "$tmp/tools/duo-sa/ps2/pending162/run.sh" check
