#!/bin/bash
# Reuse the shared test harness without changing the reference images.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
base=$(realpath "$here/../../panel134")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
for script in korean audio ucm;do
    sed -e 's/sm134\//sm155\//g' -e 's@"$0"@"'"$base/$script.sh"'"@g' "$base/$script.sh" >"$tmp/$script.sh"
    unshare -m --propagation private bash "$tmp/$script.sh"
    echo "PASS-155 $script"
done
bash "$base/../ps2/home93.sh" sm155/A.sqfs sm155/direct
echo PASS-155-HOME
