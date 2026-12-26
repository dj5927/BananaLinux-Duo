#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d /dev/shm/check183.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT
sed -e 's/root-Flip152/root-Exit183/g;s/root-Cadence150/root-Native182/g' \
    -e 's|lite152/flip152|lite183/exit183|;s|ui149/banana-ui|/mnt/g/Duo-Front-raw-cache18/resume177/banana-ui|;s|^here=.*|here=$1|' "$here/../../../duo-scanout/flip152/compare.sh" >"$tmp/compare"
unshare -m --propagation private bash "$tmp/compare" "$here"
