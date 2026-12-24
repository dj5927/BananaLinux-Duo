#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Package-independent AArch64 unit proof. No runtime image, ROM or BIOS.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/../../../.." && pwd)
archive=$(realpath "${1:?pinned pirry tar.gz}")
out=$(realpath -m "${2:?empty private output directory}")
cross=${3:?aarch64 toolchain prefix, without trailing dash}
qemu=${4:?qemu-aarch64 executable}
gles=${5:?pinned Khronos GLES include directory}
[ ! -e "$out" ] || { echo "Require a fresh output directory" >&2; exit 2; }
[ "$(sha256sum "$archive" | cut -d' ' -f1)" = a63c3e4a9dd76fabb84911fce0332a3940d8089db893b7ebc6e02cc5c2b34095 ]
mkdir -p "$out/src" "$out/tmp"
export TMPDIR="$out/tmp"
# Only exact text source files and the listed patch contexts are extracted.
# Upstream archive also contains unrelated prebuilt Windows/Vulkan binaries.
python3 - "$archive" "$out/src" "$repo/tools/saturn-pirry/banana-port.patch" "$here/pirry-lite-rgds-semantics.patch" <<'PY'
import re,sys,tarfile
from pathlib import Path
arc,out,old,new=sys.argv[1:]
out=Path(out)
wanted=set()
for patch in (old,new):
    wanted.update(re.findall(r'^--- a/(.+)$',Path(patch).read_text(),re.M))
wanted.update("yabause/src/"+n for n in (
    "vdp2.cpp","scsp.c","scspdsp.c","memory.c","vidsoft.c",
    "vulkan/VIDVulkanCInterface.h","titan/titan.h",
    "sh2_dynarec_devmiyax/dynalib_arm64.s"))
prefix="yabasanshiro-pirry-4b7b7721ad9de6039281390762372f364a1f30a6/"
with tarfile.open(arc) as tar:
    for f in tar:
        if not f.isfile() or not f.name.startswith(prefix):continue
        p=f.name[len(prefix):]
        if ".." in Path(p).parts:raise ValueError("unsafe archive path")
        if (p in wanted or (p.startswith("yabause/src/") and len(p.split("/"))==3 and p.endswith((".h",".hpp")))
                or (p.startswith(("yabause/src/c68k/","yabause/src/titan/")) and p.endswith(".h"))):
            target=out/p;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(tar.extractfile(f).read())
for p in wanted:
    if not (out/p).is_file(): raise ValueError("missing source "+p)
PY
cd "$out/src"
patch -p1 --fuzz=0 < "$repo/tools/saturn-pirry/banana-port.patch"
patch -p1 --fuzz=0 < "$here/pirry-lite-rgds-semantics.patch"
cd yabause/src
flags=(-O1 -mcpu=cortex-a73 -ffunction-sections -fdata-sections -DARCH_IS_LINUX -DAARCH64
       -D_OGLES3_ -D__RETORO_ARENA__ -DIMPROVED_SAVESTATES -DHAVE_LIBGL=1 -I. -I"$gles")
"$cross-gcc" -c -mcpu=cortex-a73 sh2_dynarec_devmiyax/dynalib_arm64.s -o "$out/dynalib.o"
"$cross-g++" -std=c++11 "${flags[@]}" -c vdp2.cpp -o "$out/vdp2.o"
for unit in scsp scspdsp memory vidsoft; do
    "$cross-gcc" -std=gnu11 "${flags[@]}" -c "$unit.c" -o "$out/$unit.o"
done
"$cross-g++" -static -std=c++11 "${flags[@]}" "$here/test-pirry-vdp2.cpp" "$out/vdp2.o" -Wl,--gc-sections -lpthread -o "$out/test-vdp2"
"$cross-gcc" -static -std=gnu11 "${flags[@]}" "$here/test-pirry-dsp.c" "$out/scsp.o" "$out/scspdsp.o" -Wl,--gc-sections -lpthread -lm -o "$out/test-dsp"
"$cross-gcc" -static -std=gnu11 "${flags[@]}" "$here/test-pirry-vdp1.c" "$out/vidsoft.o" -Wl,--gc-sections -lpthread -lm -o "$out/test-vdp1"
for test in vdp2 dsp vdp1; do "$qemu" -cpu cortex-a72 "$out/test-$test"; done
sha256sum "$out/"*.o
