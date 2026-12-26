#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
ref=$here/../session173
python3 -B "$here/test.py"
python3 -B "$here/../restart153/policy.py"
tmp=$(mktemp /dev/shm/audio184.XXXXXXXX)
trap 'rm -f "$tmp"' EXIT
sed 's|^export stage173=.*|export stage173=$1|;s/sm169/sm183/g' "$ref/run.sh" >"$tmp"
if [[ ${1:-} == active ]];then
    export hook="$here/active.py"
    sed -i '/^unshare/i python3 -B "$hook" "$sandbox173/run.py"' "$tmp"
fi
bash "$tmp" "$ref"
