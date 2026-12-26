#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
prev=$(realpath "$here/../../duo-scanout/flip152")
export TMPDIR=/dev/shm
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
sed -e 's|^here=.*|here=$1|' -e 's/root-Flip152/root-Lead165/g;s/root-Cadence150/root-Flip152/g' \
    -e "s/^expected.update.*/expected.add('usr\/bin\/banana-ui')/" \
    -e 's|ui149/banana-ui|/mnt/g/Duo-Front-raw-cache18/lead165/banana-ui|' "$prev/compare.sh" >"$work/compare.sh"
unshare -m --propagation private bash "$work/compare.sh" "$prev"
sed -e 's|^here=.*|here=$1|' -e 's|lite150/cadence|lite165/cadence|g;s/root-Flip152/root-Lead165/g' \
    -e '/^unshare .*compare.sh/,$d' "$prev/regression.sh" >"$work/run.sh"
bash "$work/run.sh" "$prev"
sed 's|^here=.*|here=$1|;s/root-Flip152/root-Lead165/g' "$prev/test.sh" >"$work/scan.sh"
unshare -m --propagation private bash "$work/scan.sh" "$prev"
echo PASS165
