#!/bin/bash
# Run only against the approved local Alpha 04 source and matched SDKs.
set -euo pipefail
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
for family in lite sm;do
    cmp "$P/tools/sm7750/ps2/input98/menu-pad.h" "$E/${family}2/menu-pad.h"
    python3 -B "$P/tools/sm7750/ps2/input98/test-loop.py" "$E/${family}2/Main.cpp"
done
python3 -B "$P/tools/duo-peel/test-bridge.py"
python3 -B "$P/tools/duo-peel/test-launch.py" "$E/app"
src=$E/applied
base=$D/peel4/base
gcc -std=c11 -O2 -Wall -Wextra -Werror "$src/test-menu.c" -o "$work/menu"
"$work/menu"
export LD_LIBRARY_PATH=$D/peel4/mesa-host/usr/lib/x86_64-linux-gnu
export LIBRARY_PATH=$LD_LIBRARY_PATH
export LIBGL_ALWAYS_SOFTWARE=1
gcc -I"$base/mesa/include" "$src"/{test-gl,duo-gl}.c -l:libEGL.so.1 -l:libGLESv2.so.2 -o "$work/gl"
"$work/gl"
gen=$D/peel4/cores/core-src/src/video_core/shader/generator/glsl_shader_gen.cpp
sed -n '/^constexpr std::string_view VSUniformBlockHead/,/^\/\/\/ The depth of the PICA/p' "$gen" >"$work/block.inc"
g++ -std=c++17 -I"$work" -I"$base/mesa/include" "$src/test-shader.cpp" -l:libEGL.so.1 -l:libGLESv2.so.2 -o "$work/link"
"$work/link"
echo PASS-SOURCE123
