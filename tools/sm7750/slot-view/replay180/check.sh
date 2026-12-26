#!/bin/bash
set -euo pipefail
export TMPDIR=/dev/shm
export replay=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export prev159=$(realpath "$replay/../accept159")
sed -e 's|^here=.*|here=$prev159|' -e '/^bash .*tmp.*run/i sed -i '\''/^bash .*stage.sh/i python3 -B "$replay/prepare.py" "$tmp"'\'' "$tmp/run"' "$prev159/check.sh" >"$tmp/replay"
bash "$tmp/replay" "$PWD/abl157/src.tar.gz"
