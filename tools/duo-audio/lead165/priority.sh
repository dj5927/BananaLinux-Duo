#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
tmp=$(mktemp -d)
trap 'if mountpoint -q "$tmp/root";then umount "$tmp/root" || exit 1;fi;rm -rf "$tmp"' EXIT
mkdir "$tmp/root" "$tmp/candidate" "$tmp/run"
cp -a ui142/src "$tmp/candidate/"
ln -s "$PWD/ui142/"{rnds,third_party} "$tmp/candidate/"
ln -s "$PWD/pad92" "$tmp/pad92"
python3 -B "$here/apply.py" "$tmp/candidate/src"
export CXX=$(echo "$PWD"/../lite-734*/work/out/host/bin/aarch64-linux-g++)
old=$PWD/pad125
mount -t squashfs -o loop,ro,nodev,nosuid /mnt/g/Duo-Front-raw-cache18/root-Flip152.squashfs "$tmp/root"
cd "$tmp/run"
bash "$here/../priority127/test.sh" ../root "$old" ../candidate
bash "$here/../priority127/cold.sh" ../root "$old" ../candidate
