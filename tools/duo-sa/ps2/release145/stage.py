"""Offline 144 -> 146 slot rehearsal. Only writes disposable files, no device paths."""
import hashlib
from pathlib import Path
import subprocess as sp
import tempfile
import shutil

here=Path(__file__).resolve().parent
old=Path('sm144/A.sqfs')
new=Path('sm146/A.sqfs')
pins={'A':'d2181a2d6af7ea6951a4b8243e103683bc1c09167be6435e8a3547706283bba5',
      'B':'eb6e1ba0c138c2d89a90b179fc21c00cbba6b596242e353bdc79fd2ed46dd2ac'}
size=437522432
def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

with tempfile.TemporaryDirectory(dir='/dev/shm') as tmp:
    d=Path(tmp)
    assert old.is_file() and new.is_file()
    assert old.stat().st_size==new.stat().st_size==size
    active=d/'A.sqfs'
    candidate=d/'B.sqfs'
    shutil.copyfile(old,active)
    active.chmod(0o400)
    assert digest(active)==pins['A']
    assert digest(new)==pins['B']
    # Keep old A while the new B is incomplete. Never use a computed
    # candidate hash as authority for accepting its own contents.
    with new.open('rb') as src,candidate.open('xb') as dst:
        dst.write(src.read(67108864))
    assert candidate.stat().st_size==67108864 and digest(candidate)!=pins['B']
    assert digest(active)==pins['A']
    with new.open('rb') as src,candidate.open('ab') as dst:
        src.seek(candidate.stat().st_size)
        shutil.copyfileobj(src,dst,1048576)
    assert digest(candidate)==pins['B']
    # Model the two independently pinned boot preferences in memory.
    with (d/'lab-pins.h').open('x') as f:
        for compare,name in [('==','lab_pin'),('!=','backup_pin')]:
            for slot,h in pins.items():
                print('#if LAB_SLOT',compare,ord(slot),file=f)
                print("static const struct slot_pin %s={'%s',%d,{%s}};"%(
                    name,slot,size,','.join(map(str,bytes.fromhex(h)))),file=f)
                print('#endif',file=f)
    for n in [65,66]:
        sp.run(['gcc','-std=gnu11','-Wall','-Werror','-Wno-unused-function','-O2',
                '-DLAB_SLOT='+str(n),'-I'+tmp,'-Ism146/boot',here/'recovery.c',
                '-lcrypto','-o',d/'check'],check=True)
        sp.run([d/'check',active,candidate,candidate],check=True)
    with candidate.open('r+b') as f:
        f.seek(size//2)
        byte=f.read(1)
        f.seek(-1,1)
        f.write(bytes([byte[0]^1]))
    assert digest(candidate)!=pins['B'] and digest(active)==pins['A']
    print('PASS disposable B after 64 MiB interruption, full comparison, corruption rejected, A intact')
