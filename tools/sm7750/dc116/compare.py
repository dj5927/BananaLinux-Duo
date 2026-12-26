"""Compare Lab115 and Lab116 private mounted roots."""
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
before,after=tree(old),tree(new)
lib='usr/libexec/banana/'
client=lib+'run-flycast'
worker=lib+'sm7750/dc/worker.py'
guest=lib+'sm7750/dc/guest'
session=lib+'sm7750/beta3-owner-test-session.py'
assert set(after)-set(before)=={worker,guest}
assert not set(before)-set(after)
assert {k for k in before if before[k]!=after[k]}=={client,session}
assert after[guest]==before[client]
assert after[client]==after[worker]
assert after[client][:3]==before[client][:3] and after[session][:3]==before[session][:3]
assert (new/client).read_bytes()==Path(__file__).with_name('worker.py').read_bytes()
assert (new/session).read_bytes()==(old/session).read_bytes().replace(b"for d in ('dos','c64',",b"for d in ('dreamcast','scummvm','dos','c64',")
print('PASS',len(after),'entries, two additions, two changed, original guest retained')
