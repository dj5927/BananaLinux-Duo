#!/bin/bash
# Use an isolated copy of the prepared SM startup fixture. Paths are absolute.
set -euo pipefail
export TEST_FRAMES=960
here=$(cd "$(dirname "$0")" && pwd)
: "${UI:?Lab94 UI}" "${CXX:?SM compiler}" "${SQFS:?Lab94 root}" "${CLIENT:?Layout51 client}"
test ! -e ready.cpp
test ! -e menu-handoff
python3 -B "$here/prepare95.py" "$UI" "$here/../audio/graph"
build() {
    "$CXX" -O2 -std=c++17 -DBANANA_ALSA -DBANANA_SM7750_OWNER_TEST -I"$UI" -I"$UI/src" ready.cpp "$1" -lasound -lpthread -o "$2"
}
build "$UI/src/sound.cpp" stock
build short.cpp short
for n in {1..7};do
    for v in stock short;do
        if [[ $v == stock && $n -gt 3 ]]; then continue; fi
        test ! -e "$v$n.log"
        ln -sfn "$v" menu-handoff
        unshare --mount --propagation private bash "$here/integrated.sh" "$SQFS" "$CLIENT" >"$v$n.log" 2>&1 || echo FAIL >>"$v$n.log"
    done
done
python3 -B "$here/summary95.py"
