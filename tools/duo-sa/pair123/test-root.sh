#!/bin/bash
set -euo pipefail
here=$(realpath "$(dirname "$0")")
w=$(mktemp -d)
mkdir "$w"/{root,old}
trap 'for d in root old;do if mountpoint -q "$w/$d";then umount "$w/$d" || exit 1;fi;done;rm -rf "$w"' EXIT
r=$w/root
mount -t squashfs -o ro,loop,nodev,nosuid "$2" "$r"
mount -t squashfs -o ro,loop,nodev,nosuid "$3" "$w/old"
if [[ $1 == lite ]];then
    bin=$(realpath "$D"/../lite-734*/work/out/host/bin)
    dir=$r/usr/lib/banana/owner-gpu-test
    peel=$r/usr/lib/banana/peel-duolite
    bash "$here/installed-bridge.sh" "$r"
    cmp "$E/app/standalone/run-peel" "$peel/run-peel"
    cmp "$D/pad121/banana-ui" "$r/usr/bin/banana-ui"
    (cd "$w";HOME="$w" qemu-aarch64 -cpu cortex-a53 -L "$r" -E LD_BIND_NOW=1 "$peel/library" --duo-test)
    rc=0
    HOME="$w" qemu-aarch64 -cpu cortex-a53 -L "$r" -E LD_BIND_NOW=1 "$peel/runtime/peel" >"$w/usage" 2>&1 || rc=$?
    cat "$w/usage"
    test "$rc" -ne 0
    grep -Fq 'usage: peel core.so game' "$w/usage"
    python3 -B "$D/family15/verify-lite.py" "$r"
    libs="$dir:$r/usr/lib:$r/lib"
else
    test "$1" = sm
    bin=$(realpath "$D"/../sm-full-sa-local-lock-v3-plan*/out/host/bin)
    dir=$r/usr/lib/banana/sm7750-ps2-test
    cmp "$D/sm121/direct" "$r/usr/bin/banana-ui"
    libs="$r/usr/lib/banana/offline-abi/armsx2-sdl:$dir:$r/usr/lib:$r/lib"
fi
qemu-aarch64 -cpu cortex-a53 -L "$r" -E LD_BIND_NOW=1 -E LD_LIBRARY_PATH="$libs" "$dir/armsx2/armsx2-sdl" --version 2>&1 |tee "$w/version"
grep -q 'PCSX2 SDL frontend' "$w/version"
src=$P/tools/duo-sa/ps2/output
cp "$src"/{test-publish.cpp,owner-output.h} "$w"
(cd "$w";DUO_FUSED_PUBLISH=1 bash "$src/check-publish.sh" "$E/${1}2/GSHeadlessPresent.cpp" "$bin/aarch64-linux-g++" "$r")
python3 -B "$here/test-tree.py" "$r" "$w/old" "$1" "$E" "$D"
echo "PASS-ROOT123-$1"
