#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d /dev/shm/installed142.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT
sed -e 's|^here=.*|here=$1|' -e 's/root-Start141/root-Entry142/g' -e 's|${UI142:-ui142/banana-ui}|$root/usr/bin/banana-ui|' "$here/dashboard.sh" >"$tmp/dashboard.sh"
unshare -m --propagation private bash "$tmp/dashboard.sh" "$here"
focus="$here/../focus131"
sed -e 's|^here=.*|here=$1|' -e 's|root-Focus131|root-Entry142|' -e 's|sm131/|sm139/|g' "$focus/korean.sh" >"$tmp/korean.sh"
unshare -m --propagation private bash "$tmp/korean.sh" "$focus"
