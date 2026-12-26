#!/bin/bash
set -euo pipefail
export audio170=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d /dev/shm/graph170.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT
for name in priority graph;do
    sed -e 's|^here=.*|here=$audio170/../lead165|;s/root-Lead165/root-Profile169/;s/root-Flip152/root-Profile169/' \
        -e 's|python3 -B "$here/apply.py" "$tmp/candidate/src"|&; python3 -B "$audio170/apply.py" "$tmp/candidate/src"|' \
        "$audio170/../lead165/$name.sh" >"$tmp/$name"
    unshare -m --propagation private bash "$tmp/$name"
done
