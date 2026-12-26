#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
prev=$here/../flip152
tmp=$(mktemp -d /dev/shm/verify166.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT
sed -e 's|^here=.*|here=$1|' -e 's/root-Flip152/root-Strip166/g;s/root-Cadence150/root-Lead165/g' \
    -e 's|lite152/flip152|lite166/strip166|;s|ui149/banana-ui|/mnt/g/Duo-Front-raw-cache18/lead165/banana-ui|' "$prev/compare.sh" >"$tmp/compare.sh"
unshare -m --propagation private bash "$tmp/compare.sh" "$here"
sed -e 's|^here=.*|here=$1|' -e 's|lite150/cadence|lite166/cadence|g;s/root-Flip152/root-Strip166/g;s/flip 152/strip 166/g' \
    -e '/^unshare .*compare.sh/,$d' "$prev/regression.sh" >"$tmp/run.sh"
bash "$tmp/run.sh" "$prev"
sed 's|^here=.*|here=$1|;s/root-Flip152/root-Strip166/g;s|cache/flip152/|cache/strip166/|g' "$prev/test.sh" >"$tmp/scan.sh"
unshare -m --propagation private bash "$tmp/scan.sh" "$prev"
echo PASS166
