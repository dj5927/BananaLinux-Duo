#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cxx=$(realpath ../lite-734*/work/out/host)/bin/aarch64-linux-g++
cp "$here/test.cpp" "$tmp/"
for base in ui142/src sm137-release/ui/src;do
    echo "e3c3a7876bddd9c4577f3213abe152a35a93e00445c92803d0c0680eff10b9c3  $base/ps2-release.h" |sha256sum -c -
    for mode in old fixed;do
        args=(-std=c++17 -Wall -Werror -O2)
        if [[ $mode == fixed ]];then args+=("-I$here");fi
        args+=("-I$base" "$tmp/test.cpp")
        g++ "${args[@]}" -o "$tmp/native"
        "$cxx" -static "${args[@]}" -o "$tmp/arm"
        expect=0
        if [[ $mode == old ]];then expect=3;fi
        ret=0; "$tmp/native" >"$tmp/result" || ret=$?
        test "$ret" = "$expect"
        ret=0; qemu-aarch64 -cpu cortex-a53 "$tmp/arm" >"$tmp/result.arm" || ret=$?
        test "$ret" = "$expect"
        cmp "$tmp/result" "$tmp/result.arm"
        echo "$mode $(cat "$tmp/result")"
    done
done
