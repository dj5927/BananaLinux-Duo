#!/bin/bash
# In a private mount namespace. Compare both candidates to their direct inputs.
set -euo pipefail
cache=/mnt/g/Duo-Front-raw-cache18
tmp=$(mktemp -d /dev/shm/compare129.XXXXXXXX)
mkdir "$tmp"/{A,B}
trap 'for s in A B;do if mountpoint -q "$tmp/$s";then umount "$tmp/$s";fi;rmdir "$tmp/$s";done; rmdir "$tmp"' EXIT
for model in lite shared;do
    if [[ $model == lite ]]; then
        a=$cache/root-Step129.squashfs
        b=$cache/root-Priority127.squashfs
        ui=pad129/banana-ui
    else
        a=sm129/A.sqfs
        b=sm129/B.sqfs
        ui=sm129/direct
    fi
    mount -t squashfs -o ro,nodev,nosuid,loop "$a" "$tmp/A"
    mount -t squashfs -o ro,nodev,nosuid,loop "$b" "$tmp/B"
    cmp "$ui" "$tmp/A/usr/bin/banana-ui"
    python3 -B - "$tmp" "$model" <<'PY'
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
expected={ui}
if sys.argv[2]=='lite':
    expected.update('etc/banana/'+f for f in ('private-ota-identity.json','version','release','front-variant'))
if diff!=expected or a[ui][:3]!=(0,0,stat.S_IFREG|0o755) or a[ui][3]==b[ui][3]:
    raise ValueError(sorted(diff)[:20])
print('PASS',sys.argv[2],len(a),'entries',sorted(diff))
PY
    umount "$tmp/A" "$tmp/B"
done
