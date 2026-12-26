#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d /dev/shm/start141.XXXXXXXX)
cache=/mnt/g/Duo-Front-raw-cache18
mkdir "$tmp"/{A,B}
trap 'for s in A B;do if mountpoint -q "$tmp/$s";then umount "$tmp/$s" || exit 1;fi;done;rm -rf "$tmp"' EXIT
mount -t squashfs -o ro,nodev,nosuid,loop "$cache/root-Start141.squashfs" "$tmp/A"
mount -t squashfs -o ro,nodev,nosuid,loop "$cache/root-Arcade140.squashfs" "$tmp/B"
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
expected.add('usr/libexec/banana/ra-settings.py')
assert diff==expected,sorted(diff)
for f in expected:assert a[f][:3]==b[f][:3],f
print('PASS',len(a),'entries',sorted(diff))
PY
root=$tmp/A
cmp "$root/usr/libexec/banana/ra-settings.py" start141/ra-settings.py
export PYTHONHOME=$root/usr BANANA_RA_ROOT=$root QEMU_LD_PREFIX=$root
export BANANA_DUO_BF_OWNER_TEST_APPROVED=1 BANANA_BF_PROBE_PID=111 BANANA_BF_PROBE_RECEIPT=/run/banana/test-only
export TMPDIR=$tmp
qemu-aarch64 -L "$root" "$root/usr/bin/python3.14" -B "$here/probe.py" "$root" "$tmp" "$root/usr/libexec/banana/ra-settings.py" "$tmp/B/usr/libexec/banana/ra-settings.py"
