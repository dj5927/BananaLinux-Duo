#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d /dev/shm/face138.XXXXXXXX)
cache=/mnt/g/Duo-Front-raw-cache18
mkdir "$tmp"/{A,B}
trap 'for s in A B;do if mountpoint -q "$tmp/$s";then umount "$tmp/$s" || exit 1;fi;done;rm -rf "$tmp"' EXIT
mount -t squashfs -o ro,nodev,nosuid,loop "$cache/root-Face138.squashfs" "$tmp/A"
mount -t squashfs -o ro,nodev,nosuid,loop "$cache/root-Select137.squashfs" "$tmp/B"
root=$tmp/A
bin=$root/usr/libexec/banana
(cd "$bin" && sha256sum -c "$here/files.sha256")
for mode in nintendo xbox;do
    PYTHONHOME="$root/usr" SDL_JOYSTICK_DEVICE=/dev/null SDL_AUDIO_DRIVER=dummy SDL_VIDEO_DRIVER=dummy qemu-aarch64 -L "$root" "$root/usr/bin/python3.14" -B "$here/test.py" "$root" "$bin" "$mode"
done
python3 -B - "$tmp" <<'PY'
from pathlib import Path
import sys,hashlib,os,stat
root=Path(sys.argv[1])
def tree(base):
    result={}
    for p in base.rglob('*'):
        st=p.lstat()
        if stat.S_ISREG(st.st_mode):
            with p.open('rb') as f: value=hashlib.file_digest(f,'sha256').digest()
        elif stat.S_ISLNK(st.st_mode):
            value=os.readlink(p)
        else:
            value=st.st_rdev
        result[str(p.relative_to(base))]=(st.st_uid,st.st_gid,st.st_mode,value)
    return result
a,b=tree(root/'A'),tree(root/'B')
diff={name for name in a.keys()|b.keys() if a.get(name)!=b.get(name)}
expected={'etc/banana/'+f for f in ['release','version','front-variant','private-ota-identity.json']}
expected.update('usr/libexec/banana/'+f for f in ['face138.py','run-owner-armsx2','run-owner-ppsspp'])
assert diff==expected,sorted(diff)
for f in expected:
    if f in b:assert a[f][:3]==b[f][:3],f
assert a['usr/libexec/banana/face138.py'][:3]==(0,0,stat.S_IFREG|0o644)
print('PASS',len(a),'entries',sorted(diff))
PY
