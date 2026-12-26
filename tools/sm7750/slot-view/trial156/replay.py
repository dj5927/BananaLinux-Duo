"""Use only synthetic partition files in a new scratch directory."""
import hashlib
import os
from pathlib import Path
import subprocess

region=1<<30
a,b,old=map(Path,('A.sqfs','B.sqfs','old.sqfs'))
size=b.stat().st_size
used=int.from_bytes(b.open('rb').read(48)[40:48],'little')
assert size-4096 < used <= size < region
def check(label,expected):
    disk.flush()
    os.fsync(disk.fileno())
    actual=[]
    for exe in ('old65','old66','next65','next66'):
        actual.append(subprocess.check_output(['./'+exe],text=True).strip())
    print(label,actual)
    if actual!=expected.split():
        raise ValueError((label,expected,actual))

def copy(src,offset,begin,end):
    disk.seek(offset+begin)
    with src.open('rb') as stream:
        stream.seek(begin)
        while begin<end:
            part=stream.read(min(end-begin,1<<20))
            if not part:raise EOFError(src)
            disk.write(part)
            begin+=len(part)

def flip(offset):
    disk.seek(offset)
    byte=disk.read(1)
    disk.seek(offset)
    disk.write(bytes([byte[0]^1]))

with open('test.p3','x+b') as disk:
    disk.truncate(2*region)
    copy(a,0,0,a.stat().st_size)
    copy(old,region,0,old.stat().st_size)
    check('initial','A B A A')
    # Invalidate B before staging its body. Publish its first sector last.
    disk.seek(region)
    disk.write(bytes(512))
    check('invalidated','A A A A')
    start=512
    for end in (4096,65536,1<<20,size//2,size-4096,size):
        copy(b,region,start,end)
        check('body '+str(end),'A A A A')
        start=end
    copy(b,region,0,32)
    check('partial superblock','A A A A')
    copy(b,region,32,512)
    check('full verified','A A A B')
    flip(region+size//2)
    check('damaged B','A A A A')
    flip(8192)
    check('both damaged','STOP STOP STOP STOP')
    flip(region+size//2)
    check('B only','STOP STOP B B')
    flip(8192)
    check('restored','A A A B')
print('PASS156')
