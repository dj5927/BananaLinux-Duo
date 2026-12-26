#!/bin/bash
# Compare candidate and recovery trees with no writable mount.
set -euo pipefail
tmp=$(mktemp -d)
mkdir "$tmp"/{A,B}
trap 'for s in A B;do if mountpoint -q "$tmp/$s";then umount "$tmp/$s";fi;rmdir "$tmp/$s";done; rmdir "$tmp"' EXIT
for slot in A B;do
    mount -t squashfs -o ro,nodev,nosuid,loop "$slot.sqfs" "$tmp/$slot"
done
cmp direct "$tmp/A/usr/bin/banana-ui"
cmp ../sm118/direct "$tmp/B/usr/bin/banana-ui"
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
ui='usr/bin/banana-ui'
if (diff!={ui} or a[ui][:3]!=(0,0,stat.S_IFREG|0o755) or
        b[ui][:3]!=(0,0,stat.S_IFREG|0o777) or a[ui][3]==b[ui][3]):
    raise ValueError(sorted(diff)[:10])
print('PASS',len(a),'entries, only BananaFront changed, root-owned 0777 to 0755')
PY
