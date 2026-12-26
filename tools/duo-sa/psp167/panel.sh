#!/bin/bash
set -euo pipefail
export psp=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d /dev/shm/panel167.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT
export probe=$psp/../ps2/pad161
sed -e 's|^here=.*|here=$probe|' -e 's/Flip152/Psp167/g' \
-e '/^(cd "\$work\/lite"/i python3 -B "$psp/../../duo-audio/lead165/apply.py" "$work/lite/src"\npython3 -B "$psp/ui.py" "$work/lite/src"\nrm "$work/lite/obj/sound-a1.o"' \
-e '/^export VERIFY161=/i python3 -B "$psp/panel.py" "$work/entry142"' "$probe/check.sh" >"$tmp/check"
bash "$tmp/check" |& tee "$tmp/log"
test "$(grep -c 'PASS PSP167' "$tmp/log")" = 12
