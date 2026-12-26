#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
entry=$(realpath "$here/../../duo-sa/entry142")
tmp=$(mktemp -d /dev/shm/pad150.XXXXXXXX)
export TMPDIR=$tmp
trap 'rm -rf "$tmp"' EXIT
cp -a "$entry" "$tmp/entry142"
ln -s "$entry/../selection137" "$tmp/selection137"
mkdir -p "$tmp/ui142/final"
cp -a ui142/{src,build.py,rnds,third_party} "$tmp/ui142/"
cp ui142/final/{input,sound-a1,carts,settings_gamepanel}.o "$tmp/ui142/final/"
src="$tmp/ui142/src"
python3 -B "$entry/../ps2/ready143/apply.py" "$src" lite
cp "$entry/../ps2/release145/ps2-release.h" "$src/"
cp "$here"/../../../buildroot/board/duolite/fbneo-dual-{picture,transport}.h "$src/"
python3 -B "$here/../rows149/render.py" "$src/fbneo-dual-picture.h"
sed -i -e "s|cp -a ui142/|cp -a $tmp/ui142/|" -e "s|cp ui142/final/|cp $tmp/ui142/final/|" -e 's/root-Entry142/root-Cadence150/g' "$tmp/entry142/edges.sh"
sed -i '/grep -E "ps2_resolution/a\    for key in ee_cycle_rate ee_cycle_skip turbo_speed;do grep -Fx "7073322f466978747572652e69736f.$key = auto" "$out/data/rpg-per-game.conf";done' "$tmp/entry142/test.sh"
python3 - "$tmp/entry142/probe.inc" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
needle='if(!pad(Key::RIGHT)||!pad(Key::UP)'
assert s.count(needle)==1
p.write_text(s.replace(needle,'''for(int row=3;row<=6;row++){
                        if(settings.testRow()!=row||!pad(Key::RIGHT)||!pad(Key::LEFT))return 10+row;
                        if(row<6 && !pad(Key::DOWN))return 20+row;
                    }
                    for(int row=5;row>=3;row--)if(!pad(Key::UP)||settings.testRow()!=row)return 30+row;
                    '''+needle))
PY
bash "$tmp/entry142/edges.sh"
