#!/bin/bash
set -euo pipefail
ulimit -c 0
here=$(dirname "$(realpath "$0")")
base=$PWD
tmp=$(mktemp -d /dev/shm/slot156.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/boot"
cp sm155/boot/*.h "$tmp/boot/"
cp -L sm146/A.sqfs "$tmp/A.sqfs"
cp -L sm155/A.sqfs "$tmp/B.sqfs"
cp -L sm146/B.sqfs "$tmp/old.sqfs"
cd "$tmp"
sha256sum -c "$here/inputs.sha256"
python3 -B "$base/sm155/pins.py"
for n in 65 66;do
    for variant in old next;do
        headers=$base/sm146/boot
        if [[ $variant == next ]];then headers=boot;fi
        gcc -std=gnu11 -O2 -Wall -Werror -Wno-unused-function -DLAB_SLOT="$n" -I"$headers" "$here/choose.c" -lcrypto -o "$variant$n"
    done
done
python3 -Bu "$here/replay.py"
