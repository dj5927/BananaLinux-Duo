#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
ps2=$(realpath "$here/../../../duo-sa/ps2")
export TMPDIR=/dev/shm
work=$(mktemp -d /dev/shm/prefill155.XXXXXXXX)
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/shared/ui"
ln -s "$PWD/clock46" "$work/clock46"
ln -s "$PWD/horizontal59" "$work/horizontal59"
cp -a sm137-release/ui/{src,rnds,third_party,rc-obj,duo-menu-obj,obj} "$work/shared/ui/"
cp sm137-release/build.py "$work/shared/"
src=$work/shared/ui/src
python3 -B "$ps2/ready143/apply.py" "$src" shared
cmp "$ps2/handoff/release/ps2-release.h" "$src/ps2-release.h"
cp "$ps2/release145/ps2-release.h" "$src/"
sed -i 's/("src\/main.cpp","src\/settings_gamepanel.cpp")/("src\/main.cpp","src\/settings_gamepanel.cpp","src\/sound.cpp")/' "$work/shared/build.py"
obj="$work/shared/ui/obj/aarch64-linux-g++-duolite-menu-sm7750-owner-test/src/sound-a1.o"
test -f "$obj"
rm "$obj"
(cd "$work/shared";python3 -B build.py)
test -s "$obj"
cp "$obj" "$work/original.o"
cp "$work/shared/ui/banana-ui" "$work/original-ui"
sha256sum "$work/original-ui"
cmp "$work/original-ui" /mnt/g/Duo-Front-raw-cache18/release145/shared
rm "$obj"
python3 -B "$here/apply.py" "$src"
sed -i 's/("src\/main.cpp","src\/settings_gamepanel.cpp","src\/sound.cpp")/("src\/sound.cpp",)/' "$work/shared/build.py"
(cd "$work/shared";python3 -B build.py)
test -s "$obj"
if cmp -s "$obj" "$work/original.o" || cmp -s "$work/shared/ui/banana-ui" "$work/original-ui";then exit 1;fi
out=/mnt/g/Duo-Front-raw-cache18/lead155b
mkdir "$out"
cp "$work/shared/ui/banana-ui" "$out/"
sha256sum "$out/banana-ui"
