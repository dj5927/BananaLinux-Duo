#!/bin/bash
set -euo pipefail
export TMPDIR=/dev/shm
export audio170=$(dirname "$(realpath "$0")")
export patch169=$(realpath "$audio170/../../duo-sa/ps2/profile169")
export probe=$(realpath "$patch169/../pad161")
export psp=$(realpath "$probe/../../psp167")
export dest=/mnt/g/Duo-Front-raw-cache18/profile169
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
sed -n '/^sed -e /,/^.*>.*tmp.*check.*$/p' "$psp/panel.sh" >"$tmp/create"
source "$tmp/create"
sed -i '/^export candidate=/,$d' "$tmp/check"
cat "$patch169/lite.inc" >>"$tmp/check"
cat >>"$tmp/check" <<'END'
cd "$work/lite"
unsquashfs -cat /mnt/g/Duo-Front-raw-cache18/root-Profile169.squashfs usr/bin/banana-ui | cmp - banana-ui
echo PASS-169
python3 -B "$audio170/apply.py" src
rm obj/sound-a1.o
python3 -B build.py "$PWD/obj"
if cmp -s banana-ui "$dest/lite";then exit 1;fi
out=/mnt/g/Duo-Front-raw-cache18/route170
mkdir -p "$out"
if [[ -f $out/banana-ui ]];then cmp banana-ui "$out/banana-ui";else cp banana-ui "$out/";fi
sha256sum "$out/banana-ui"
END
bash "$tmp/check"
