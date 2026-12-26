"""Compare two mounted, trusted Lite roots after packing, including symlinks and modes."""
from pathlib import Path
import hashlib
import json
import os
import stat
import sys
from stage import render

def inventory(root):
    for path in root.rglob('*'):
        st = path.lstat()
        if stat.S_ISREG(st.st_mode):
            with path.open('rb') as f:
                value = hashlib.file_digest(f,'sha256').digest()
        elif stat.S_ISLNK(st.st_mode):
            value = os.readlink(path)
        else:
            value = st.st_rdev
        yield str(path.relative_to(root)), ((st.st_mode,st.st_uid,st.st_gid),value)

old, new = (Path(p).resolve(strict=True) for p in sys.argv[1:])
if old == new or Path('/') in (old,new):
    raise ValueError("use separate read-only roots")
x,y = map(lambda r:dict(inventory(r)), (old,new))
if x.keys()!=y.keys() or any(x[k][0]!=y[k][0] for k in x):
    raise ValueError("root inventory or metadata changed")
changes = {k for k in x if x[k]!=y[k]}
sink = 'usr/share/pipewire/front.conf'
ident = 'etc/banana/private-ota-identity.json'
allowed = {sink,ident,'etc/banana/version','etc/banana/release','etc/banana/front-variant'}
if changes!=allowed or (new/sink).read_bytes()!=render((old/sink).read_bytes()):
    raise ValueError(sorted(changes))
before, after = (json.loads((r/ident).read_bytes()) for r in (old,new))
if {k for k in before.keys()|after.keys() if before.get(k)!=after.get(k)} != {'release','source_receipt_sha256'}:
    raise ValueError('unexpected OTA identity change')
for r,doc,version in ((old,before,'105'),(new,after,'107')):
    if doc['release']!=f'0.8.0.{version}-beta7' or doc['board']!='duolite' or doc['mode']!='private-owner-only-test':
        raise ValueError('wrong build')
    for name in ('version','release'):
        if (r/'etc/banana'/name).read_text().strip()!=doc['release']:
            raise ValueError(name)
print('PASS', len(x), 'entries, only sink and build metadata changed')
