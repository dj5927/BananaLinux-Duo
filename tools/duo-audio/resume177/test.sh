#!/bin/bash
set -euo pipefail
export TMPDIR=/dev/shm
ulimit -c 0
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d)
trap 'if mountpoint -q "$tmp/root";then umount "$tmp/root" || exit 1;fi;rm -rf "$tmp"' EXIT
mkdir "$tmp/root" "$tmp/new"
cp -a ui142/src "$tmp/new/"
for path in rnds third_party;do ln -s "$PWD/ui142/$path" "$tmp/new/$path";done
python3 -B "$here/../lead165/apply.py" "$tmp/new/src"
python3 -B "$here/../route170/apply.py" "$tmp/new/src"
cp -a "$tmp/new" "$tmp/old"
python3 -B "$here/apply.py" "$tmp/new/src"
sed -e '/^static int mode;/r '"$here/inject.inc" -e '/^    if(!cue){/,/^    }/c\    if(!cue){if(stage==0){stage=1;while(stage==1)std::this_thread::sleep_for(1ms);}return n;}\n    if(suspended){++invalid;return mode==2?-EPIPE:mode==3?-ENODEV:-ESTRPIPE;}' -e '/^int main/,$d' "$here/../lead165/fixture.cpp" >"$tmp/test.cpp"
cat "$here/main.inc" >>"$tmp/test.cpp"
cc=$(echo "$PWD"/../lite-734*/work/out/host/bin/aarch64-linux-g++)
old=$tmp/old
cd "$tmp"
mount -t squashfs -o loop,ro,nodev,nosuid /mnt/g/Duo-Front-raw-cache18/root-Guest176.squashfs root
echo 'pcm.!default { type null }' >client.conf
echo 'pcm.!default { type pipewire }' >route.conf
for name in old new;do
    ui=$old
    if [[ $name == new ]];then ui=$tmp/new;fi
    "$cc" -O2 -std=c++17 -DBANANA_ALSA '-DBANANA_MENU_AUDIO_TEST_ROUTE="route.conf"' -I"$ui" -I"$ui/src" "$tmp/test.cpp" "$ui/src/sound.cpp" -Wl,--wrap=snd_pcm_writei -Wl,--wrap=snd_pcm_wait -Wl,--wrap=snd_pcm_close -Wl,--wrap=snd_pcm_state -Wl,--wrap=snd_pcm_prepare -lasound -lpthread -o "$name.arm"
    for n in 0 1 2 3 4 5;do
        ALSA_CONFIG_PATH="$tmp/client.conf" timeout 6 qemu-aarch64 -L "$tmp/root" ./"$name.arm" "$tmp/root/usr/share/banana/rnds/sounds" "$n" 2>>trace.log | tee -a "$name.txt"
    done
done
python3 -B - <<'PY'
from pathlib import Path
for name in ('old','new'):
    rows=[s.split() for s in Path(name+'.txt').read_text().splitlines()]
    assert len(rows)==6
    for i,(mode,checks,prepares,invalid,frames,digest) in enumerate(rows):
        assert int(mode)==i
        if i==5:assert frames==("1679" if name=="old" else "0")
        if name=='old':
            assert int(checks)==0 and int(invalid)>=int(i!=0)
        else:
            assert int(checks)==1 and int(invalid)==0
            assert int(prepares)==int(i in (1,2,4,5))
            if i!=5:assert (frames,digest)==('1679','ada1ea5b')
print('PASS coalesced wake and cue')
PY
