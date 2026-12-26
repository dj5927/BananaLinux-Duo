#!/bin/bash
# In a private mount namespace. Compare both candidates to their direct inputs.
set -euo pipefail
tmp=$(mktemp -d /dev/shm/compare168.XXXXXXXX)
mkdir "$tmp"/{A,B}
trap 'for s in A B;do if mountpoint -q "$tmp/$s";then umount "$tmp/$s";fi;rmdir "$tmp/$s";done; rmdir "$tmp"' EXIT
cmp sm131/A.sqfs sm168/B.sqfs
a=sm168/A.sqfs
b=sm155/A.sqfs
ui=sm168/direct
mount -t squashfs -o ro,nodev,nosuid,loop "$a" "$tmp/A"
mount -t squashfs -o ro,nodev,nosuid,loop "$b" "$tmp/B"
cmp "$ui" "$tmp/A/usr/bin/banana-ui"
python3 -B - "$tmp" shared "$(dirname "$0")/files.sha256" <<'PY'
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
expected=set(open(sys.argv[3]).read().split()[1::2])
assert len(expected)==5 and all(a[p][:3]==b[p][:3] for p in expected)
if diff!=expected:
    raise ValueError(sorted(diff)[:20])
print('PASS',sys.argv[2],len(a),'entries',sorted(diff))
PY
umount "$tmp/A" "$tmp/B"
