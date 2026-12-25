#!/bin/bash
set -euo pipefail
root=$(realpath "$1")
cc=$2
lib=$PWD/sdl/build/.libs
"$cc" -O2 -Isdl/include probe.c -L"$lib" -lSDL2 -o probe
"$cc" -O2 -Isdl/src/video/dummy test-saturn.c -o rotate
ulimit -c 0
qemu-aarch64 -cpu cortex-a53 -L "$root" ./rotate
"$cc" -O2 -Isdl/include screen.c -L"$lib" -lSDL2 -Wl,--export-dynamic -o screen
for board in retroid-duo retroid-duo-lite-plus;do
  run() {
    env -i PATH="$PATH" SDL_VIDEODRIVER=dummy SDL_BANANA_PANELS=top SDL_BANANA_TOP=DSI-1 \
      BANANA_BOARD="$board" BANANA_SM7750_SA_TOP_LEASE="$board" BANANA_TOP=DSI-1 BANANA_BOTTOM=DSI-2 BANANA_TOP_ROTATION=270 \
      "$@"
  }
  probe() {
    local msg=$1;shift
    run "$@" qemu-aarch64 -cpu cortex-a53 -L "$root" -E LD_LIBRARY_PATH="$lib:$root/usr/lib:$root/lib" ./probe "$msg"
  }
  for mismatch in BANANA_BOARD=duolite BANANA_BOTTOM=DP-1 BANANA_TOP=DSI-2 BANANA_TOP_ROTATION=0 BANANA_SM7750_SA_TOP_LEASE= BANANA_KYUHACHI_LITE_SESSION=kyuhachi-lite-private-v1 BANANA_DUO_EASYRPG_SESSION=duolite-easyrpg-owner-v1 SDL_BANANA_TOP_LOGICAL=640x480;do
    probe 'invalid top panel session' "$mismatch"
  done
  probe 'requires the DSI-1 top lease' SDL_BANANA_PANELS=side
  probe 'requires the DSI-1 top lease' SDL_BANANA_TOP=DSI-2
  for fd in '' 0 1 2 03 3x -1 2147483648;do
    probe 'valid inherited top lease required' BANANA_DRM_LEASE_FD="$fd"
  done
  run qemu-aarch64 -cpu cortex-a53 -L "$root" -E LD_LIBRARY_PATH="$lib:$root/usr/lib:$root/lib" ./screen
  echo "PASS $board"
done
engine="$root/usr/lib/banana/offline-abi/yabasanshiro/yabasanshiro"
loader="$root/lib/ld-linux-aarch64.so.1"
load=(qemu-aarch64 -cpu cortex-a53 -L "$root" "$loader" --inhibit-cache --library-path "$lib:$root/usr/lib:$root/lib")
"${load[@]}" --list "$engine" |grep -F "libSDL2-2.0.so.0 => $lib/libSDL2-2.0.so.0 "
mkdir -p version-home
env -i PATH="$PATH" HOME="$PWD/version-home" timeout 15 "${load[@]}" "$engine" --version
