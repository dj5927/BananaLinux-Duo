#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d /dev/shm/reg152.XXXXXX)
trap 'rm -rf "$tmp"' EXIT
export manifest="$PWD/lite150/cadence150.sha256"
for script in verify route; do
    sed -e 's|^here=.*|here=$1|' -e 's|root-Arcade140|root-Flip152|g' -e 's|"$here/files.sha256"|"$manifest"|' "$here/../../duolite/portrait140/$script.sh" >"$tmp/$script.sh"
    unshare -m --propagation private bash "$tmp/$script.sh" "$here/../../duolite/portrait140"
done
entry=$(realpath "$here/../../duo-sa/entry142")
sed -e 's|^here=.*|here=$1|' -e 's/root-Start141/root-Flip152/g' -e 's|${UI142:-ui142/banana-ui}|$root/usr/bin/banana-ui|' -e 's/entry 142/flip 152/g' "$entry/dashboard.sh" >"$tmp/dashboard.sh"
unshare -m --propagation private bash "$tmp/dashboard.sh" "$entry"
unshare -m --propagation private bash "$here/compare.sh"
bash "$here/../../duolite/rows149/transport.sh"
unshare -m --propagation private bash "$here/test.sh"
