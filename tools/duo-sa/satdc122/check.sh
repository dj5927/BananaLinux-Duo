#!/bin/bash
set -euo pipefail
here=$(realpath "$(dirname "$0")")
r=$(realpath "$2")
if [[ $1 == lite ]];then
    sat=owner-saturn-test
    dc=owner-easycast-test
else
    sat=sm7750-saturn-test
    dc=sm7750-flycast-test
fi
for path in "$sat/yabasanshiro" "$dc/flycast";do
    lib=/usr/lib/banana/${path%/*}
    qemu-aarch64 -L "$r" -E LD_LIBRARY_PATH="$lib" "$r/lib/ld-linux-aarch64.so.1" --list "$r/usr/lib/banana/$path" |grep -F "libSDL2-2.0.so.0 => $lib/libSDL2-2.0.so.0 ("
done
python3 -B "$here/verify.py" "$1" "$r" "$3" "$4"
