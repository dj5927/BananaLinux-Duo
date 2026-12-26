#!/bin/bash
# Compare two release tails using file playback only. No firmware edits.
set -euo pipefail
export TMPDIR=/dev/shm
base=$(dirname "$(realpath "$0")")/..
export tailblocks=${2:-4}
export offset=${3:-no}
case $tailblocks in 4|5) ;; *) exit 2;; esac
export fixture=$(realpath "$base/lite79/handoff")
export result=$(realpath -m "$1")
mkdir "$result"
tmp=$(mktemp -d)
trap 'if mountpoint -q "$tmp/root";then umount "$tmp/root" || exit 1;fi;rm -rf "$tmp"' EXIT
mkdir "$tmp"/{root,ui,run}
cp -a ui142/src "$tmp/ui/"
ln -s "$PWD/ui142/"{rnds,third_party} "$tmp/ui/"
for step in lead165 route170;do python3 -B "$base/$step/apply.py" "$tmp/ui/src";done
export CXX=$(echo "$PWD"/../lite-734*/work/out/host/bin/aarch64-linux-g++)
export CC=${CXX%g++}gcc
mount -t squashfs -o ro,loop,nodev,nosuid /mnt/g/Duo-Front-raw-cache18/root-Route170.squashfs "$tmp/root"
sed -e 's|^here=.*|here=$fixture|' \
    -e 's|^patch .*tail.patch.*|sed -i "s/? 6 : 15;/? $tailblocks : 15;/" src/sound.cpp\ngrep -Fq "? $tailblocks : 15;" src/sound.cpp|' \
    -e 's|>"$kind$device.log" 2>\&1|>"$result/$kind$device.log" 2>\&1 \|\| echo failed >>"$result/$kind$device.log"|' \
    -e '/last.patch/a\        if [[ $offset == yes ]];then sed -i "s|+ts.tv_nsec/1000;|+ts.tv_nsec/1000+((i+1)*1000000ULL+47999)/48000;|" arrival.c;grep -Fq "1000000ULL" arrival.c;fi' \
    -e '/exec python3 .*pixel.py/i\            cd "$result"' "$fixture/test.sh" >"$tmp/test"
cd "$tmp/run"
bash ../test ../root ../ui pixel
