#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d /dev/shm/reg149.XXXXXX)
trap 'rm -rf "$tmp"' EXIT
export manifest="$PWD/lite149/rows149.sha256"
for script in verify route; do
    sed -e 's|^here=.*|here=$1|' -e 's|root-Arcade140|root-Rows149|g' -e 's|"$here/files.sha256"|"$manifest"|' "$here/../portrait140/$script.sh" >"$tmp/$script.sh"
    unshare -m --propagation private bash "$tmp/$script.sh" "$here/../portrait140"
done
entry=$(realpath "$here/../../duo-sa/entry142")
sed -e 's|^here=.*|here=$1|' -e 's/root-Start141/root-Rows149/g' -e 's|${UI142:-ui142/banana-ui}|$root/usr/bin/banana-ui|' -e 's/entry 142/rows 149/g' "$entry/dashboard.sh" >"$tmp/dashboard.sh"
unshare -m --propagation private bash "$tmp/dashboard.sh" "$entry"
unshare -m --propagation private bash "$here/compare.sh"
bash "$here/transport.sh"
