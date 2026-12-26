#!/bin/bash
set -euo pipefail
export TMPDIR=/dev/shm
export source169=$(realpath "$(dirname "$0")/../profile169")
export audio170=$(realpath "$source169/../../../duo-audio/route170")
tmp174=$(mktemp -d)
trap 'rm -rf "$tmp174"' EXIT
pin=$(cut -d' ' -f1 "$audio170/ui.sha256")
sed -e 's/root-Profile169/root-Route170/g' -e "s/acd8821b569aa47d9ee96f6216efdfe459a8ccb708a12275d130e01d588c1f08/$pin/" "$source169/check.py" >"$tmp174/check.py"
sed -e 's|^here=.*|here=$source169|' -e 's|"$here/check.py"|"$tmp174/check.py"|' "$source169/check.sh" >"$tmp174/check.sh"
export tmp174
bash "$tmp174/check.sh"
cat >"$tmp174/hooks" <<'HOOK'
sed -i -e '/^cp .*entry142.*pad.inc/r '"$tmp174/add.inc" -e '/^sed -i .*ps2_resolution/i python3 -B "$source169/../pending162/inject.py" "$work"' "$tmp/check"
grep -q pending162 "$tmp/check"
HOOK
sed -e 's|^export patch169=.*|export patch169=$source169|' -e '/^s|.*VERIFY161=.*tmp.*check/r '"$tmp174/hooks" "$source169/build.sh" >"$tmp174/build.sh"
grep -q pending162 "$tmp174/build.sh"
cat >"$tmp174/add.inc" <<'END'
python3 -B "$audio170/apply.py" "$work/lite/src"
rm "$work/lite/obj/sound-a1.o"
(cd "$work/lite";python3 -B build.py "$PWD/obj")
unsquashfs -cat /mnt/g/Duo-Front-raw-cache18/root-Route170.squashfs usr/bin/banana-ui | cmp - "$work/lite/banana-ui"
sed -i "s/root-Start141/root-Route170/g" "$work/entry142/test.sh"
grep -q root-Route170 "$work/entry142/test.sh"
echo PASS-Route170
END
bash "$tmp174/build.sh" lite |& tee "$tmp174/log"
grep -qx PASS-Route170 "$tmp174/log"
test "$(grep -c 'PASS pending162' "$tmp174/log")" = 12
echo PASS174
