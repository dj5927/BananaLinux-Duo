#!/bin/bash
set -euo pipefail
export TMPDIR=/dev/shm
export patch169=$(dirname "$(realpath "$0")")
export probe=$(realpath "$patch169/../pad161")
export psp=$(realpath "$probe/../../psp167")
export dest=/mnt/g/Duo-Front-raw-cache18/profile169
mkdir -p "$dest"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
if [[ $1 == lite ]];then
    sed -n '/^sed -e /,/^.*>.*tmp.*check.*$/p' "$psp/panel.sh" >"$tmp/create"
    source "$tmp/create"
    sed -i '/^export candidate=/r '"$patch169/lite.inc" "$tmp/check"
else
    test "$1" = shared
    sed 's|^here=.*|here=$probe|
        /^if .* == pending .*then$/,/^fi$/d
        /^cp .*selection137.*probe.inc/i source "$patch169/shared.inc"
        s|^image=sm155|image=sm168|' "$probe/../../../sm7750/psp/shared168/ui.sh" >"$tmp/check"
fi
sed -i '/panel.py.*entry142/a python3 -B "$patch169/probe.py" "$work/entry142/probe.inc"\ncp "$here/verify.py" "$work/verify.py"\nsed -i "s/turbo_speed=\x272\x27/turbo_speed=\x272\x27,fast_boot=\x27false\x27/" "$work/verify.py"
s|^export VERIFY161=.*|export VERIFY161=$work/verify.py|' "$tmp/check"
bash "$tmp/check" |& tee "$tmp/results"
expected=12
if [[ $1 == shared ]];then expected=24;fi
test "$(grep -c "PASS fast boot geometry" "$tmp/results")" = "$expected"
test "$(grep -c "PASS all four PS2 rows" "$tmp/results")" = "$expected"
