#!/bin/bash
# Change the test inputs only after all upstream harness checks.
set -euo pipefail
export TMPDIR=/dev/shm
here=$(dirname "$(realpath "$0")")
prev=$(realpath "$here/../../slot-view")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp -r "$prev"/{accept159,guard158,count157,trial156} "$tmp/"
cat >"$tmp/adjust.py" <<'PY'
from pathlib import Path
import sys
tmp=Path(sys.argv[1])
for name in ('stage.sh','entry.py'):
    p=tmp/name
    s=p.read_text().replace('sm155','sm168').replace('sm146','sm155').replace('Lab146.fat','Lab155.fat').replace('146 + 155','155 + 168')
    s=s.replace('89a74cda8b47a97b8d302b1780e24251ad6e5df60e208debb237b7d30059518e','5630ec00d01d5ebf5316581d8450e6a4725d3e85b600348bdb3d89742dd287ee')
    p.write_text(s)
PY
sed -i '/^if len(sys.argv)>2:/a\    import subprocess\n    subprocess.run([sys.executable,"-B",Path(__file__).resolve().parents[1]/"adjust.py",tmp],check=True)' "$tmp/accept159/prepare.py"
sed -n '/^sha256sum -c -/,+2p' "$here/pair.sh" |tail -2 >"$tmp/trial156/inputs.sha256"
bash "$tmp/accept159/check.sh" "$PWD/abl157/src.tar.gz"
