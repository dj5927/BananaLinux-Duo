#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
board=$(realpath "$here/../../../buildroot/board/duolite")
tmp=$(mktemp -d /dev/shm/transport149.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT
export TMPDIR=$tmp
cp bf140/src/{kms.c,fbneo-dual-picture.h,fbneo-dual-transport.h} "$tmp/"
cmp "$board/fbneo-dual-transport.h" "$tmp/fbneo-dual-transport.h"
python3 -B "$here/render.py" "$tmp/fbneo-dual-picture.h"
python3 -B "$board/test-fbneo-producer.py" "$tmp"
g++ -O2 -std=c++17 -DBANANA_DUO_FBNEO_OWNER -I"$tmp" -Iui142/src -I"$board" "$here/../portrait140/queue.cpp" -o "$tmp/queue"
"$tmp/queue"
gcc -std=gnu11 -O2 -Wall -Werror -I"$tmp" "$here/cadence.c" -o "$tmp/cadence"
"$tmp/cadence"
