"""Install only on a fresh private Lite overlay."""
from pathlib import Path
import hashlib
import json
import os
import sys
import tempfile

root, candidate = map(lambda x:Path(x).resolve(strict=True),sys.argv[1:])
if root==Path('/') or (root/'etc/banana/board').read_text().strip()!='duolite':
    raise ValueError('expected Lite staging root')
identity=json.loads((root/'etc/banana/private-ota-identity.json').read_bytes())
if (identity['mode'],identity['family'],identity['release'])!=(
        'private-owner-only-test','duolite-rgds-v1','0.8.0.105-beta7'):
    raise ValueError('expected DC105 private overlay')
old='2f72bb0e81508c752438d8bfb7cd9c728d06fc9366c3bd81e1b444ed9e73b3ca'
new='609e969f6c4f63bd6eb69a9836df59ab363f5736a038be74b99c5eaa2837e85c'
engine=root/'usr/lib/banana/owner-easycast-test/flycast'
launcher=root/'usr/libexec/banana/run-owner-flycast'


def read(path,digest):
    if not path.is_file() or path.resolve()!=path:
        raise ValueError(path)
    data=path.read_bytes()
    if hashlib.sha256(data).hexdigest()!=digest:
        raise ValueError(path)
    return data


read(engine,old)
payload=read(candidate,new)
command=read(launcher,'6b328ef7221d721027535f37d88ca44b6a0369f815630af7eb04c02b949b7cd8')
if command.count(old.encode())!=1:
    raise ValueError('unexpected engine reference')
for path,data in [(engine,payload),(launcher,command.replace(old.encode(),new.encode()))]:
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        f.write(data)
    os.chmod(f.name,path.stat().st_mode&0o777)
    os.replace(f.name,path)
    read(path,hashlib.sha256(data).hexdigest())
print('PASS private Lite Flycast',new)
