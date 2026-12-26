#!/bin/bash
# Private mixed-version card simulation only. Start in a fresh sibling of sm115 and sm116.
set -euo pipefail
export TMPDIR=/dev/shm
ulimit -c 0
src=$(realpath "$(dirname "$0")/../trial/openabl")
test ! -e boot && test ! -e trial.fat || exit 1
for ver in 115 116; do
    test -f "../sm$ver/A.sqfs"
    grep -qx "LAB$ver-PASS" "../sm$ver/make.log"
done
ln -s ../sm115/A.sqfs A.sqfs
ln -s ../sm116/A.sqfs B.sqfs
cp -a ../sm116/boot .
cp ../sm116/{pins.py,esp.py,verify-esp.py} .
sed -i "s@/mnt/g/Duo-Front-raw-cache18/Lab116.fat@trial.fat@g;s/BananaOS Lab116/BananaOS Mixed115-116/g" esp.py verify-esp.py
sed -i 's/private-lab-116/private-mixed-115-116/g' pins.py
python3 -B pins.py
# Compile A using the prior session implementation and B using the new one.
# Both programs bind the identical mixed pair of digests.
(
    cd boot
    H=$(realpath ../../../lite-734*/work/out/host)
    for n in 65 66; do
        ver=$((n+50))
        cp "../../sm$ver/boot/init23.c" init23.c
        args=(-DSM7750_PID1_HASH -O2 -Wall -Wextra -Werror -DBANANA_SM7750_SHARED_OWNER_TEST -DBANANA_SM7750_SHARED_RUNTIME_REVIEWED "-DLAB_SLOT=$n")
        "$H/bin/aarch64-linux-gcc" -I../../sm-loop21/uapi "${args[@]}" -static init23.c -o "mixed-$n"
        mv -T "mixed-$n" "init23-$n.arm"
    done
    echo BOOTBUILD-PASS
) >bootbuild.log 2>&1
python3 -B esp.py
python3 -B verify-esp.py
python3 -B "$(dirname "$0")/test-transition.py"
for runner in host arm;do
    guard=(../sm-bli27/guard)
    if [[ $runner == arm ]];then guard=(qemu-aarch64 -cpu cortex-a53 ../sm-bli27/guard.arm);fi
    unshare -m --propagation private python3 -B "$src/test-counted.py" --lab "$PWD/trial.fat" "$PWD" ../sm-bli27/picker "${guard[@]}" >"$runner.log"
    test "$(grep -c '^PASS ' "$runner.log")" = 12
done
echo MIXED-PASS
