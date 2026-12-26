#!/bin/bash
set -euo pipefail
case "$1" in check|shared) ;; *) exit 2;; esac
export probe162=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d /dev/shm/pending162.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT
sed 's|^here=.*|here="$probe162/../pad161"|
/^sed -i .*ps2_resolution/i python3 -B "$probe162/inject.py" "$work"
/^sed -n .*python3/i python3 -B "$probe162/inject.py" "$work"
' "$probe162/../pad161/$1.sh" >"$tmp/check"
test "$(grep -c inject.py "$tmp/check")" = 1
bash "$tmp/check" 2>&1 | tee "$tmp/results"
expected=12
if [[ $1 == shared ]];then expected=24;fi
test "$(grep -c 'PASS pending162' "$tmp/results")" = "$expected"
test "$(grep -c 'PASS all four' "$tmp/results")" = "$expected"
