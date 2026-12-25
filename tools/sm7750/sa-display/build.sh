#!/bin/bash
set -euo pipefail
sm=$(realpath "$1")
src=$(realpath "$2")
hud=$(realpath "$3")
mkdir sdl
cp -a "$sm/." sdl/
cp "$src"/src/video/dummy/{SDL_bananapanels.c,SDL_bananaownerflip.h,SDL_bananaportrait.h,duolite-neon.h,saturn-2x.h} sdl/src/video/dummy/
cp "$src/src/video/offscreen/SDL_offscreenopengles.c" sdl/src/video/offscreen/
cp "$hud" sdl/src/video/dummy/
python3 -B port.py
cd sdl
old=$(awk '/^srcdir +=/{print $3;exit}' Makefile)
sed -i "s|$old|$PWD|g;s/^CFLAGS  = /CFLAGS  = -DSDL_BANANA_DUOLITE=1 /" Makefile
touch src/video/dummy/SDL_bananapanels.c src/video/offscreen/SDL_offscreenopengles.c
make -j2 build/libSDL2.la
