#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d /dev/shm/exit183.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/exit183"
ln -s "$here/../publisher" "$tmp/publisher"
cp "$here/../native182/"{*.py,*.h,*.inc,*.cpp,check.sh} "$tmp/exit183/"
cd "$tmp/exit183"
sed -i 's/native182-final/exit183-r2/g;s/root-Writer181/root-Native182/g;s/sm169/sm182/g' check.sh
python3 -B "$here/apply.py"
cd - >/dev/null
unshare -m --propagation private bash "$tmp/exit183/check.sh"
