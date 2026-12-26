"""Stage on a disposable private overlay, never on a running device."""
from pathlib import Path
import hashlib
import os
import sys
import tempfile

trace = sys.argv[1:2] == ['--pause-markers']
root, candidate = map(lambda x: Path(x).resolve(strict=True),sys.argv[2 if trace else 1:])
if root == Path('/') or (root/'etc/banana/update-enabled').exists():
    raise ValueError('expected private staging root')
tools = root/'usr/libexec/banana'
lite = (root/'etc/banana/board').read_text().strip()=='duolite'
if lite:
    engine = root/'usr/lib/banana/owner-saturn-test/yabasanshiro'
    sup = tools/'pirry-owner-test-supervisor.py'
    launcher = tools/'run-pirry-owner-test'
    old = '4cf84d23ed51d06189bcb0db9855a686c9f1e6081603fb7c8a95b9c6cf86fed7'
    new = '96b20c0caa349a838e47370f4181094ea8a32dd9a5ec3d80cf386dd603673010'
    expected = '37c571d409ac99f899871115db316021cf26598b98fd32dc3c9f8052f1181dbd'
else:
    engine = root/'usr/lib/banana/sm7750-saturn-test/yabasanshiro'
    sup = tools/'sm7750/pirry/supervisor.py'
    old = 'a36585b7030090e5b338f56bc2e44312fddac26df4104de121dd552186dad3a6'
    new = 'f43f7a43af9c9418da59fe5a72fe29115c799bb37e14cd25bb2ee8592c7260cd'
    expected = 'c507957b033ef475489ea3300a64d04cdede37312ea56e167e03bf62cc28668d'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(path,sha):
    if path.resolve(strict=True)!=path or not path.is_file():
        raise ValueError(path)
    data = path.read_bytes()
    if digest(data)!=sha:
        raise ValueError(path)
    return data


if trace:
    new = ('284267f3f1d2c9bf2a41f66a05289630d1b9acb484b8d3edb2820ad64dc8d0c1' if lite else
           '89d00f18f2534576eeed2e6d6bb1a22628bf31928f0a4227ae4ab170699935b5')
read(engine,old)
payload = read(candidate,new)
script = read(sup,expected).replace(old.encode(),new.encode())
if script.count(new.encode())!=1 or len(payload)>4*1024**2:
    raise ValueError('unexpected engine or supervisor')
compile(script,str(sup),'exec')
updates = {engine:payload,sup:script}
if lite:
    original = read(launcher,'7ad40aeb84d43f9da378f84e4e1e9aa167473a93736cfadf03bda565f2806f6a')
    if original.count(expected.encode())!=1:
        raise ValueError('unexpected launcher')
    updates[launcher]=original.replace(expected.encode(),digest(script).encode())
for path,data in updates.items():
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as tmp:
        tmp.write(data)
    os.chmod(tmp.name,path.stat().st_mode & 0o777)
    os.replace(tmp.name,path)
    read(path,digest(data))
print('PASS staged',new)
