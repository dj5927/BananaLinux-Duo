#!/bin/sh
# Exact Sound worker with mock ALSA and isolated proc/route markers; no sound device.
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
"${CXX:-c++}" -std=c++17 -O2 -pthread -Wall -Wextra -Werror -Wno-unused-parameter -DBANANA_ALSA \
 -DBANANA_MENU_AUDIO_TEST_ROUTE=\""$tmp/route"\" -DBANANA_SHARED_AUDIO_TEST_ROOT=\""$tmp"\" \
 -I"$here/tests/duolite-audio-fixture" "$here/src/sound.cpp" "$here/tests/duolite-shared-audio-test.cpp" -o "$tmp/test"
"$tmp/test" "$tmp"
