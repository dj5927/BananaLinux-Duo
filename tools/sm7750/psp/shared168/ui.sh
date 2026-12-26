#!/bin/bash
set -euo pipefail
export TMPDIR=/dev/shm
base=$PWD
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
here=$(realpath "$(dirname "$0")/../../../duo-sa/ps2/pad161")
lite=$here/../../psp167
ps2=$(realpath "$here/..")
sm=$(realpath "$ps2/../../sm7750")
audio=$sm/audio/lead155
mkdir -p "$work/shared/ui" "$work/selection137" "$work/entry142"
ln -s "$PWD/clock46" "$work/clock46"
ln -s "$PWD/horizontal59" "$work/horizontal59"
cp -a sm137-release/ui/{src,rnds,third_party,rc-obj,duo-menu-obj,obj} "$work/shared/ui/"
cp sm137-release/build.py "$work/shared/"
src=$work/shared/ui/src
python3 -B "$ps2/ready143/apply.py" "$src" shared
cp "$ps2/release145/ps2-release.h" "$src/"
python3 -B "$audio/apply.py" "$src"
sed -i 's/"src\/main.cpp","src\/settings_gamepanel.cpp")/"src\/main.cpp","src\/settings_gamepanel.cpp","src\/sound.cpp")/' "$work/shared/build.py"
(cd "$work/shared" && python3 -B build.py)
unsquashfs -cat sm155/A.sqfs usr/bin/banana-ui | cmp - "$work/shared/ui/banana-ui"
echo 'PASS exact Lab155 UI'
python3 -B "$lite/ui.py" "$src"
(cd "$work/shared" && python3 -B build.py)
if [[ ${1:-} == pending ]];then
    unsquashfs -cat sm168/A.sqfs usr/bin/banana-ui | cmp - "$work/shared/ui/banana-ui"
else
    cp "$work/shared/ui/banana-ui" /mnt/g/Duo-Front-raw-cache18/psp168/
fi
cp "$ps2/../selection137/probe.inc" "$work/selection137/"
cp "$ps2/../entry142/pad.inc" "$work/entry142/"
cp "$here/shared.inc" "$work/entry142/probe.inc"
python3 -B "$lite/panel.py" "$work/entry142"
image=sm155/A.sqfs
if [[ ${1:-} == pending ]];then
    python3 -B "$ps2/pending162/inject.py" "$work"
    image=sm168/A.sqfs
fi
sed -n '/^python3 -B - /,/^PY$/p' "$ps2/../entry142/edges.sh" >"$work/inject.sh"
(cd "$work/shared/ui";here=$work/entry142;source "$work/inject.sh")
sed -i 's/("src\/main.cpp","src\/settings_gamepanel.cpp","src\/sound.cpp")/("src\/main.cpp",)/' "$work/shared/build.py"
(cd "$work/shared" && python3 -B build.py)
awk '/^    ui .*homeid ps2/{exit} {print}' "$sm/ps2/home93.sh" >"$work/run.sh"
cat >>"$work/run.sh" <<'RUN'
    ui selection-check
    python3 -B "$VERIFY161" "$out/data/rpg-per-game.conf"
    echo "PASS $BANANA_BOARD $lang"
done
RUN
export VERIFY161=$here/verify.py
unset TEST_F1
for fn in mode f1;do
    if [[ $fn == f1 ]];then export TEST_F1=1;fi
    for axis in hat button stick;do
        unset TEST_BUTTON TEST_STICK
        if [[ $axis == button ]];then export TEST_BUTTON=1;fi
        if [[ $axis == stick ]];then export TEST_STICK=1;fi
        bash "$work/run.sh" "$image" "$work/shared/ui/banana-ui"
        echo "PASS $fn $axis"
    done
done
