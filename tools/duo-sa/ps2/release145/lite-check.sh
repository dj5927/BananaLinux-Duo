#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
entry=$(realpath "$here/../../entry142")
tmp=$(mktemp -d /dev/shm/check145.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT
sed -e 's|^here=.*|here=$1|' -e 's/root-Start141/root-Release145/g' -e 's|${UI142:-ui142/banana-ui}|$root/usr/bin/banana-ui|' -e 's/entry 142/release 145/g' "$entry/dashboard.sh" >"$tmp/dashboard.sh"
unshare -m --propagation private bash "$tmp/dashboard.sh" "$entry"
unshare -m --propagation private bash "$here/compare.sh"
