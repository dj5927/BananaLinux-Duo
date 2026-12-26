#!/bin/bash
set -euo pipefail
root=$(mktemp -d /dev/shm/ppsspp167.XXXXXXXX)
trap 'if mountpoint -q "$root";then umount "$root" || exit 1;fi;rmdir "$root"' EXIT
mount -t squashfs -o ro,nodev,nosuid,loop sm168/A.sqfs "$root"
lib="$root/usr/lib/banana/sm7750-psp-test"
qemu-aarch64 -L "$root" "$root/lib/ld-linux-aarch64.so.1" --inhibit-cache --library-path "$lib:$root/lib:$root/usr/lib" --list "$lib/ppsspp/PPSSPPSDL"
python3 -B - "$root" <<'PY'
from pathlib import Path
import runpy,sys,os,socket,tempfile
p=Path(sys.argv[1])/'usr/libexec/banana/sm7750/psp'
bridge=runpy.run_path(str(p/'supervisor.py'))
bridge['verify_components'](Path(sys.argv[1])/'usr/lib/banana/sm7750-psp-test')
status=runpy.run_path(str(p/'lite_status.py'))
with tempfile.TemporaryDirectory(dir='/dev/shm') as d:
    report=status['report']
    def path(s):
        if s!='/run/banana':
            assert Path(s).parent==Path(d)
            return Path(s)
        return Path(d)
    report.__globals__['Path']=path
    dest=Path(d)/('mkxp-status-'+str(os.getpid()))
    os.environ['BANANA_EASY_STATUS_FILE']=str(dest)
    a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_DGRAM)
    with a,b:
        b.settimeout(1)
        for state in (b'M',b'G',b'F',b'G',b'M'):
            active,detail=bridge['state167'](state)
            caps=bridge['CAPS167'] if active else 'quit'
            assert report(detail,caps)
            assert dest.read_text().splitlines()==['running',detail,'BANANA_SA_CAPS_V1:'+caps]
            for cmd,code in [(b'FAST_FORWARD',b'T'),(b'MENU_TOGGLE',b'P')]+[(k+b' '+bytes([i]),v+bytes([i])) for k,v in [(b'SAVE_STATE',b'S'),(b'LOAD_STATE',b'L')] for i in range(49,54)]:
                request=bridge['translate167'](cmd,active)
                if active:
                    assert a.send(request)==len(code) and b.recv(3)==code
                else:assert request is None
print('PASS installed PSP state reports and command datagrams')
PY
