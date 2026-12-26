#!/bin/bash
set -euo pipefail
ulimit -c 0
here=$(dirname "$(realpath "$0")")
base="$here/../portrait135"
tmp=$(mktemp -d /dev/shm/check151.XXXXXXXX)
trap 'if mountpoint -q "$tmp/root";then umount "$tmp/root" || exit 1;fi;rm -rf "$tmp"' EXIT
mkdir "$tmp/root"
cache=/mnt/g/Duo-Front-raw-cache18
mount -t squashfs -o ro,nodev,nosuid,loop "$cache/root-Flip152.squashfs" "$tmp/root"
for engine in sat dc;do
    src="$PWD/portrait135/$engine/src/video/dummy"
    dest="$tmp/$engine/src/video/dummy"
    mkdir -p "$dest"
    cp "$src/SDL_bananapanels.c" "$dest/"
    python3 -B "$here/apply.py" "$tmp/$engine"
    f="$dest/SDL_bananapanels.c"
    sed -n '/^#define PORTRAIT_OWNER /p' "$f" >"$tmp/owner.h"
    if [[ $engine == sat ]];then echo 'static unsigned long long read_ticks;' >>"$tmp/owner.h";fi
    sed -n '/^static int bp_overlap_drain(/,/^}/p; /^static int bp_test_present(/,/^}/p; /^int BP_PortraitFrame(int w,int h)$/,/^}/p; /^void BP_Quit(void)$/,/^}/p' "$f" >"$tmp/present.inc"
    sed -e 's/return enabled?"1":NULL/return enabled?"1":"0"/' -e '/^#define bp_single_pixels/c static int overlap,writes;\n#define bp_single_pixels(p,b,...) do {assert(!bp_exact_test.pending && (b)==((p)->front^1));writes++;}while(0)\n#define bp_wait_flips() ((void)0)\n#define BP_GBM_Disable() ((void)0)\n#define bp_free() ((void)0)' \
        -e '/^static const char \*SDL_getenv.*{/a\    if(!strcmp(name,"BANANA_OVERLAP151"))return overlap?"1":NULL;' \
        -e "/puts(\"PASS route/r $here/probe.inc" "$base/test-panel.c" >"$tmp/test.c"
    cp "$here/meter.h" "$tmp/"
    sed -i -e "/^#define bp_test_ack/r $here/event.inc" -e "/^#define bp_test_ack/d" -e "/^static void reset(void){/a\    SDL_zero(meter152);" "$tmp/test.c"
    grep -q '600 flips' "$tmp/test.c"
    ../lite-734*/work/out/host/bin/aarch64-linux-gcc -DSDL_BANANA_DUOLITE -std=gnu11 -Wall -Wextra -Werror -O2 -I"$tmp" -I"$src" -include "$tmp/owner.h" "$tmp/test.c" -o "$tmp/probe"
    qemu-aarch64 -L "$tmp/root" "$tmp/probe"
    PYTHONHOME="$tmp/root/usr" qemu-aarch64 -L "$tmp/root" "$tmp/root/usr/bin/python3.14" -B -c 'import ctypes,sys;lib=ctypes.CDLL(sys.argv[1]);lib.SDL_GetVersion;print("PASS SDL load",sys.argv[1])' "$cache/flip152/$engine.so"
done
