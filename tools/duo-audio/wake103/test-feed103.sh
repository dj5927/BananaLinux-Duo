#!/bin/bash
# Synthetic future package only. No network or writes to the installed feed.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp -a "$1" "$tmp/qa"
python3 -B - "$tmp/qa/test-direct-prebuilt-root.py" "$2" <<'PY'
import json,sys
from pathlib import Path
p=Path(sys.argv[1])
identity=json.loads(Path(sys.argv[2]).read_bytes())
if (identity['board'],identity['family'],identity['mode'],identity['release'])!=(
    'duolite','duolite-rgds-v1','private-owner-only-test','0.8.0.103-beta7'):
    raise ValueError('wrong starting image')
s=p.read_text()
key="self.version='0.8.0.41-beta11';self.current='0.8.0.41-beta10'"
if s.count(key)!=1:
    raise ValueError('unrecognized fixture')
p.write_text(s.replace(key,"self.version='0.8.0.104-beta7';self.current="+repr(identity['release'])))
PY
python3 -B "$here/../../duolite/front-ota/test-index96.py" "$tmp/qa"
