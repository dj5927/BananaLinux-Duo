#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
work=$1
mkdir "$work"/{lite,shared} "$work/lite/obj" "$work/shared/ui"
ln -s "$PWD/clock46" "$work/clock46"
ln -s "$PWD/horizontal59" "$work/horizontal59"
cp -a ui142/{src,build.py,rnds,third_party} "$work/lite/"
cp ui142/final/{input,carts,sound-a1}.o "$work/lite/obj/"
cp -a sm137-release/ui/{src,rnds,third_party,rc-obj,duo-menu-obj,obj} "$work/shared/ui/"
cp sm137-release/build.py "$work/shared/"
python3 -B "$here/../ready143/apply.py" "$work/lite/src" lite
python3 -B "$here/../ready143/apply.py" "$work/shared/ui/src" shared
for dir in "$work/lite/src" "$work/shared/ui/src";do
    cmp "$here/../handoff/release/ps2-release.h" "$dir/ps2-release.h"
    cp "$here/ps2-release.h" "$dir/"
done
(cd "$work/lite";python3 -B build.py "$PWD/obj")
(cd "$work/shared";python3 -B build.py)
sha256sum "$work/lite/banana-ui" "$work/shared/ui/banana-ui"
cache=/mnt/g/Duo-Front-raw-cache18/release145
mkdir "$cache"
cp "$work/lite/banana-ui" "$cache/lite"
cp "$work/shared/ui/banana-ui" "$cache/shared"
