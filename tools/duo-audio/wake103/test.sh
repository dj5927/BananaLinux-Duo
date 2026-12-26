#!/bin/bash
set -eu
here=$(dirname "$(realpath "$0")")
root=$(realpath "$1")
for version in baseline fixed; do
    ui=$(realpath "$2")
    if [ "$version" = fixed ];then ui=$(realpath "$3");fi
    "$CXX" -O2 -std=c++17 -DBANANA_ALSA '-DBANANA_MENU_AUDIO_TEST_ROUTE="route.conf"' -I"$ui" -I"$ui/src" "$here/fixture.cpp" "$ui/src/sound.cpp" -Wl,--wrap=snd_pcm_writei -lasound -lpthread -o "$version"
    echo 'pcm.!default { type null }' > client.conf
    echo 'pcm.!default { type pipewire }' > route.conf
    for i in 0 1 2 3 4 5 6;do
        ALSA_CONFIG_PATH="$PWD/client.conf" timeout 8 qemu-aarch64 -L "$root" "./$version" "$root/usr/share/banana/rnds/sounds" "$i" >"$version$i.log" 2>&1
        tail -1 "$version$i.log"
    done
done
python3 - <<'PY'
from pathlib import Path
for version, frames in [('baseline',[1679,0,0,1,0,0,0]),('fixed',[1679,1679,0,1,0,1679,0])]:
    for i,n in enumerate(frames):
        data=Path(f'{version}{i}.log').read_text()
        if not data.strip().endswith(f' frames={n}'):
            raise ValueError((version,i,data))
        if n==1679:
            digest=Path("baseline0.log").read_text().split("digest=")[1].splitlines()[0]
            if "digest="+digest+"\n" not in data:raise ValueError((version,i,"sample mismatch"))
        if data.count('retry-unwritten-cue')!=int(version=='fixed' and i in (1,2,5)):
            raise ValueError((version,i,'unexpected replay'))
print('PASS 14 ARM64 menu audio cases')
PY
