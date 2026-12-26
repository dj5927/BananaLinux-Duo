"""Exercise interruptions in a disposable B file before preparing trial boot records."""
import hashlib, os, shutil, sys
from pathlib import Path

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

base=Path(sys.argv[1])
previous=base/'sm168/B.sqfs'
update=base/'sm169/A.sqfs'
target=Path('B.sqfs')
expected='4239e32b653a4042989799231fbff65edb18bef7b80f8820c6514d5e78b91610'
assert Path.cwd().is_relative_to('/dev/shm') and not target.is_symlink()
assert sha(previous)=='0ae38a4933e4a88b91438d77184bff442e4bd78eb540147fb9444035011d3d9c'
assert sha(update)==expected
with previous.open('rb') as src,target.open('xb') as dst:shutil.copyfileobj(src,dst)
def valid():
    return target.stat().st_size==437522432 and sha(target)==expected
assert not valid()
def stage(stream,write,limit=437522432):
    remaining=limit
    while remaining:
        data=stream.read(min(remaining,4<<20))
        if not data:return False
        buf=memoryview(data)
        while buf:
            n=write(buf)
            if not n or n<0 or n>len(buf):return False
            remaining-=n
            buf=buf[n:]
    return not stream.read(1)

# A padded end can look complete after a short write. Require the byte
# count, durable flush and exact readback before publishing trial files.
def attempt(stop,short=False):
    with update.open('rb') as src,target.open('r+b') as dst:
        dst.truncate(437522432)
        def write(data):
            room=stop-dst.tell()
            if short:room=min(room,65535)
            return dst.write(data[:room]) if room>0 else 0
        complete=stage(src,write)
        dst.flush()
        os.fsync(dst.fileno())
    matches=valid()
    print('write limit',stop,'complete',complete,'digest matches',matches)
    return complete and matches

for end in (4096,218761216,437522431):
    assert not attempt(end)
assert valid()  # Last byte was zero even without the last write.
assert attempt(437522432,short=True)
from io import BytesIO
for data in [b'',b'abc',b'abcde']:
    assert not stage(BytesIO(data),BytesIO().write,4)
assert stage(BytesIO(b'abcd'),BytesIO().write,4)
for result in (0,None,-1,5):
    assert not stage(BytesIO(b'abcd'),lambda buf:result,4)
for offset in [0,218761216,437522431]:
    with target.open('r+b') as f:
        f.seek(offset)
        b=f.read(1)
        f.seek(offset)
        f.write(bytes([b[0]^1]))
    assert not valid()
    with target.open('r+b') as f:
        f.seek(offset)
        f.write(b)
assert valid()
print('PASS local B readback and three corruption cases')
