#!/bin/bash
# Use the installed audio-aware adapter and real launcher in isolated tests.
set -euo pipefail
r=$(realpath "$1")
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
src=$P/tools/duo-peel
lib=$r/usr/libexec/banana
peel=$r/usr/lib/banana/peel-duolite
printf '%s  %s\n' 4ce49da89a0a42827e406c457ded9825f1034ecbb0d33f35f8c9301c1dfff349 "$lib/peel-3ds" |sha256sum -c -
d=$w/tools/duo-peel
mkdir -p "$d" "$w/system/rootfs/usr/libexec"
ln -s "$lib" "$w/system/rootfs/usr/libexec/banana"
ln -s "$peel" "$w/standalone"
cp "$lib/peel-3ds" "$src"/test-{bridge,launch}.py "$d"
python3 -B "$d/test-bridge.py"
sed -i '/^test "\$BANANA_TOP/i test "$PIPEWIRE_RUNTIME_DIR:$PIPEWIRE_CONFIG_DIR:$PIPEWIRE_REMOTE" = /run/banana/front-audio:/usr/share/pipewire:banana-front' "$d/test-launch.py"
grep -q '^test "\$PIPEWIRE_RUNTIME_DIR:' "$d/test-launch.py"
ALSA_CONFIG_PATH=/usr/share/banana/front-audio/client.conf python3 -B "$d/test-launch.py" "$w"
