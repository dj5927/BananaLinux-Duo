#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export audio165=$here
cache=/mnt/g/Duo-Front-raw-cache18/lead165
test ! -e "$cache"
sed -e 's|^here=.*|here="$audio165/../../duo-sa/ps2/pad161"|' -e '/^export candidate=/,$d' "$here/../../duo-sa/ps2/pad161/check.sh" >"$tmp/build"
cat >>"$tmp/build" <<'END'
cp "$work/lite/banana-ui" "$work/original"
cd "$work/lite"
rm obj/sound-a1.o
python3 -B build.py "$PWD/obj"
cmp banana-ui "$work/original"
echo 'PASS sound rebuilt from source'
python3 -B "$audio165/apply.py" src
rm obj/sound-a1.o
python3 -B build.py "$PWD/obj"
if cmp -s banana-ui "$work/original";then exit 1;fi
mkdir "$cache"
cp banana-ui "$cache/"
sha256sum "$cache/banana-ui"
END
export cache
bash "$tmp/build"
