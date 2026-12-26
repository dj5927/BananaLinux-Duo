"""Test the private overlay change using only a copied DC105 config."""
import json
from pathlib import Path
import sys
import tempfile
from stage import stage, render

original = Path(sys.argv[1]).read_bytes()
for fault in ('profile', 'release', 'sink', 'symlink', 'none'):
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        etc = root/'etc/banana'
        etc.mkdir(parents=True)
        info = dict(board='duolite', mode='private-owner-only-test',
                    family='duolite-rgds-v1', release='0.8.0.105-beta7')
        if fault == 'profile':
            info['mode'] = 'public'
        identity = etc/'private-ota-identity.json'
        identity.write_text(json.dumps(info))
        for name in ('board','release','version'):
            (etc/name).write_text(info['board' if name=='board' else 'release']+'\n')
        if fault == 'release':
            (etc/'release').write_text("0.8.0.104-beta7\n")
        sink = root/'usr/share/pipewire/front.conf'
        sink.parent.mkdir(parents=True)
        other = root/'original.conf'
        other.write_bytes(original)
        if fault == 'symlink':
            sink.symlink_to(other)
        else:
            sink.write_bytes(original + (b' ' if fault=='sink' else b''))
        before = {p:p.read_bytes() for p in root.rglob('*') if p.is_file()}
        try:
            stage(root)
        except ValueError:
            if fault=='none' or any(p.read_bytes()!=b for p,b in before.items()):
                raise
        else:
            if fault!='none' or sink.read_bytes()!=render(original):
                raise ValueError(fault)
            info['release']='0.8.0.107-beta7'
            if json.loads(identity.read_bytes())!=info or any(
                    (etc/name).read_text()!=info['release']+'\n' for name in ('release','version')):
                raise ValueError("identity")
print("PASS private overlay, profile, version, unexpected sink and symlink")
