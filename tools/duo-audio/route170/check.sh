#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
tmp=$(mktemp -d)
trap 'if mountpoint -q "$tmp/root";then umount "$tmp/root" || exit 1;fi;rm -rf "$tmp"' EXIT
mkdir "$tmp/root" "$tmp/new"
cp -a ui142/src "$tmp/new/"
for path in rnds third_party;do ln -s "$PWD/ui142/$path" "$tmp/new/$path";done
python3 -B "$here/../lead165/apply.py" "$tmp/new/src"
cp -a "$tmp/new" "$tmp/old"
python3 -B "$here/apply.py" "$tmp/new/src"
sed '/^int main/,$d' "$here/../lead165/fixture.cpp" >"$tmp/test.cpp"
cat "$here/route.inc" >>"$tmp/test.cpp"
cc=$(echo "$PWD"/../lite-734*/work/out/host/bin/aarch64-linux-g++)
old=$tmp/old
cd "$tmp"
mount -t squashfs -o loop,ro,nodev,nosuid /mnt/g/Duo-Front-raw-cache18/root-Profile169.squashfs root
echo 'pcm.!default { type null }' >client.conf
echo 'pcm.!default { type pipewire }' >route.conf
for name in old new;do
    ui=$old
    if [[ $name == new ]];then ui=$tmp/new;fi
    "$cc" -O2 -std=c++17 -DBANANA_ALSA '-DBANANA_MENU_AUDIO_TEST_ROUTE="route.conf"' -I"$ui" -I"$ui/src" "$tmp/test.cpp" "$ui/src/sound.cpp" -Wl,--wrap=snd_pcm_writei -Wl,--wrap=snd_pcm_wait -lasound -lpthread -o "$name.arm"
    for n in 0 1 2 3 4 5 5 5 5 5;do
        ALSA_CONFIG_PATH="$tmp/client.conf" timeout 6 qemu-aarch64 -L "$tmp/root" ./"$name.arm" "$tmp/root/usr/share/banana/rnds/sounds" "$n" 2>>trace.log | tee -a "$name.txt"
    done
done
python3 -B "$here/verify.py"
