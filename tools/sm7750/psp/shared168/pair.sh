#!/bin/bash
# Offline regular files only. No ESP writes, device reads or boot entry changes.
set -euo pipefail
ulimit -c 0
here=$(dirname "$(realpath "$0")")
base=$PWD
tmp=$(mktemp -d /dev/shm/dual168.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT
export TMPDIR=$tmp
mkdir "$tmp/boot"
cp sm168/boot/*.{h,c} "$tmp/boot/"
cp -L sm155/A.sqfs "$tmp/A.sqfs"
cp -L sm168/A.sqfs "$tmp/B.sqfs"
cp -L sm155/B.sqfs "$tmp/old.sqfs"
cc=("$PWD"/../lite-734*/work/out/host/bin/aarch64-linux-gcc)
p1=("$PWD"/../sm7750-*retry1*/p1*)
p2=("$PWD"/../sm7750-*retry1*/p2*)
test "${#cc[@]}" = 1 && test -x "${cc[0]}" || exit 1
test "${#p1[@]}" = 1 && test -f "${p1[0]}" || exit 1
test "${#p2[@]}" = 1 && test -f "${p2[0]}" || exit 1
cd "$tmp"
sha256sum -c - <<'PINS'
c36dbdd34111c2ec697b5fb935fe0441e410ea5fde705640f7b687ab5c87a631  A.sqfs
7f75edee57209921c9c1035a4768a393165a1164c2c946941a5034cf620c552e  B.sqfs
0ae38a4933e4a88b91438d77184bff442e4bd78eb540147fb9444035011d3d9c  old.sqfs
PINS
python3 -B "$base/sm168/pins.py"
for n in 65 66;do
    args=(-DSM7750_PID1_HASH -O2 -Wall -Wextra -Werror -DBANANA_SM7750_SHARED_OWNER_TEST -DBANANA_SM7750_SHARED_RUNTIME_REVIEWED -DLAB_SLOT="$n")
    gcc -std=gnu11 -Wall -Werror -Wno-unused-function -O2 -DLAB_SLOT="$n" -Iboot "$here/../../../duo-sa/ps2/release145/recovery.c" -lcrypto -o check
    ./check A.sqfs B.sqfs old.sqfs
    for obj in init23 check-init;do
        "${cc[0]}" -I"$base/sm-loop21/uapi" "${args[@]}" -static "boot/$obj.c" -o "$obj.arm"
    done
    qemu-aarch64 -cpu cortex-a53 ./check-init.arm "${p1[@]}" "${p2[@]}" A.sqfs B.sqfs
done
echo PAIR168
