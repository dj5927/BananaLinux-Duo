#!/bin/bash
set -eu
src=$(realpath "$1")
picker=$(realpath "$(dirname "$0")/picker.c")
out=$PWD/picker
cd "$src"
gcc -std=gnu11 -O2 -I. -ffunction-sections -fdata-sections -Wl,--gc-sections "$picker" Base/*.c Host/Host.c Core/Bls.c Core/BootEntry.c -o "$out"
