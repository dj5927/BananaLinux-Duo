#!/bin/bash
set -euo pipefail
ulimit -c 0
ulimit -f 32768
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d /dev/shm/lead155.XXXXXXXX)
mkdir "$tmp/root"
trap 'if mountpoint -q "$tmp/root";then umount "$tmp/root" || exit 1;fi;rm -rf "$tmp"' EXIT
python3 -B "$here/prepare.py" "$tmp"
gcc -std=gnu11 -O2 -Wall -Werror -fPIC -shared "$here/../broker126/fake.c" -o "$tmp/mock.so"
../sm-full-sa-local-lock-v3-plan*/out/host/bin/aarch64-linux-gcc -O2 "$tmp/probe.c" -lasound -o "$tmp/probe"
for slot in A B;do
 echo "Slot $slot"
 mount -t squashfs -o loop,ro,nodev,nosuid "sm146/$slot.sqfs" "$tmp/root"
 for board in retroid-duo retroid-duo-lite-plus;do
 echo "$board"
 for lead in 0 960;do
 export LEAD=$lead
 BOARD_TEST=$board TMPDIR=$tmp GRAPH_ROOT=$tmp/root FAKE_LIBRARY=$tmp/mock.so python3 -B "$tmp/test.py"

 rm -rf "$tmp/run0" "$tmp/run1"
 done
 done
 umount "$tmp/root"
done
echo PASS155
