#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
lite=("$PWD"/../lite-734*/work/out/host)
sm=("$PWD"/../sm-full-sa-local-lock-v3-plan*/out/host)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
flags=(-std=c11 -O2 -Wall -Wextra -Werror -fPIC)
for host in "${lite[0]}" "${sm[0]}"; do
    "$host/bin/aarch64-linux-gcc" "${flags[@]}" -shared "$here/portrait.c" -lEGL -lGLESv2 -Wl,-z,defs -o "$tmp/portrait.so"
    if readelf -Ws "$tmp/portrait.so" |grep -E 'glReadPixels|glMapBuffer'; then exit 1;fi
    echo "PASS ARM64 $host"
done
cp -r "${lite[0]}"/aarch64*/sysroot/usr/include/{EGL,GLES3,KHR} "$tmp/"
gcc "${flags[@]}" -I"$tmp" "$here/test.c" -l:libEGL.so.1 -l:libGL.so.1 -o "$tmp/test"
EGL_PLATFORM=surfaceless LIBGL_ALWAYS_SOFTWARE=1 "$tmp/test"
gcc "${flags[@]}" -I"$tmp" "$here/test-import.c" "$here/portrait.c" -l:libEGL.so.1 -l:libGL.so.1 -o "$tmp/test-import"
EGL_PLATFORM=surfaceless LIBGL_ALWAYS_SOFTWARE=1 "$tmp/test-import"
