#!/bin/bash
# Use only in a disposable build directory, with reviewed sources.
set -eu
. ./env.sh
test ! -e stage
test ! -e runtime
test ! -e pw
test ! -e wp
bash sources.sh
bash lua.sh
bash pw.sh
bash wp.sh
mkdir aligned
cp "$AUDIO_CONFIG/front-wp.conf" aligned/
sed -e 's/period-size = 1024/period-size = 960/' -e 's/headroom = 512/headroom = 960/' "$AUDIO_CONFIG/front.conf" >aligned/front.conf
bash stage.sh runtime
aarch64-linux-gcc -O2 -Wall -Werror probe.c -lasound -o probe
aarch64-linux-g++ -std=c++17 -O2 -DBANANA_ALSA -I"$UI" menu.cpp "$SOUND_OBJECT" -lasound -lpthread -o menu
