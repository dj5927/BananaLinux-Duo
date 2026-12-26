#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
entry=$(realpath "$here/../../entry142")
export candidate=$(realpath "$1/lite")
cmp "$candidate/banana-ui" ui145/banana-ui
cmp "$candidate/src/ps2-release.h" "$here/ps2-release.h"
tmp=$(mktemp -d /dev/shm/pad145.XXXXXXXX)
export TMPDIR=$tmp
trap 'rm -rf "$tmp"' EXIT
sed -e 's|^here=.*|here=$1|' -e 's|cp -a ui142/|cp -a "$candidate"/|' \
    -e 's|cp ui142/final/|cp "$candidate"/obj/|' -e 's/root-Entry142/root-Release145/g' \
    "$entry/edges.sh" >"$tmp/run.sh"
bash "$tmp/run.sh" "$entry"
