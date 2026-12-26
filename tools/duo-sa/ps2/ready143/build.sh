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
python3 -B "$here/apply.py" "$work/lite/src" lite
python3 -B "$here/apply.py" "$work/shared/ui/src" shared
(cd "$work/lite";python3 -B build.py "$PWD/obj")
(cd "$work/shared";python3 -B build.py)
sha256sum "$work/lite/banana-ui" "$work/shared/ui/banana-ui"
cache=/mnt/g/Duo-Front-raw-cache18/ready143
echo "6a544418cd4685a20c889dedb978c9c82d7367edacfbfd3c83c6ef2f0dc97a46  $work/lite/banana-ui" |sha256sum -c -
echo "42ebc3d8efa4fb42aab5163f4f7e5a3d9829c39742c2e6d3d5600a61bc4b09b1  $work/shared/ui/banana-ui" |sha256sum -c -
mkdir "$cache"
cp "$work/lite/banana-ui" "$cache/lite"
cp "$work/shared/ui/banana-ui" "$cache/shared"
