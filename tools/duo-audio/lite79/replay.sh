#!/bin/bash
# Run in an empty directory against a staged, private Lite root.
set -euo pipefail
ulimit -c 0
ulimit -f 16384
root=$(realpath "$1")
ui=$(realpath "$2")
graph=$(realpath "$(dirname "$0")/../../sm7750/audio/graph")
test "$root" != /
test -f "$root/usr/lib/banana/owner-gpu-test/libSDL3.so.0"
test -z "$(ls -A)"
python3 -B "$graph/sdl3/prepare.py" "$graph"
python3 -B "$graph/sdl3/startup/prepare.py"
sed 's/sound.release(false);/sound.releaseForGuest(false,false);/' "$graph/menu-handoff.cpp" >menu.cpp
grep -Fq 'sound.releaseForGuest(false,false);' menu.cpp
"$CXX" -O2 -std=c++17 -DBANANA_ALSA -I"$ui" -I"$ui/src" menu.cpp "$ui/src/sound.cpp" -lasound -lpthread -o menu-handoff
"$CC" -O2 -Wall -Werror "$graph/sdl3/client.c" -lSDL3 -o client
ln -s "$root/usr/lib/banana/owner-gpu-test" candidate
export PLUGIN="$root/usr/lib/alsa-lib" SDL71_CANDIDATE=1 TEST_FRAMES=960
for n in {1..5}; do
    python3 -Bu graph.py "$root" "$root" "$root/usr/share/pipewire" --handoff --phase-trace --cold "$root/usr/share/banana/front-audio/client.conf" >"pair$n.log" 2>&1 || echo failed >>"pair$n.log"
done
python3 -B "$graph/sdl3/startup/check.py" pair{1..5}.log
