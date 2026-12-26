#!/bin/bash
# In a private mount namespace. Compare both candidates to their direct inputs.
set -euo pipefail
tmp=$(mktemp -d /dev/shm/compare137.XXXXXXXX)
mkdir "$tmp"/{A,B}
trap 'for s in A B;do if mountpoint -q "$tmp/$s";then umount "$tmp/$s";fi;rmdir "$tmp/$s";done; rmdir "$tmp"' EXIT
cmp sm137-{fixed,release}/ui/obj/*/src/settings_gamepanel.o
cmp lite137-{fixed,release}/obj/settings_gamepanel.o
cache=/mnt/g/Duo-Front-raw-cache18
cmp sm131/A.sqfs sm137/B.sqfs
for target in shared lite;do
if [[ $target == shared ]];then
    a=sm137/A.sqfs
    b=sm134/A.sqfs
    ui=sm137/direct
else
    a=$cache/root-Select137.squashfs
    b=$cache/root-Gpu136.squashfs
    ui=lite137-release/banana-ui
fi
mount -t squashfs -o ro,nodev,nosuid,loop "$a" "$tmp/A"
mount -t squashfs -o ro,nodev,nosuid,loop "$b" "$tmp/B"
cmp "$ui" "$tmp/A/usr/bin/banana-ui"
python3 -B - "$tmp" "$target" <<'PY'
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
    expected.update('etc/banana/'+f for f in ['release','version','front-variant','private-ota-identity.json'])
if diff!=expected or a[ui][:3]!=(0,0,stat.S_IFREG|0o755) or a[ui][3]==b[ui][3]:
    raise ValueError(sorted(diff)[:20])
print('PASS',sys.argv[2],len(a),'entries',sorted(diff))
PY
umount "$tmp/A" "$tmp/B"
done
