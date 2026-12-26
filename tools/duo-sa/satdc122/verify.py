"""Validate the installed set. Run only the digest/file guards, never a game."""
from pathlib import Path
import subprocess
import sys
from stage import SAT, RUN, SUP, digest, prepare, read


def guard(text, start, end, folder, result):
    body = text[text.index(start):text.index(end, text.index(start))]
    check = 'set -eu\ndeny(){ exit 69; }\nruntime="$1"\nsupervisor="$2"\n'+body
    p = subprocess.run(['sh','-c',check,'check',folder,folder/'supervisor'])
    if p.returncode != result:
        raise ValueError((start,p.returncode,result))


family, root, base, work = sys.argv[1:]
root,base,work = [Path(p).resolve(strict=True) for p in (root,base,work)]
updates = prepare(family,base,work)
for name, data in updates.items():
    read(root,name,digest(data))
    if (root/name).stat().st_uid or (root/name).stat().st_mode & 0o022:
        raise ValueError('unexpected file permissions '+name)
if family == 'lite':
    old = (base/RUN).read_text()
    new = (root/RUN).read_text()
    candidate = (work/'lite-overlay'/RUN).read_text()
    first = '[ -x "$runtime/yabasanshiro" ]'
    end = '# Exactly'
    guard(old,first,end,(base/SAT).parent,0)
    guard(candidate,first,end,(root/SAT).parent,69)
    guard(new,first,end,(base/SAT).parent,69)
    guard(new,first,end,(root/SAT).parent,0)
    guard(old,first,end,(root/SAT).parent,69)
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        target = folder/'supervisor'
        for data, result in ((updates[SUP],0),((base/SUP).read_bytes(),69),(updates[SUP]+b' ',69)):
            target.write_bytes(data)
            target.chmod(0o644)
            guard(new,'[ -f "$supervisor" ]','exec /usr/bin/python3',folder,result)
    dc='usr/libexec/banana/run-owner-flycast'
    for where, result in ((root,0),(base,69)):
        guard((root/dc).read_text(),'[ -x "$runtime/flycast" ]','unset LD_PRELOAD',
              where/'usr/lib/banana/owner-easycast-test',result)
    print('PASS Lite stale candidate reproduced, matching pairs admitted, mixed sets refused')
print('PASS',family,len(updates),'files with runtime pins and modes')
