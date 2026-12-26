#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
mkdir probe134 probe134/ui
cp -a sm134/ui/{src,rnds,third_party,rc-obj,duo-menu-obj} probe134/ui/
cp -aL sm134/ui/obj probe134/ui/
cd probe134
python3 -B - "$here/probe.inc" <<'PY'
import sys
from pathlib import Path
p=Path('ui/src/main.cpp')
s=p.read_text()
anchor='        else if (op == "fork-standalone-style-check")'
assert s.count(anchor)==1
p.write_text(s.replace(anchor,Path(sys.argv[1]).read_text()+anchor))
PY
sed 's/max_workers=2/max_workers=1/;s/pool.map(compile_one,files)/pool.map(compile_one,[c for c in files if c[-1]=="src\/main.cpp"])/' ../sm134/build.py >build.py
python3 -B build.py
