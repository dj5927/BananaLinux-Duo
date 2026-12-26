#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d /dev/shm/accept159.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT
prev=$(realpath "$here/../guard158")
echo "51a25da9800bed0ef1d37e8a7485bb23ec14d7bd66161c045a8fce02504c4344  $prev/check.sh
d9f2f36c535e6b1a81ec5b5f031930a38e4eb062531edfbee39406e0b9c75e75  $here/../count157/count.py
d2b5c24d7d06013d44e98977b5b633290b1b5bac05f54de180a43a6b2baa872c  $here/../trial156/entry.py" |sha256sum -c -
export ACCEPT159=$here
unset PYTHONOPTIMIZE
sed 's|^here=.*|here=$2|
/^sed .*here=/i python3 -B "$ACCEPT159/prepare.py" "$tmp"
' "$prev/check.sh" >"$tmp/run"
sed -i '/^bash /i python3 -B "$ACCEPT159/prepare.py" "$tmp" stage' "$tmp/run"
bash "$tmp/run" "$1" "$prev"
