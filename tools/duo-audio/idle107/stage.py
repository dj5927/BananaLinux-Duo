"""Keep the dedicated Lite menu sink open between cues on a private DC105 overlay."""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

def render(original):
    if hashlib.sha256(original).hexdigest() != '1306965d53a233a4bfb9c1021e13eada7295c0c24fbc7a5bc708fc46a2cb7cab':
        raise ValueError("expected DC105 48 kHz aligned sink")
    body = original.replace(b'session.suspend-timeout-seconds = 180',
                            b'session.suspend-timeout-seconds = 0')
    if hashlib.sha256(body).hexdigest() != '8c0a8c09a61792a5a3c6e778d00c03dd77b121eb7ad30f45ae2f132336087968':
        raise ValueError("unexpected sink policy")
    return body

def stage(root):
    root = root.resolve(strict=True)
    etc = root/'etc/banana'
    identity = etc/'private-ota-identity.json'
    sink = root/'usr/share/pipewire/front.conf'
    paths = (identity, sink, etc/'version', etc/'release', etc/'board')
    if root == Path('/') or any(p.resolve(strict=True) != p or not p.is_file() for p in paths):
        raise ValueError("expected disposable Lite staging directory")
    info = json.loads(identity.read_bytes())
    old, new = '0.8.0.105-beta7', '0.8.0.107-beta7'
    if (info['mode'], info['board'], info['family'], info['release']) != (
            'private-owner-only-test', 'duolite', 'duolite-rgds-v1', old):
        raise ValueError("not a private DC105 base")
    if (etc/'board').read_text().strip() != 'duolite' or any(
            (etc/k).read_text().strip() != old for k in ('version','release')):
        raise ValueError("board or version mismatch")
    info['release'] = new
    updates = {sink: render(sink.read_bytes()), etc/'version': (new+'\n').encode(),
               etc/'release': (new+'\n').encode(), identity: (json.dumps(info,sort_keys=True)+'\n').encode()}
    for path, data in updates.items():
        with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
            f.write(data)
            os.fchmod(f.fileno(),path.stat().st_mode & 0o777)
        os.replace(f.name,path)

if __name__ == '__main__':
    stage(Path(sys.argv[1]))
