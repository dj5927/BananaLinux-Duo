#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
cache=/mnt/g/Duo-Front-raw-cache18
mkdir replay131
cp -a replay129/{src,build.py,third_party,rnds} replay131/
cd replay131
mkdir old new
python3 -B "$here/replay.py"
for f in input.o sound-a1.o carts.o settings_gamepanel.o;do cp "../replay129/obj/$f" old/;done
python3 -B build.py "$PWD/old"
qa(){
    unshare -m --propagation private bash "$here/../ps2/reconnect121/qa.sh" "$cache/root-Retry130.squashfs" "$cache/Lab129.sqfs" "$PWD/../inspect106/mode-hat"
}
if OLD_FOCUS=1 qa >negative.log 2>&1;then exit 1;fi
grep -F 'FAIL PS2 touch then pad row=0 got=1.5' negative.log
cp old/{input,main,sound-a1,carts}.o new/
python3 -B "$here/apply.py" src
python3 -B build.py "$PWD/new"
qa >positive.log 2>&1
test "$(grep -c 'PASS PS2 touch and pad focus' positive.log)" = 12
echo PASS-131
