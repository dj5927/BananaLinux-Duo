#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d /dev/shm/check181.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT
sed -e 's/root-Flip152/root-Writer181/g;s/root-Cadence150/root-Pairs179/g' \
    -e 's|lite152/flip152|lite181/writer181|;s|ui149/banana-ui|/mnt/g/Duo-Front-raw-cache18/resume177/banana-ui|;s|^here=.*|here=$1|' "$here/../../../duo-scanout/flip152/compare.sh" >"$tmp/compare"
unshare -m --propagation private bash "$tmp/compare" "$here"
unshare -m --propagation private bash "$here/arm.sh" Writer181
