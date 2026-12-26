"""Build an ELIZA playback-only UCM tree outside the source image."""
import hashlib
from pathlib import Path
import shutil
import sys


def render(data):
    if hashlib.sha256(data).hexdigest() != '4fa976a0dfa27870e7e81db181cf2ca0b1558d7235a6bbc5401e83c5dcdf2b61':
        raise ValueError('expected audited Armada ELIZA HiFi')
    text = data.decode().split('SectionDevice."Headset" {', 1)[0]
    lines = [line for line in text.splitlines() if not
             ('cset ' in line and ('MultiMedia3 Mixer' in line or 'MultiMedia4 Mixer' in line))]
    result = '\n'.join(lines).rstrip()+'\n'
    if (result.count('SectionDevice.') != 2 or result.count('cset ') != 11
            or any(key in result for key in ('_TX', 'Capture', 'ADC ', 'DMIC', 'Mic Jack'))):
        raise ValueError('unexpected ELIZA playback definition')
    return result.encode()


def build(root, dest):
    root = root.resolve(strict=True)
    source = root/'usr/share/alsa/ucm2'
    rel = Path('RetroidPocket/ELIZA/HiFi.conf')
    if root == Path('/') or dest.resolve().is_relative_to(root) or dest.exists():
        raise ValueError('use a new private destination outside the source tree')
    if (source/rel).resolve(strict=True) != source/rel:
        raise ValueError('unexpected config link')
    payload = render((source/rel).read_bytes())
    shutil.copytree(source,dest,symlinks=True)
    path = dest/rel
    path.unlink()
    with path.open('xb') as f:
        f.write(payload)
    path.chmod(0o644)
    print(hashlib.sha256(payload).hexdigest())


if __name__ == '__main__':
    build(*map(Path,sys.argv[1:]))
