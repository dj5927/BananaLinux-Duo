#!/bin/bash
set -euo pipefail
export stage177=$(dirname "$(realpath "$0")")
export audio170=$(realpath "$stage177/../route170")
tmp=$(mktemp -d /dev/shm/regress177.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT
for name in race check;do
    sed -e 's|^here=.*|here=$audio170/../lead165|;s/root-Flip152/root-Guest176/' -e '/^python3 -B .*apply.py/{p;s|$here/apply.py|$audio170/apply.py|;p;s|$audio170/apply.py|$stage177/apply.py|;}' "$audio170/../lead165/$name.sh" >"$tmp/$name"
    grep -q 'stage177/apply' "$tmp/$name"
    unshare -m --propagation private bash "$tmp/$name"
done
