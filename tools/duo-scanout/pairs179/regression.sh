#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
prev=$here/../flip152
tmp=$(mktemp -d /dev/shm/verify179.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT
sed -e 's|^here=.*|here=$1|' -e 's/root-Flip152/root-Pairs179/g;s/root-Cadence150/root-Resume177/g' \
    -e 's|lite152/flip152|lite179/pairs179|;s|ui149/banana-ui|/mnt/g/Duo-Front-raw-cache18/resume177/banana-ui|' "$prev/compare.sh" >"$tmp/compare.sh"
unshare -m --propagation private bash "$tmp/compare.sh" "$here"
sed -e 's|^here=.*|here=$1|' -e 's|lite150/cadence|lite179/cadence|g;s/root-Flip152/root-Pairs179/g;s/flip 152/strip 179/g' \
    -e '/^entry=/,$d' "$prev/regression.sh" >"$tmp/run.sh"
bash "$tmp/run.sh" "$prev"
unshare -m --propagation private bash "$here/dashboard.sh"
sed 's|^here=.*|here=$1|;s/root-Flip152/root-Pairs179/g;s|cache/flip152/|cache/pairs179/|g' "$prev/test.sh" >"$tmp/scan.sh"
unshare -m --propagation private bash "$tmp/scan.sh" "$prev"
echo PASS179
