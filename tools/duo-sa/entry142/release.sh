#!/bin/bash
set -euo pipefail
cd ui142
mkdir final
cp release/{input,sound-a1,carts}.o final/
python3 -B - <<'PY'
from pathlib import Path
p=Path("src/main.cpp")
s=p.read_text()
key='for(int i=0;i<3;++i)if(!pad(Key::DOWN))return 2;'
assert s.count(key)==1
p.write_text(s.replace(key,'// PS2 opens directly on internal resolution.'))
PY
python3 -B build.py "$PWD/final"
if grep -aq selection-check banana-ui;then exit 1;fi
echo "e2a5bdf5c966e090bf67dda6f5b87ee3afa24a77c6f6def31752b5fc82a99225  banana-ui"|sha256sum -c -
sha256sum banana-ui
