"""Check read-only mounted Idle107 -> Sat113 or Lab111 -> Lab113."""
import hashlib
import os
from pathlib import Path
import stat
import sys

def tree(root):
    files={}
    for path in root.rglob('*'):
        st=path.lstat()
        content=st.st_rdev
        if stat.S_ISREG(st.st_mode):
            with path.open('rb') as f:
                content=hashlib.file_digest(f,'sha256').digest()
        elif stat.S_ISLNK(st.st_mode):
            content=os.readlink(path)
        files[path.relative_to(root).as_posix()]=(st.st_mode,st.st_uid,st.st_gid,content)
    return files

old,new=(Path(s).resolve(strict=True) for s in sys.argv[1:])
if old==new or Path('/') in (old,new):
    raise ValueError("use separate test roots")
lite=(old/'etc/banana/board').read_text().strip()=='duolite'
expected=({
    'usr/lib/banana/owner-saturn-test/yabasanshiro',
    'usr/libexec/banana/pirry-owner-test-supervisor.py',
    'usr/libexec/banana/run-pirry-owner-test',
    'etc/banana/front-variant','etc/banana/version','etc/banana/release',
    'etc/banana/private-ota-identity.json'
} if lite else {
    'usr/lib/banana/sm7750-saturn-test/yabasanshiro',
    'usr/libexec/banana/sm7750/pirry/supervisor.py'
})
before,after=tree(old),tree(new)
if before.keys()!=after.keys() or any(before[k][:3]!=after[k][:3] for k in before):
    raise ValueError("inventory, ownership or modes differ")
changed={k for k in before if before[k]!=after[k]}
if changed!=expected:
    raise ValueError(sorted(changed ^ expected))
print('PASS','Lite' if lite else 'shared',len(before),'entries',len(changed),'expected changes')
