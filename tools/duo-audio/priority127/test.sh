#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
root=$(realpath "$1")
old=$(realpath "$2")
new=$(realpath "$3")
python3 -B "$here/fixture.py"
for name in old new;do
    ui=${!name}
    "$CXX" -O2 -std=c++17 -DBANANA_ALSA '-DBANANA_MENU_AUDIO_TEST_ROUTE="route.conf"' -I"$ui" -I"$ui/src" priority.cpp "$ui/src/sound.cpp" -Wl,--wrap=snd_pcm_writei -Wl,--wrap=snd_pcm_wait -lasound -lpthread -o "$name"
    echo 'pcm.!default { type null }' > client.conf
    echo 'pcm.!default { type pipewire }' > route.conf
    for n in 7 8 9 10 11; do
        for i in {1..6};do
            ALSA_CONFIG_PATH="$PWD/client.conf" timeout 8 qemu-aarch64 -L "$root" "./$name" "$root/usr/share/banana/rnds/sounds" "$n" >"$name-$n-$i.log" 2>&1
        done
    done
done
python3 - <<'PY'
from pathlib import Path
from statistics import median
import re
for name,expected in [('old',1),('new',0)]:
    for mode in (7,8,9,10,11):
        delays=[]
        for run in range(1,7):
            log=Path(f'{name}-{mode}-{run}.log').read_text()
            count,delay=map(int,re.search(r'ahead=(\d+) delay=(\d+)',log).groups())
            if count!=expected or 'digest=ada1ea5b' not in log or 'frames=1679' not in log:
                raise ValueError(log)
            if log.count('first-cue config_ms=') != int(name=='old' and mode<=9):
                raise ValueError(log)
            delays.append(delay)
        print(name,mode,'median_ms',median(delays),'delays',delays)
PY
bash "$here/../wake103/test.sh" "$root" ../pad92 "$new"
