"""Install the pause-aware Saturn engine on a disposable private overlay."""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

root, candidate = (Path(s).resolve(strict=True) for s in sys.argv[1:])
if root == Path('/') or os.path.lexists(root/'etc/banana/update-enabled'):
    raise ValueError('expected offline staging tree')
tools = root/'usr/libexec/banana'
etc = root/'etc/banana'
lite = (etc/'board').read_text().strip() == 'duolite'
updates = {}

def digest(data):
    return hashlib.sha256(data).hexdigest()

def checked(path,expected):
    if path.resolve(strict=True)!=path or not path.is_file():
        raise ValueError(path)
    data=path.read_bytes()
    if digest(data)!=expected:
        raise ValueError(path)
    return data

if lite:
    engine=root/'usr/lib/banana/owner-saturn-test/yabasanshiro'
    supervisor=tools/'pirry-owner-test-supervisor.py'
    old='96b20c0caa349a838e47370f4181094ea8a32dd9a5ec3d80cf386dd603673010'
    new='284267f3f1d2c9bf2a41f66a05289630d1b9acb484b8d3edb2820ad64dc8d0c1'
    expected='eef8aa751f0cf2ea65ba4ad7702dc3ff5dfdf88c83b3619b0c68204eb8465e4a'
    identity=etc/'private-ota-identity.json'
    info=json.loads(identity.read_bytes())
    if (info['board'],info['mode'],info['family'],info['release'])!=(
        'duolite','private-owner-only-test','duolite-rgds-v1','0.8.0.107-beta7'):
        raise ValueError('not a private Idle107 overlay')
    for name in ('release','version'):
        if (etc/name).read_text().strip()!=info['release']:
            raise ValueError(name)
        updates[etc/name]=b'0.8.0.113-beta7\n'
    info['release']='0.8.0.113-beta7'
    updates[identity]=(json.dumps(info,sort_keys=True)+'\n').encode()
else:
    engine=root/'usr/lib/banana/sm7750-saturn-test/yabasanshiro'
    supervisor=tools/'sm7750/pirry/supervisor.py'
    old='f43f7a43af9c9418da59fe5a72fe29115c799bb37e14cd25bb2ee8592c7260cd'
    new='89d00f18f2534576eeed2e6d6bb1a22628bf31928f0a4227ae4ab170699935b5'
    expected='7bf85798082190800fa527eae7a6ffebec95d8499b970b17a09d0b4c73c00fc6'
    if not (tools/'sm7750/audio111/report.py').is_file():
        raise ValueError('expected private Lab111')
checked(engine,old)
updates[engine]=checked(candidate,new)
script=checked(supervisor,expected).decode()
if script.count(old)!=1:
    raise ValueError('unexpected engine reference')
script=script.replace(old,new)
# Keep the parser inside the pinned supervisor. No runtime import from the game directory.
source=(Path(__file__).resolve().parents[1]/'frames.py').read_text()
parser=source[source.index('NUMBER = '):source.index('def collect(')]
anchor='def replay_runtime_diagnostics(log):'
rows='    rows=[line[:256] for line in data.splitlines()'
if script.count(anchor)!=1 or script.count(rows)!=1:
    raise ValueError('unexpected replay helper')
script=script.replace(anchor,parser+anchor).replace(rows,'''    try:
        import json
        entry = "Pirry timing: " + json.dumps(summary(data),sort_keys=True)
        log.seek(0,os.SEEK_END)
        log.write(("\\n"+entry+"\\n").encode("ascii"))
    except OSError:
        pass
'''+rows)
compile(script,str(supervisor),'exec')
updates[supervisor]=script.encode()
if lite:
    launcher=tools/'run-pirry-owner-test'
    before=checked(launcher,'70cf803a67513fc48d1ce50ee8dd453002d66e4c676995b4e372d82a59014b6a')
    if before.count(expected.encode())!=1:
        raise ValueError('unexpected shell launcher')
    updates[launcher]=before.replace(expected.encode(),digest(updates[supervisor]).encode())
for path,body in updates.items():
    if path.resolve(strict=True)!=path or not path.is_file():
        raise ValueError(path)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as out:
        out.write(body)
        os.fchmod(out.fileno(),path.stat().st_mode&0o777)
    os.replace(out.name,path)
    checked(path,digest(body))
print('PASS packed Saturn',new)
