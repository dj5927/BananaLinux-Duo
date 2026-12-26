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
ln -s "$root/usr/lib/banana/owner-gpu-test" candidate
export PLUGIN="$root/usr/lib/alsa-lib" SDL71_CANDIDATE=1 TEST_FRAMES=960
case "${3:-repeat}" in
    repeat) runs=(1 2 3);;
    timings) runs=(20 120 180);;
    margin|pixel)
        runs=(20 60 120 180)
        arrival="$graph/sdl3/startup/arrival"
        cp "$arrival/arrival.c" .
        patch --fuzz=0 -p0 <"$arrival/arrival.patch"
        patch --fuzz=0 -p0 <"$here/last.patch"
        patch --fuzz=0 -p0 <"$here/stamp.patch"
        bash "$arrival/build.sh"
        if [[ $3 == pixel ]];then
            patch --fuzz=0 -p0 <"$here/pixel-graph.patch"
            patch --fuzz=0 -p0 <"$here/pixel-menu.patch"
            for kind in stock fast;do
                source_file="$ui/src/sound.cpp"
                if [[ $kind == fast ]];then source_file=src/sound.cpp;fi
                "$CXX" -O2 -std=c++17 -DBANANA_ALSA -I"$ui" -I"$ui/src" menu.cpp "$source_file" -lasound -lpthread -o menu-handoff
                for device in 0 1;do
                    FIXTURE_PCM=$device python3 -Bu graph.py "$root" "$root" "$root/usr/share/pipewire" \
                        --handoff --phase-trace --cold "$root/usr/share/banana/front-audio/client.conf" >"$kind$device.log" 2>&1
                done
            done
            exec python3 -B "$here/pixel.py" "$graph/sdl3/startup" {stock,fast}{0,1}.log
        fi
        ;;
    *) exit 2;;
esac
for i in "${runs[@]}";do
    fixture=menu.cpp
    if [[ ${3:-repeat} != repeat ]];then
        fixture="cue$i.cpp"
        grep -Fq 'sleep_for(60ms)' menu.cpp
        sed "s/sleep_for(60ms)/sleep_for(${i}ms)/" menu.cpp >"$fixture"
    fi
    if [[ $i == 1 || ${3:-repeat} != repeat ]];then
        "$CXX" -O2 -std=c++17 -DBANANA_ALSA -I"$ui" -I"$ui/src" "$fixture" "$ui/src/sound.cpp" -lasound -lpthread -o stock
        "$CXX" -O2 -std=c++17 -DBANANA_ALSA -I"$ui" -I"$ui/src" "$fixture" src/sound.cpp -lasound -lpthread -o fast
    fi
    for kind in stock fast;do
        ln -sfn "$kind" menu-handoff
        python3 -Bu graph.py "$root" "$root" "$root/usr/share/pipewire" --handoff --phase-trace --cold "$root/usr/share/banana/front-audio/client.conf" >"$kind$i.log" 2>&1 || echo failed >>"$kind$i.log"
    done
done
if [[ ${3:-repeat} == margin ]];then
    exec python3 -B "$here/margin.py" "$graph/sdl3/startup" {stock,fast}{20,60,120,180}.log
fi
if [[ ${3:-repeat} == timings ]];then
    exec python3 -B "$here/timings.py" .
fi
python3 -B "$here/summary.py" "$graph/sdl3/startup"
