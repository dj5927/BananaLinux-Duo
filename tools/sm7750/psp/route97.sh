#!/bin/bash
set -eu
here=$(dirname "$0")
cmp "$here/lower-pad.h" lower-pad.h
cmp "$here/channel97.h" channel97.h
test "$(grep -c 'lowerPad.route(requested' SDLMain.cpp)" = 2
grep -Fq 'if (lowerPad.consume(event)) return;' SDLMain.cpp
grep -Fq 'if (iter == prevAxisValue_.end() || iter->second != value)' SDLJoystick.cpp
"$1/host/bin/aarch64-linux-g++" -std=c++17 -Wall -Werror -O2 -static "$here/route97.cpp" -o replay97
qemu-aarch64 -cpu cortex-a53 ./replay97
