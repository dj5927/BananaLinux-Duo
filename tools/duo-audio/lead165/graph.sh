#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
export TMPDIR=/dev/shm
tmp=$(mktemp -d)
trap 'if mountpoint -q "$tmp/root";then umount "$tmp/root" || exit 1;fi;rm -rf "$tmp"' EXIT
mkdir "$tmp/root" "$tmp/candidate" "$tmp/run"
cp -a ui142/src "$tmp/candidate/"
ln -s "$PWD/ui142/"{rnds,third_party} "$tmp/candidate/"
case ${1:-candidate} in
    original) ;;
    candidate) python3 -B "$here/apply.py" "$tmp/candidate/src";;
    *) exit 2;;
esac
export CXX=$(echo "$PWD"/../lite-734*/work/out/host/bin/aarch64-linux-g++)
export CC=${CXX%g++}gcc
mount -t squashfs -o loop,ro,nodev,nosuid /mnt/g/Duo-Front-raw-cache18/root-Lead165.squashfs "$tmp/root"
cd "$tmp/run"
bash "$here/../lite79/replay.sh" ../root ../candidate || { for f in pair*.log; do echo "$f";cat "$f";done; exit 1; }
