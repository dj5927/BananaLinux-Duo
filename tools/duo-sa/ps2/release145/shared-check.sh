#!/bin/bash
# Reuse the shared test harness without changing the reference images.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
base=$(realpath "$here/../../../sm7750/panel134")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
for script in korean audio ucm;do
    sed -e 's/sm134\//sm146\//g' -e 's@"$0"@"'"$base/$script.sh"'"@g' "$base/$script.sh" >"$tmp/$script.sh"
    unshare -m --propagation private bash "$tmp/$script.sh"
    echo "PASS-146 $script"
done
bash "$base/../ps2/home93.sh" sm146/A.sqfs sm146/direct
echo PASS-146-HOME
