#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d /dev/shm/recovery145.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT
python3 -B "$here/../../../../buildroot/board/retroid-sm7750/test-ota-admission-contract.py"
cmp sm146/B.sqfs sm155/B.sqfs
cp -L sm146/A.sqfs "$tmp/146"
cp -L sm155/A.sqfs "$tmp/155"
cp -L sm155/B.sqfs "$tmp/B"
for n in 65 66;do
    for pair in '146 155' '155 146';do
        read -r base other <<<"$pair"
        gcc -std=gnu11 -Wall -Werror -Wno-unused-function -O2 -DLAB_SLOT="$n" -I"sm$base/boot" "$here/../../../duo-sa/ps2/release145/recovery.c" -lcrypto -o "$tmp/check"
        echo "Test $base against $other"
        "$tmp/check" "$tmp/$base" "$tmp/B" "$tmp/$other"
    done
done
