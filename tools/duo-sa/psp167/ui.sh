#!/bin/bash
set -euo pipefail
export psp=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export cache=/mnt/g/Duo-Front-raw-cache18/psp167
test ! -e "$cache/banana-ui"
sed -e 's|^here=.*|here="$psp/../ps2/pad161"|' -e '/^export candidate=/,$d' -e '/^(cd "\$work\/lite"/i python3 -B "$psp/../../duo-audio/lead165/apply.py" "$work/lite/src"\nrm "$work/lite/obj/sound-a1.o"' -e 's/Flip152/Strip166/g' "$psp/../ps2/pad161/check.sh" >"$tmp/run"
cat >>"$tmp/run" <<'END'
cd "$work/lite"
python3 -B "$psp/ui.py" src
rm obj/main.o obj/settings_gamepanel.o
python3 -B build.py "$PWD/obj"
cp banana-ui "$cache/"
sha256sum "$cache/banana-ui"
END
bash "$tmp/run"
