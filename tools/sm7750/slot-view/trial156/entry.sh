#!/bin/bash
set -euo pipefail
base=$PWD
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d /dev/shm/esp156.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/boot"
cp sm155/boot/*.{c,h} "$tmp/boot/"
ln -s "$base/sm146/A.sqfs" "$tmp/A.sqfs"
ln -s "$base/sm155/A.sqfs" "$tmp/B.sqfs"
cp /mnt/g/Duo-Front-raw-cache18/Lab146.fat "$tmp/copy.fat"
cd "$tmp"
echo '89a74cda8b47a97b8d302b1780e24251ad6e5df60e208debb237b7d30059518e  copy.fat' |sha256sum -c -
head -2 "$here/inputs.sha256" |sha256sum -c -
python3 -B "$base/sm155/pins.py"
"$base"/../lite-734*/work/out/host/bin/aarch64-linux-gcc -I"$base/sm-loop21/uapi" -DSM7750_PID1_HASH -O2 -Wall -Wextra -Werror -DBANANA_SM7750_SHARED_OWNER_TEST -DBANANA_SM7750_SHARED_RUNTIME_REVIEWED -DLAB_SLOT=66 -static boot/init23.c -o init23.arm
python3 -B "$here/entry.py" "$base"
