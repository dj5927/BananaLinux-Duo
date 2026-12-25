#!/bin/bash
set -euo pipefail
mkdir fake
cp -a "$1/." fake/
cd fake
old=$(awk '/^srcdir +=/{print $3;exit}' Makefile)
sed -i "s|$old|$PWD|g" Makefile
sed -i '/_this->hidden = /i\    _this->spec.freq = 48000;\n    _this->spec.samples = 4096;\n    _this->spec.format = AUDIO_F32SYS;\n    SDL_CalculateAudioSpec(\&_this->spec);' src/audio/dummy/SDL_dummyaudio.c
make -j2 build/libSDL2.la
