"""Replace only the headless engine in an expendable Lab96 overlay."""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

root, binary = [Path(arg).resolve() for arg in sys.argv[1:]]
if root == Path('/') or (root/'etc/banana/update-enabled').exists():
    raise ValueError('expected an offline staging root')
base = root/'usr/lib/banana/sm7750-ps2-test'
manifest = base/'armsx2-owner-manifest.json'
engine = base/'armsx2/armsx2-sdl'
for path in (manifest,engine):
    if path.resolve(strict=True)!=path or not path.is_file():
        raise ValueError(path)
doc=json.loads(manifest.read_bytes())
if doc['scope']!='sm7750-owner-armsx2-headless-v1':
    raise ValueError('unexpected engine manifest')
item, = [entry for entry in doc['files'] if entry['path']=='armsx2/armsx2-sdl']
old = hashlib.sha256(engine.read_bytes()).hexdigest()
if old!='ff6e7fb5512f29f21676b6d0fda544030988a09ef945ef808ddfc213fcec9422' or item['sha256']!=old:
    raise ValueError('expected Lab96 engine')
payload = binary.read_bytes()
digest = hashlib.sha256(payload).hexdigest()
if digest!='e2394ca171b04321ba43779418f8859c633164e30458f85b5cdd402f709bce85':
    raise ValueError('expected tested SM build')
item.update(bytes=len(payload),sha256=digest)

def put(path, data, mode):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(data)
    os.chmod(f.name,mode)
    os.replace(f.name,path)

put(engine,payload,0o755)
put(manifest,json.dumps(doc).encode(),0o644)
