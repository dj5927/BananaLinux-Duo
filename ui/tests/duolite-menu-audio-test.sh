#!/bin/sh
# Tests the real Sound entry points using a delayed ALSA fixture, no hardware.
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT HUP INT TERM
"${CXX:-c++}" -std=c++17 -O2 -pthread -Wall -Wextra -Werror -DBANANA_ALSA \
    -DBANANA_MENU_AUDIO_TEST_ROUTE=\""$temp/route"\" \
    -I"$here/tests/duolite-audio-fixture" "$here/src/sound.cpp" "$here/tests/duolite-menu-audio-test.cpp" \
    -o "$temp/duolite-menu-audio-test"
"$temp/duolite-menu-audio-test" "$temp"
