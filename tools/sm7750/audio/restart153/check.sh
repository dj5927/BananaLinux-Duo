#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
python3 -B "$here/../ucm132/failures.py"
python3 -B "$here/policy.py"
tmp=$(mktemp -d)
mkdir "$tmp/root"
trap 'if mountpoint -q "$tmp/root";then umount "$tmp/root" || exit 1;fi;rm -rf "$tmp"' EXIT
toolchains=("$PWD"/../sm-full-sa-local-lock-v3-plan*/out/host/bin/aarch64-linux-gcc)
test "${#toolchains[@]}" = 1
"${toolchains[0]}" -std=gnu11 -Wall -Wextra -Werror -O2 -fPIC -shared "$here/../broker126/fake.c" -o "$tmp/mock.so"
root=$tmp/root
for slot in A B;do
    echo "Slot $slot"
    mount -t squashfs -o loop,ro,nodev,nosuid "sm146/$slot.sqfs" "$root"
    tree=$tmp/ucm-$slot
    python3 -B "$here/../playback-ucm.py" "$root" "$tree"
    name=ELIZA-RetroidPocket-I2S
    mkdir -p "$tree/conf.virt.d"
    ln -s "../conf.d/eliza/$name.conf" "$tree/conf.virt.d/$name.conf"
    profile=$tree/RetroidPocket/ELIZA/HiFi.conf
    test "$(grep -c 'cset ' "$profile")" = 11
    sed -i '/cset /d;s/${CardId}/TestEliza/g' "$profile"
    if grep -q cset "$profile"; then exit 1; fi
    env -i PATH="$PATH" HOME="$tmp" ALSA_CONFIG_UCM2="$tree" ALSA_CONFIG_PATH="$root/usr/share/alsa/alsa.conf" \
        FAKE_LIBRARY="$tmp/mock.so" PYTHONHOME="$root/usr" timeout 90 qemu-aarch64 -L "$root" \
        "$root/usr/bin/python3.14" -B "$here/test.py"
    umount "$root"
done
echo PASS153
