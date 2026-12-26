#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
prev=$here/../../duo-scanout/flip152
tmp=$(mktemp -d /dev/shm/reg167.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT
sed -e 's|^here=.*|here=$1|' -e 's/root-Flip152/root-Psp167/g;s/root-Cadence150/root-Strip166/g' \
    -e 's|lite152/flip152|lite167/psp167|;s|ui149/banana-ui|/mnt/g/Duo-Front-raw-cache18/psp167/banana-ui|' "$prev/compare.sh" >"$tmp/compare.sh"
unshare -m --propagation private bash "$tmp/compare.sh" "$here"
sed -e 's|^here=.*|here=$1|' -e 's|lite150/cadence|lite167/cadence|g;s/root-Flip152/root-Psp167/g;s/flip 152/psp 167/g' \
    -e '/^unshare .*compare.sh/,$d' "$prev/regression.sh" >"$tmp/run.sh"
bash "$tmp/run.sh" "$prev"
echo PASS167
