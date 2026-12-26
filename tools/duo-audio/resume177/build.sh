#!/bin/bash
set -euo pipefail
export TMPDIR=/dev/shm
export stage177=$(dirname "$(realpath "$0")")
export guest176=$(realpath "$stage177/../guest176")
export audio170=$(realpath "$stage177/../route170")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cat "$guest176/build.inc" >"$tmp/build.inc"
cat >>"$tmp/build.inc" <<'END'
unsquashfs -cat /mnt/g/Duo-Front-raw-cache18/root-Guest176.squashfs usr/bin/banana-ui | cmp - banana-ui
python3 -B "$stage177/apply.py" src
rm obj/sound-a1.o
python3 -B build.py "$PWD/obj"
if cmp -s banana-ui "$out/banana-ui";then exit 1;fi
out=/mnt/g/Duo-Front-raw-cache18/resume177
mkdir -p "$out"
if [[ -f $out/banana-ui ]];then cmp banana-ui "$out/banana-ui";else cp banana-ui "$out/";fi
sha256sum "$out/banana-ui"
echo PASS177
END
sed -e '/^export audio170=/d' -e '/^sha256sum .*banana-ui/r '"$tmp/build.inc" "$audio170/build.sh" >"$tmp/build"
bash "$tmp/build"
