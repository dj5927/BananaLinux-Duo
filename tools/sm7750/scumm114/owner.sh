# Shared private SD only. Require the live upper lease and the parent FIFO.
deny() { echo "ScummVM owner session unavailable" >&2; exit 69; }
[ "$#" = 1 ] || deny
case "$1" in /data/roms/scummvm/*) ;; *) deny;; esac
case "$1" in */../*|*/./*|*//*) deny;; esac
unset LD_PRELOAD LD_AUDIT LD_LIBRARY_PATH PYTHONHOME PYTHONPATH DISPLAY WAYLAND_DISPLAY SDL_KMSDRM_FIRST
unset BANANA_SCUMMVM_BIN BANANA_SCUMMVM_DATA BANANA_DEFAULTS_FILE SDL_BANANA_READBACK
board=$(/usr/bin/python3 -I -B -S /usr/libexec/banana/sm7750/shared-owner-runtime.py) || deny
case "$board" in retroid-duo|retroid-duo-lite-plus) ;; *) deny;; esac
[ "${BANANA_BOARD:-}" = "$board" ] &&
[ "${BANANA_SM7750_SA_TOP_LEASE:-}" = "$board" ] &&
[ "${BANANA_SCUMM_OWNER_TEST_SESSION:-}" = sm7750-scummvm-owner-test-v1 ] &&
[ "${BANANA_SYSTEM:-}" = scummvm ] &&
[ "${BANANA_TOP:-}:${BANANA_BOTTOM:-}:${BANANA_TOP_ROTATION:-}" = DSI-1:DSI-2:270 ] &&
[ "${BANANA_RA_CMD:-}" = /run/banana/retroarch.cmd ] &&
[ -p "$BANANA_RA_CMD" ] && [ ! -L "$BANANA_RA_CMD" ] || deny
case "${BANANA_DRM_LEASE_FD:-}" in ''|0*|1|2|*[!0-9]*) deny;; esac
[ -c "/proc/self/fd/$BANANA_DRM_LEASE_FD" ] || deny
[ "$(readlink -f "$1")" = "$1" ] || deny
