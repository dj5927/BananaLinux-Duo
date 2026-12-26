#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
work=$(mktemp -d /dev/shm/psp167.XXXXXXXX)
trap 'rm -rf "$work"' EXIT
cp ui142/src/sa-owner-controls.h "$work/"
python3 -B "$here/ui.py" "$work"
../lite-734*/work/out/host/bin/aarch64-linux-g++ -std=c++17 -O2 -static -I"$work" "$here/test.cpp" -o "$work/test"
qemu-aarch64 -cpu cortex-a53 "$work/test"
python3 -B - "$here/bridge.inc" <<'PY'
import sys
exec(open(sys.argv[1]).read())
for key,code in [(b'SAVE_STATE',b'S'),(b'LOAD_STATE',b'L')]:
    for n in range(10):
        slot=str(n).encode()
        cmd=key+b' '+slot
        assert translate167(cmd,True)==(code+slot if 1<=n<=5 else None)
        assert translate167(cmd,False)==None
        assert translate167(cmd+b'0',True)==None
for playing in (False,True):
    for cmd,out in [(b'MENU_TOGGLE',b'P'),(b'FAST_FORWARD',b'T')]:
        assert translate167(cmd,playing)==(out if playing else None)
for c in (b'',b'M',b'GG',b'?',b'G',b'F'):
    assert state167(c)[0]==(c in (b'G',b'F'))
print("PASS FIFO translation and engine status")
PY
