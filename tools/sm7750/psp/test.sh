#!/bin/bash
# Run inside a private mount namespace from the candidate directory.
set -euo pipefail
r=$(mktemp -d /dev/shm/sm93.XXXXXX)
trap 'umount "$r" && rmdir "$r"' EXIT
mount -t squashfs -o loop,ro,nodev,nosuid "$1" "$r"
p="$r/usr/lib/banana/offline-abi/PPSSPPSDL"
symbols() { readelf --dyn-syms --wide "$1" | awk '$5=="GLOBAL" && $7!="UND" {print $8}' | LC_ALL=C sort; }
diff -u <(symbols "$p/libSDL3.so.0") <(symbols libSDL3.so.0)
"$2/host/bin/aarch64-linux-gcc" -x c - -o probe -ldl <<'C'
#include <dlfcn.h>
#include <stdio.h>
#include <stdbool.h>
int main(void) {
    void *lib=dlopen("libSDL3.so.0",RTLD_NOW);
    if(!lib){puts(dlerror());return 2;}
    bool (*init)(unsigned)=dlsym(lib,"SDL_Init");
    const char *(*error)(void)=dlsym(lib,"SDL_GetError");
    if(!init || !error || init(0x20))return 3;
    puts(error());
    return 0;
}
C
run=(timeout 10 qemu-aarch64 -L "$r" -E LD_LIBRARY_PATH="$PWD:$p:$r/usr/lib:$r/lib" -E SDL_VIDEO_DRIVER=kmsdrm)
"${run[@]}" ./probe
"${run[@]}" ./PPSSPPSDL && exit 4 || test $? = 1
sed -n '/^static bool BananaOwnerLeaseRequested(void)/,/^static int BananaOwnerOpenLease(void)/p' SDL_kmsdrmvideo.c | sed '$d' >lease.inc
"$2/host/bin/aarch64-linux-gcc" -I. -I"$2/host/aarch64-buildroot-linux-gnu/sysroot/usr/include/libdrm" "$(dirname "$0")/fixture.c" -o fixture
export BANANA_OWNER_GPU_SA_LEASE=sm7750-gles-v1 BANANA_DRM_LEASE_FD=3
export BANANA_TOP=DSI-1 BANANA_BOTTOM=DSI-2 BANANA_TOP_ROTATION=270
export BANANA_BOARD=retroid-duo BANANA_SM7750_SA_TOP_LEASE=retroid-duo
"${run[@]}" ./fixture 3</dev/null
"${run[@]}" -strace ./probe 3</dev/null 2>trace | grep -F 'invalid or non-upper DRM lease'
grep -aq 'ioctl(3,0xc01064c8' trace
if grep -aE '/dev/(tty|input|dri)|VT_SETMODE|libudev.so' trace; then exit 5; fi
echo PASS
