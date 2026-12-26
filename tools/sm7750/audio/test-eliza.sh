#!/bin/bash
# Inspect a trusted extracted Lab52 tree. No verb activation or mixer writes.
set -euo pipefail
root=$(realpath "${1:?supply a trusted extracted SM7750 root}")
test "$root" != /
src=$root/usr/share/alsa/ucm2
name=ELIZA-RetroidPocket-I2S.conf
test "$(readlink "$src/conf.d/eliza/$name")" = "../../RetroidPocket/ELIZA/$name"
(cd "$src/RetroidPocket/ELIZA";sha256sum -c - <<'SUM'
26caa7e6c9ba801c73f3fa959af0d11faba2a1e84441f46a9bdd60da6f016606  ELIZA-RetroidPocket-I2S.conf
4fa976a0dfa27870e7e81db181cf2ca0b1558d7235a6bbc5401e83c5dcdf2b61  HiFi.conf
SUM
)
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
if [[ ${2:-} == --playback-only ]]; then
    python3 -B "$(dirname "$0")/playback-ucm.py" "$root" "$tmp/ucm"
else
    cp -a "$src" "$tmp/ucm"
fi
cd "$tmp/ucm"
mkdir -p conf.virt.d
ln -s "../conf.d/eliza/$name" "conf.virt.d/$name"
sed -i 's/${CardId}/TestEliza/g' RetroidPocket/ELIZA/HiFi.conf
query(){
    env -i PATH="$PATH" HOME="$tmp" ALSA_CONFIG_UCM2="$PWD" ALSA_CONFIG_PATH="$root/usr/share/alsa/alsa.conf" \
        qemu-aarch64 -L "$root" "$root/usr/bin/alsaucm" -c "${name%.conf}" get "$1/HiFi" 2>"$tmp/err" ||
        { cat "$tmp/err" >&2; return 1; }
}
check(){
    local line
    line=$(query "$1")
    [[ "$line" == *"$1/HiFi="* && "${line##*=}" == "$2" ]]
}
for dev in Speaker Headphones;do
    n=0;[[ "$dev" != Headphones ]] || n=1
    pcm=$(query "PlaybackPCM/$dev")
    [[ "$pcm" =~ =(_ucm[0-9]+\.)?hw:TestEliza,$n$ ]]
    check PlaybackChannels/$dev 2
    check PlaybackPriority/$dev "$((100+100*n))"
done
check JackHWMute/Headphones Speaker
check JackControl/Headphones "Headphone Jack"
echo 'PASS virtual ELIZA speaker, headphones, priorities, stereo and jack mute'
if [[ ${2:-} == --playback-only ]]; then
    for device in Mic Headset; do
        if query "CapturePCM/$device" >"$tmp/result" 2>"$tmp/missing"; then
            echo "unexpected capture PCM for $device" >&2
            exit 1
        fi
        grep -Fq "failed to get CapturePCM/$device/HiFi: No such file or directory" "$tmp/missing"
    done
    echo 'PASS virtual ELIZA mic and headset capture absent'
fi
