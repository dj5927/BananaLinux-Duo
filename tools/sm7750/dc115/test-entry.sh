#!/bin/bash
# Check the real binary's argument boundary outside any device session.
set -euo pipefail
r=$(realpath "$1")
lib=$r/usr/lib/banana/sm7750-flycast-test
engine=$lib/flycast
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
rom='/data/roms/dreamcast/한글 게임.chd'
probe() {
    local state=$1 rc=0
    shift
    env -i PATH="$PATH" HOME="$tmp" timeout 10 qemu-aarch64 -strace -L "$r"         -E LD_BIND_NOW=1 -E LD_LIBRARY_PATH="$lib:$r/usr/lib:$r/lib"         "$engine" "$@" >"$tmp/out" 2>"$tmp/log" || rc=$?
    test "$rc" = 69
    grep -Fq 'Owner-local EasyCast top-only test refused' "$tmp/log"
    if grep -q 'statfs("/",' "$tmp/log"; then
        test "$state" = session
    else
        test "$state" = argument
    fi
    if grep -Eq '/dev/(input|dri|snd)|openat\([^,]+,"/data/roms' "$tmp/log"; then exit 1; fi
}
probe session "$rom"
probe "${2:-session}" -config 'config:rend.Resolution=960,config:ta.skip=1,config:rend.vsync=yes,config:rend.ShowFPS=no' "$rom"
probe argument -config 'config:rend.Resolution=1440' /tmp/game.chd
probe argument -config 'config:ta.skip=1,config:ta.skip=0' "$rom"
probe argument -config 'config:rend.Resolution=0' "$rom"
probe argument -config 'config:ta.skip=1' "$rom" extra
echo "PASS configured launch reaches ${2:-session} boundary, non-device execution refused"
