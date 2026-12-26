"""Verify that only the private boot report was added to a packed shared root."""
import hashlib
import os
from pathlib import Path
import stat
import sys

old, new = map(lambda p: Path(p).resolve(strict=True),sys.argv[1:])
if Path('/') in (old,new) or old==new:
    raise ValueError('supply two different mounted images')

def all_files(root):
    result={}
    for path in root.rglob('*'):
        s=path.lstat()
        value=s.st_rdev
        if stat.S_ISREG(s.st_mode):
            with path.open('rb') as stream:
                value=hashlib.file_digest(stream,'sha256').digest()
        elif stat.S_ISLNK(s.st_mode):
            value=os.readlink(path)
        result[path.relative_to(root)] = (s.st_mode,s.st_uid,s.st_gid,value)
    return result

x,y=map(all_files,(old,new))
folder=Path('usr/libexec/banana/sm7750')
launcher=folder/'beta3-owner-test-session.py'
report=folder/'audio111'
expected={report,report/'report.py',report/'playback-plan.py'}
if set(y)-set(x)!=expected or x.keys()-y.keys():
    raise ValueError('unexpected root inventory')
if {k for k in x if x[k]!=y[k]}!={launcher} or x[launcher][:3]!=y[launcher][:3]:
    raise ValueError('unexpected changes to installed files')
for path in expected:
    mode,uid,gid,_=y[path]
    if uid or gid or mode&0o022:
        raise ValueError(path)
here=Path(__file__).resolve().parent
for src in (here/'report.py',here.parent/'playback-plan.py'):
    if src.read_bytes()!=(new/report/src.name).read_bytes():
        raise ValueError(src)
print('PASS',len(y),'entries, only boot report and launcher changed')
