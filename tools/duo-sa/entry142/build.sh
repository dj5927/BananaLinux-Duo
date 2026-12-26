#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
mkdir ui142
cp -a ui140/{src,third_party,rnds,build.py} ui142/
cd ui142
mkdir old fixed release
for d in old fixed release;do cp ../ui140/obj/{carts,sound-a1,input}.o "$d/";done
cp ../ui140/obj/{main,settings_gamepanel}.o release/
cp ../ui140/obj/settings_gamepanel.o old/
python3 -B - "$here" <<'PY'
from pathlib import Path
import sys
base=Path(sys.argv[1])
probe=(base.parent/'selection137/probe.inc').read_text()
for p,key,add in [('main.cpp','        else if (op == "fork-standalone-style-check")',probe[:probe.index('                for(int row:')]+(base/'probe.inc').read_text()),('settings.h','        bool ownerPageOpen()', '        int testRow() const {return gSaRow;}\n')]:
    path=Path('src')/p
    s=path.read_text()
    assert s.count(key)==1
    path.write_text(s.replace(key,add+key))
PY
python3 -B build.py "$PWD/old"
mv banana-ui old/
cp old/main.o fixed/
echo '61f67648e52cd7b5df9b2f5d33d20906b88090d45271ee8eafbe6a27f7e453f7  src/settings_gamepanel.cpp'|sha256sum -c -
sed -i 's/if(hit==2){gSaRow=0;gRpgPage=3;/if(hit==2){gSaRow=(gSysId=="ps2"?3:0);gRpgPage=3;/' src/settings_gamepanel.cpp
grep -F 'gSaRow=(gSysId=="ps2"?3:0);gRpgPage=3;' src/settings_gamepanel.cpp
python3 -B build.py "$PWD/fixed"
mv banana-ui fixed/
cp ../ui140/src/{settings.h,main.cpp} src/
