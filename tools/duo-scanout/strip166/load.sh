#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d /dev/shm/strip166.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT
sed -e 's|^here=.*|here=$1|' -e 's|root-Flip152|root-Lead165|g;s|cache/flip152/|cache/strip166/|g' "$here/../flip152/test.sh" >"$tmp/test.sh"
unshare -m --propagation private bash "$tmp/test.sh" "$here/../flip152"
