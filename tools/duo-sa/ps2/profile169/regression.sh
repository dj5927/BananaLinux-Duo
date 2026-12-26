#!/bin/bash
set -euo pipefail
export TMPDIR=/dev/shm
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
for src in "$here/../../psp167" "$here/../../../sm7750/psp/shared168";do
    sed 's/root-Psp167/root-Profile169/g;s/lite167\//lite169\//g;s/sm168\//sm169\//g' "$src/installed.sh" >"$tmp/installed.sh"
    unshare -m --propagation private bash "$tmp/installed.sh"
    cp "$src/engine.py" "$tmp/"
    sed 's/root-Psp167/root-Profile169/g;s/sm168\//sm169\//g' "$src/wire.py" >"$tmp/wire.py"
    python3 -B "$tmp/wire.py"
done
sed 's/root-Flip152/root-Profile169/g;s/sm155/sm169/g' "$here/../pending162/bridge.py" >"$tmp/bridge.py"
python3 -B "$tmp/bridge.py"
lite=/mnt/g/Duo-Front-raw-cache18/root-Profile169.squashfs
check_binary() {
    unsquashfs -cat "$1" "usr/lib/banana/$2" >"$tmp/target"
    echo "$3  $tmp/target" |sha256sum -c -
    echo "PASS $2"
}
check_binary "$lite" owner-gpu-test/armsx2/armsx2-sdl e8c8175b2006ede7be8ad2889e7ce9aaad413f9dfafa7651a017562e1b08ef21
check_binary sm169/A.sqfs sm7750-ps2-test/armsx2/armsx2-sdl 16c97a0e1e64d1aaa76fbde9a9b7e981b21456acd5a90dc157b7a240ef209043
test "$(unsquashfs -cat "$lite" usr/lib/banana/peel-duolite/VERSION)" = 0.3.1-duolite.4
check_binary "$lite" peel-duolite/runtime/peel 60cecebf6a24ac6b3ffedf8f71ef8903c93ba074f7f5224f234e09a71fd1d305
