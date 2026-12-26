#!/usr/bin/env bash
# Exercise ARM64 UCM state transitions without executing any mixer writes.
set -euo pipefail
root=$(realpath -e "$1")
audio=$(realpath "$(dirname "$0")/../..")
bash "$audio/test-eliza.sh" "$root" --playback-only
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
python3 -B "$audio/playback-ucm.py" "$root" "$tmp/ucm"
cd "$tmp/ucm"
name=ELIZA-RetroidPocket-I2S
mkdir -p conf.virt.d
ln -s "../conf.d/eliza/$name.conf" "conf.virt.d/$name.conf"
profile=RetroidPocket/ELIZA/HiFi.conf
test "$(grep -c 'cset ' "$profile")" = 11
sed -i '/cset /d;s/${CardId}/TestEliza/g' "$profile"
if grep -q cset "$profile"; then exit 1; fi
for d in Speaker Headphones; do
    printf 'set _verb HiFi\nget _verb\nset _enadev %s\nlist1 _enadevs\nset _disdev %s\nlist1 _enadevs\nset _verb Inactive\n' "$d" "$d" >"$tmp/batch"
    env -i PATH="$PATH" HOME="$tmp" ALSA_CONFIG_UCM2="$PWD" \
        ALSA_CONFIG_PATH="$root/usr/share/alsa/alsa.conf" \
        qemu-aarch64 -L "$root" "$root/usr/bin/alsaucm" -c "$name" -b "$tmp/batch" >"$tmp/result"
    printf '  _verb=HiFi\n  0: %s\n  list is empty\n' "$d" | cmp - "$tmp/result"
    echo "PASS virtual $d enable and disable"
done
