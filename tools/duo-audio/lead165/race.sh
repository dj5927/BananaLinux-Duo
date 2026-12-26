#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
tmp=$(mktemp -d)
trap 'if mountpoint -q "$tmp/root";then umount "$tmp/root" || exit 1;fi;rm -rf "$tmp"' EXIT
mkdir "$tmp/root" "$tmp/candidate"
cp -a ui142/src "$tmp/candidate/"
ln -s "$PWD/ui142/"{rnds,third_party} "$tmp/candidate/"
python3 -B "$here/apply.py" "$tmp/candidate/src"
cc=$(echo "$PWD"/../lite-734*/work/out/host/bin/aarch64-linux-g++)
old=$PWD/ui142
mount -t squashfs -o loop,ro,nodev,nosuid /mnt/g/Duo-Front-raw-cache18/root-Flip152.squashfs "$tmp/root"
cd "$tmp"
sed '/^static int mode;/r '"$here/race.inc"'
/^    s.play("scroll");/i\    s.prime();while(!inside)std::this_thread::sleep_for(1ms);
/^    s.play("scroll");/a\    proceed=true;' "$here/fixture.cpp" >race.cpp
echo 'pcm.!default { type null }' >client.conf
echo 'pcm.!default { type pipewire }' >route.conf
for ui in "$old" "$tmp/candidate";do
    "$cc" -O2 -std=c++17 -DBANANA_ALSA '-DBANANA_MENU_AUDIO_TEST_ROUTE="route.conf"' -I"$ui" -I"$ui/src" race.cpp "$ui/src/sound.cpp" -Wl,--wrap=snd_pcm_set_params -Wl,--wrap=snd_pcm_writei -Wl,--wrap=snd_pcm_wait -lasound -lpthread -o race
    ALSA_CONFIG_PATH="$tmp/client.conf" timeout 6 qemu-aarch64 -L "$tmp/root" ./race "$tmp/root/usr/share/banana/rnds/sounds" 0 |tee -a result
done
test "$(grep -c '^0 960 1679 ada1ea5b 1 0$' result)" = 2
