#!/bin/sh
# No DRM, no system volume changes: run with a throwaway receipt.
set -eu
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
${CC:-cc} ${CFLAGS:-} -std=c11 -O2 -Wall -Wextra -Werror "$here/duolite-game-hud-test.c" -o "$tmp/hud-test"
if [ -n "${HUD_TEST_RUNNER:-}" ]; then
    "${HUD_TEST_RUNNER}" "$tmp/hud-test" "$tmp/osd"
else
    "$tmp/hud-test" "$tmp/osd"
fi
