#!/bin/bash
set -euo pipefail
ulimit -c 0
r=$(realpath "$1")
d=$r/usr/lib/banana/sm7750-ps2-test
engine=$d/armsx2/armsx2-sdl
presenter=$d/armsx2/armsx2-presenter
PYTHONHOME="$r/usr" qemu-aarch64 -L "$r" "$r/usr/bin/python3.14" -B check.py "$r"
for app in "$engine" "$presenter";do
 if [ "$app" = "$engine" ];then lib=$d;name=libSDL3.so.0;else lib=$d/presenter;name=libSDL2-2.0.so.0;fi
 runner=(qemu-aarch64 -cpu cortex-a53 -L "$r" -E LD_LIBRARY_PATH="$lib:$r/usr/lib:$r/lib")
 deps=$("${runner[@]}" "$r/lib/ld-linux-aarch64.so.1" --list "$app")
 grep -F "$name => $lib/$name " <<<"$deps"
 if grep -Eq 'not found|/offline-abi/' <<<"$deps";then exit 1;fi
 for size in 640x360 960x540;do
  rc=0
  BANANA_OWNER_ARMSX2_OUTPUT="$size" timeout 8 "${runner[@]}" "$app" --headless "$size" /nonexistent.iso || rc=$?
  if [ "$app" = "$engine" ];then test "$rc" = 1;else test "$rc" = 69;fi
 done
done
test -x "$r/usr/libexec/banana/run-ps2"
test ! -e "$r/etc/banana/update-enabled"
echo 'PASS staged library paths and unqualified-session rejection'
