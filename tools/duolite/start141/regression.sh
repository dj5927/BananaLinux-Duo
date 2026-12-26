#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d /dev/shm/reg141.XXXXXX)
trap 'rm -rf "$tmp"' EXIT
export manifest="$PWD/lite141/start141.sha256"
for script in verify route; do
    sed -e 's|^here=.*|here=$1|' -e 's|root-Arcade140|root-Start141|g' -e 's|"$here/files.sha256"|"$manifest"|' "$here/../portrait140/$script.sh" >"$tmp/$script.sh"
    unshare -m --propagation private bash "$tmp/$script.sh" "$here/../portrait140"
done
sed -e 's|^here=.*|here=$1|' -e 's|root-Arcade140|root-Start141|g' -e 's/installed 140/installed 141/' "$here/../portrait140/dashboard.sh" >"$tmp/dashboard.sh"
unshare -m --propagation private bash "$tmp/dashboard.sh" "$here/../portrait140"
focus="$here/../../duo-sa/focus131"
sed -e 's|^here=.*|here=$1|' -e 's|root-Focus131|root-Start141|' -e 's|sm131/|sm139/|g' "$focus/korean.sh" >"$tmp/korean.sh"
unshare -m --propagation private bash "$tmp/korean.sh" "$focus"
