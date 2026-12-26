#!/bin/sh
# Private SM7750 only. Initial launch and native reset use the same PID.
set -eu
umask 077
deny() { echo 'EasyRPG: shared upper screen and parent menu required' >&2; exit 69; }
[ "$#" = 2 ] && [ "$1" = easyrpg ] || deny
sys=$1
entry=$2
case "$entry" in /data/roms/easyrpg/*) ;; *) deny;; esac
[ -f "$entry" ] && [ "$(readlink -f "$entry")" = "$entry" ] || deny
case "$(basename "$entry" | tr '[:upper:]' '[:lower:]')" in rpg_rt.ldb|*.zip|*.easyrpg) ;; *) deny;; esac
unset LD_LIBRARY_PATH LD_PRELOAD LD_AUDIT PYTHONHOME PYTHONPATH DISPLAY WAYLAND_DISPLAY SDL_BANANA_READBACK SDL_KMSDRM_FIRST SDL_GAMECONTROLLERCONFIG_FILE
R=/usr/lib/banana/sm7750-easyrpg
mark=/etc/banana/sm7750-easyrpg-owner-test
[ -f "$mark" ] && [ ! -L "$mark" ] &&
[ "$(cat "$mark")" = sm7750-easyrpg-owner-test-v1 ] &&
[ "${BANANA_SA_PAUSE_FILE:-}" = "/run/banana/rpg-pause-$$" ] &&
[ "$(/usr/bin/python3 -I -B -S /usr/libexec/banana/sm7750/shared-owner-runtime.py)" = "${BANANA_BOARD:-}" ] &&
"$R/guard" || deny
export BANANA_RPG_RUNTIME="$R" BANANA_RPG_DATA=/data BANANA_SA_LAUNCHER=/usr/libexec/banana/run-easyrpg
export SDL_VIDEODRIVER=dummy SDL_RENDER_DRIVER=software SDL_BANANA_PANELS=top SDL_BANANA_TOP=DSI-1 SDL_AUDIODRIVER=alsa
export LANG=C.UTF-8 LC_CTYPE=C.UTF-8
exe=easyrpg-player
