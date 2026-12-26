#!/bin/bash
# In a private mount namespace. Compare both candidates to their direct inputs.
set -euo pipefail
tmp=$(mktemp -d /dev/shm/compare168.XXXXXXXX)
mkdir "$tmp"/{A,B}
trap 'for s in A B;do if mountpoint -q "$tmp/$s";then umount "$tmp/$s";fi;rmdir "$tmp/$s";done; rmdir "$tmp"' EXIT
a=/mnt/g/Duo-Front-raw-cache18/root-Route170.squashfs
b=/mnt/g/Duo-Front-raw-cache18/root-Profile169.squashfs
ui=/mnt/g/Duo-Front-raw-cache18/route170/banana-ui
mount -t squashfs -o ro,nodev,nosuid,loop "$a" "$tmp/A"
mount -t squashfs -o ro,nodev,nosuid,loop "$b" "$tmp/B"
cmp "$ui" "$tmp/A/usr/bin/banana-ui"
python3 -B - "$tmp" lite <<'PY'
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
expected={'usr/bin/banana-ui','etc/banana/front-variant','etc/banana/private-ota-identity.json','etc/banana/release','etc/banana/version'}
assert len(expected)==5 and all(a[p][:3]==b[p][:3] for p in expected)
if diff!=expected:
    raise ValueError(sorted(diff)[:20])
print('PASS',sys.argv[2],len(a),'entries',sorted(diff))
PY
umount "$tmp/A" "$tmp/B"
