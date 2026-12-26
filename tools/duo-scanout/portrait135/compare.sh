#!/bin/bash
# In a private mount namespace. Compare the 136 candidate with 133.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
cache=/mnt/g/Duo-Front-raw-cache18
tmp=$(mktemp -d /dev/shm/compare135.XXXXXXXX)
mkdir "$tmp"/{A,B}
trap 'for s in A B;do if mountpoint -q "$tmp/$s";then umount "$tmp/$s";fi;rmdir "$tmp/$s";done; rmdir "$tmp"' EXIT
a=$cache/root-Gpu136.squashfs
b=$cache/root-Clock133.squashfs
ui=pad131/banana-ui
mount -t squashfs -o ro,nodev,nosuid,loop "$a" "$tmp/A"
mount -t squashfs -o ro,nodev,nosuid,loop "$b" "$tmp/B"
cmp "$ui" "$tmp/A/usr/bin/banana-ui"
cmp "$here/../../../system/rootfs/usr/bin/banana-perf" "$tmp/A/usr/bin/banana-perf"
(cd "$tmp/A";sha256sum -c "$here/files.sha256")
for target in owner-saturn-test owner-easycast-test;do
    PYTHONHOME="$tmp/A/usr" qemu-aarch64 -L "$tmp/A" "$tmp/A/usr/bin/python3.14" -B -c 'import ctypes,sys;lib=ctypes.CDLL(sys.argv[1]);lib.SDL_GetVersion;print("PASS installed",sys.argv[1])' "$tmp/A/usr/lib/banana/$target/libSDL2-2.0.so.0"
done
python3 -B - "$tmp" "$here/files.sha256" <<'PY'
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
changed={line.split()[1] for line in Path(sys.argv[2]).read_text().splitlines()}
expected=changed|{'etc/banana/'+f for f in ('private-ota-identity.json','version','release','front-variant')}
if diff!=expected or len(changed)!=5 or any(a[key][:3]!=b[key][:3] or a[key][3]==b[key][3] for key in changed):
    raise ValueError(sorted(diff)[:20])
print('PASS Lite',len(a),'entries',sorted(diff))
PY
umount "$tmp/A" "$tmp/B"
