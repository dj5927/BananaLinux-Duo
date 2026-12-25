#!/bin/bash
set -euo pipefail
root=$(realpath "$1")
tools=$root/usr/libexec/banana
sup=$tools/pirry-owner-test-supervisor.py
sat=$root/usr/lib/banana/owner-saturn-test
grep -Fq "$(sha256sum "$sup"|cut -d' ' -f1)" "$tools/run-pirry-owner-test"
grep -Fq "$(sha256sum "$sat/yabasanshiro"|cut -d' ' -f1)" "$sup"
grep -Fq "$(sha256sum "$sat/libSDL2-2.0.so.0"|cut -d' ' -f1)" "$sup"
strings "$sat/yabasanshiro" |grep -Fx BANANA_SATURN_CONTROL_ACK
qemu-aarch64 -L "$root" -E LD_LIBRARY_PATH="$sat:$root/usr/lib:$root/lib" "$sat/yabasanshiro" --version
bash fps-qa.sh "$2" "$sup" "$root"
