#!/bin/bash
set -eu
ulimit -c 0
r=$(realpath "$1")
python3 -B screen.py "$3"
"$2" -O2 -Wall -Werror -I"$(dirname "$2")/../aarch64-buildroot-linux-gnu/sysroot/usr/include/SDL2" screen.c -lSDL2 -Wl,--export-dynamic -o screen
for board in retroid-duo retroid-duo-lite-plus;do
 for scale in 2 3;do
  echo "$board scale=$scale"
  env -i PATH="$PATH" SDL_VIDEODRIVER=dummy SDL_BANANA_PANELS=top SDL_BANANA_TOP=DSI-1 BANANA_SM7750_PS2_PRESENT=sm7750-ps2-v1 BANANA_BOARD="$board" BANANA_SM7750_SA_TOP_LEASE="$board" BANANA_TOP=DSI-1 BANANA_BOTTOM=DSI-2 BANANA_TOP_ROTATION=270 timeout 12 qemu-aarch64 -cpu cortex-a53 -L "$r" -E LD_LIBRARY_PATH="$PWD:$r/usr/lib:$r/lib" ./screen "$scale"
 done
done
