"""Update one engine on the private Lite staging overlay, after staging the audio libraries."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile

root, binary = [Path(arg).resolve() for arg in sys.argv[1:]]
if root==Path('/') or (root/'etc/banana/board').read_text().strip()!='duolite':
    raise ValueError('expected Lite staging tree')
info=json.loads((root/'etc/banana/private-ota-identity.json').read_bytes())
if info['mode']!='private-owner-only-test' or info['release'] not in ('0.8.0.98-beta7','0.8.0.103-beta7','0.8.0.104-beta7','0.8.0.105-beta7'):
    raise ValueError('expected private Pad98, Wake103, Sat104 or DC105 staging overlay')
base=root/'usr/lib/banana/owner-gpu-test'
manifest=base/'armsx2-owner-manifest.json'
engine=base/'armsx2/armsx2-sdl'
for path in (engine,manifest):
    if path.resolve(strict=True)!=path or not path.is_file():
        raise ValueError(path)
doc=json.loads(manifest.read_bytes())
item,=[i for i in doc['files'] if i['path']=='armsx2/armsx2-sdl']
old=hashlib.sha256(engine.read_bytes()).hexdigest()
payload=binary.read_bytes()
new=hashlib.sha256(payload).hexdigest()
if old!='9ee7eeb116f17ad77522e01441d5af57573f4889cfd3f6358207ab56ae647e29' or old!=item['sha256']:
    raise ValueError('expected original Lite engine')
if new!='aba0b689ec3614726d30eea566440fbcb96e3aaee2691464ec7c4ba4463cdf00':
    raise ValueError('expected tested Pad98 engine')
item.update(bytes=len(payload),sha256=new)
for path,data in [(engine,payload),(manifest,(json.dumps(doc,sort_keys=True)+'\n').encode())]:
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(data)
    tmp=Path(f.name)
    tmp.chmod(path.stat().st_mode&0o777)
    tmp.replace(path)
