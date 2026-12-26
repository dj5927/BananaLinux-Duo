#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm TEST_FRAMES=960
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
ui=$PWD/sm137-release/ui
cp -a audio96/{graph.py,phase_trace.py,wavecheck.py,handoff.py,client,integrated.sh,ready.cpp,aligned} "$tmp/"
mkdir "$tmp/src"
cp "$ui/src/sound.cpp" "$tmp/src/"
python3 -B "$here/apply.py" "$tmp/src"
ln -s "$ui/rnds" "$tmp/rnds"
../sm-full-sa-local-lock-v3-plan*/out/host/bin/aarch64-linux-g++ -O2 -std=c++17 -DBANANA_ALSA -DBANANA_SM7750_OWNER_TEST -I"$ui" -I"$ui/src" "$tmp/ready.cpp" "$tmp/src/sound.cpp" -lasound -lpthread -o "$tmp/menu-handoff"
base=$PWD
cd "$tmp"
for slot in A B;do
    echo "Slot $slot"
    unshare -m --propagation private bash integrated.sh "$base/sm146/$slot.sqfs" "$base/lite-layout51/root/usr/share/banana/front-audio/client.conf"
done
echo MENU155
