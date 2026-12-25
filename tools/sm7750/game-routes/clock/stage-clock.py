"""Stage only in a disposable Lab36 private tree, never on a running device."""
from pathlib import Path
import hashlib
import os
import sys
import tempfile
import subprocess

MUTED = '/usr/share/banana/sm7750/muted-alsa.conf'
MARK = '    export BANANA_SM7750_LEASE_MODE=1\n'
BLOCK = """    # The private null PCM cannot pace the core when page flips do not block.
    if [ "${ALSA_CONFIG_PATH:-}" = "/usr/share/banana/sm7750/muted-alsa.conf" ]; then
        printf '%s\\n' 'audio_enable = "false"' 'vrr_runloop_enable = "true"' >> "$DUOCFG" ||
            { rm -f "$DUOCFG"; exit 1; }
    fi
"""


def stage(root):
    if root.resolve() == Path('/'):
        raise ValueError('refusing live root')
    launcher = root / 'usr/libexec/banana/run-retroarch'
    for path, digest in [
        (launcher, '437716cdbfe04a4712abc07f76fc670f78cf88464d2bb208cc40304a9447320d'),
        (root / MUTED[1:], '5318f0362c29de651d197bce839a47efb393cf06b29e2a837040898498ad7d58'),
    ]:
        if not path.resolve().is_relative_to(root.resolve()) or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f'unexpected Lab36 input {path}')
    source = launcher.read_text()
    if source.count(MARK) != 1:
        raise ValueError('ambiguous SM7750 append')
    with tempfile.TemporaryDirectory(dir=launcher.parent) as work:
        tmp = Path(work) / launcher.name
        tmp.write_text(source.replace(MARK, BLOCK + MARK))
        subprocess.run(['sh', '-n', tmp], check=True)
        tmp.chmod(0o755)
        os.replace(tmp, launcher)


if __name__ == '__main__':
    stage(Path(sys.argv[1]))
