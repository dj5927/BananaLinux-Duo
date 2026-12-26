#!/bin/bash
# Additional cold-start checks, no prime request before first input.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
root=$(realpath "$1")
old=$(realpath "$2")
new=$(realpath "$3")
python3 -B - "$here/../wake103/fixture.cpp" <<'PY'
from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
a=s.index('    s.prime();')
b=s.index('    s.play("scroll");',a)
s=s[:a]+s[b:]
s=s.replace('    if(!cue) {','''    if(!cue && !attempts && n==960){
        if(mode==12)return -EAGAIN;
        if(mode==13)return 0;
        if(mode==14)return n/2;
        if(mode==15)return -ENODEV;
    }
    if(!cue) {''')
Path('cold.cpp').write_text(s)
PY
echo 'pcm.!default { type null }' > client.conf
echo 'pcm.!default { type pipewire }' > route.conf
for name in old new; do
    ui=${!name}
    "$CXX" -O2 -std=c++17 -DBANANA_ALSA '-DBANANA_MENU_AUDIO_TEST_ROUTE="route.conf"' -I"$ui" -I"$ui/src" cold.cpp "$ui/src/sound.cpp" -Wl,--wrap=snd_pcm_writei -lasound -lpthread -o "$name-cold"
    for mode in 12 13 14 15; do
        log=$name-cold-$mode.log
        ALSA_CONFIG_PATH="$PWD/client.conf" timeout 8 qemu-aarch64 -L "$root" "./$name-cold" "$root/usr/share/banana/rnds/sounds" "$mode" >"$log" 2>&1
        tail -1 "$log"
        if [[ $name == new && $mode != 15 ]];then
            grep -qx 'digest=ada1ea5b' "$log"
            grep -q 'frames=1679$' "$log"
        else
            grep -q 'attempts=0 frames=0$' "$log"
        fi
    done
done
echo PASS-COLD127
