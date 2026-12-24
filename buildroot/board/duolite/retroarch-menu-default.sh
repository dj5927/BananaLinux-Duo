#!/bin/sh
# Change the immutable Duo Lite image template only; never touch /data.
set -eu
T=$(realpath -e "$1")
[ "$T" != / ] && [ "$(cat "$T/etc/banana/board")" = duolite ]
CFG="$T/etc/banana/retroarch.cfg"
[ -f "$CFG" ] && [ ! -L "$CFG" ]
[ "$(grep -c '^menu_driver[[:space:]]*=' "$CFG")" = 1 ]
grep -qxE 'menu_driver = "(rgui|ozone)"' "$CFG"
sed -i 's/^menu_driver = "rgui"$/menu_driver = "ozone"/' "$CFG"
grep -qx 'menu_driver = "ozone"' "$CFG"
