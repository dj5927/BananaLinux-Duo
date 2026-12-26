#!/bin/bash
set -euo pipefail
export TMPDIR=/dev/shm
here=$(dirname "$(realpath "$0")")
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
ps2=$here/../../../duo-sa/ps2
sed 's/root-Flip152/root-Psp167/g;s/sm155/sm168/g' "$ps2/pending162/bridge.py" >"$temp/bridge.py"
python3 -B "$temp/bridge.py"
bash "$here/ui.sh" pending 2>&1 |tee "$temp/log"
for check in 'PASS pending162' 'PASS entry psp' 'PASS all four';do
    test "$(grep -c "$check" "$temp/log")" = 24
done
echo PASS-168-REGRESSION
