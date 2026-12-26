#!/bin/bash
# Run in an empty directory against a trusted Lite Audio80 or Pad82 root.
set -euo pipefail
ulimit -c 0
ulimit -f 16384
here=$(realpath "$(dirname "$0")")
graph=$(realpath "$here/../../../sm7750/audio/graph")
root=$(realpath "$1")
ui=$(realpath "$2")
test "$root" != /
test -z "$(ls -A)"
python3 -B "$graph/sdl3/prepare.py" "$graph"
python3 -B "$graph/sdl3/startup/prepare.py"
sed -i '/if ui.returncode:/i\            for row in (t/"home.log").read_text().splitlines():\n                if row.startswith("HANDOFF "):print(row)' handoff.py
sed 's/sound.release(false);/sound.releaseForGuest(false,false);/' "$graph/menu-handoff.cpp" >menu.cpp
patch --fuzz=0 -p1 <"$here/immediate.patch"
mkdir src
cp "$ui/src/sound.cpp" src/
patch --fuzz=0 -p1 <"$here/tail.patch"
"$CC" -O2 -Wall -Werror "$graph/sdl3/client.c" -lSDL3 -o client
"$CXX" -O2 -std=c++17 -DBANANA_ALSA -I"$ui" -I"$ui/src" menu.cpp "$ui/src/sound.cpp" -lasound -lpthread -o stock
"$CXX" -O2 -std=c++17 -DBANANA_ALSA -I"$ui" -I"$ui/src" menu.cpp src/sound.cpp -lasound -lpthread -o fast
ln -s "$root/usr/lib/banana/owner-gpu-test" candidate
export PLUGIN="$root/usr/lib/alsa-lib" SDL71_CANDIDATE=1 TEST_FRAMES=960
for i in 1 2 3;do
    for kind in stock fast;do
        ln -sfn "$kind" menu-handoff
        python3 -Bu graph.py "$root" "$root" "$root/usr/share/pipewire" --handoff --phase-trace --cold "$root/usr/share/banana/front-audio/client.conf" >"$kind$i.log" 2>&1 || echo failed >>"$kind$i.log"
    done
done
python3 -B "$here/summary.py" "$graph/sdl3/startup"
