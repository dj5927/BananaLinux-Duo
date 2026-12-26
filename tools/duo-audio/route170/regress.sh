#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export audio170=$here
tmp=$(mktemp -d /dev/shm/regress170.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT
for name in race check;do
    sed -e 's|^here=.*|here=$audio170/../lead165|;s/root-Flip152/root-Profile169/' -e '/^python3 -B .*apply.py/p' -e '/^python3 -B .*apply.py/s|$here/apply.py|$audio170/apply.py|' "$here/../lead165/$name.sh" >"$tmp/$name"
    unshare -m --propagation private bash "$tmp/$name"
done
