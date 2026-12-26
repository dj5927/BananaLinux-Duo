"""Register PSP only on a disposable private Lab98 overlay."""
import os
import shutil
import sys
from pathlib import Path
from stage100 import TOOLS, BASE

root, overlay, ui = map(lambda x: Path(x).resolve(), sys.argv[1:])
tools = root/'usr/libexec/banana'
reg = root/'etc/banana/systems.conf'
session = tools/'sm7750/beta3-owner-test-session.py'
marker = Path('etc/banana/sm7750-psp-owner-test')
launcher = tools/'run-psp'
if (root == Path('/') or (root/'etc/banana/update-enabled').exists()
        or not (root/'etc/banana/sm7750-ps2-owner-test').is_file()
        or '[psp]' in reg.read_text() or session.read_text().count('"ps2","psx","saturn"') != 1
        or any(os.path.lexists(p) for p in [launcher,root/marker,root/BASE,root/TOOLS])):
    raise ValueError('need fresh private SM7750 overlay')
if (overlay/marker).read_bytes() != b'sm7750-psp-owner-test-v1\n':
    raise ValueError('wrong PSP build')
for rel in (TOOLS,BASE):
    shutil.copytree(overlay/rel,root/rel)
    for p in [root/rel, *(root/rel).rglob('*')]:
        p.chmod(0o755 if p.is_dir() or p.name=='PPSSPPSDL' else 0o644)
shutil.copyfile(overlay/marker,root/marker)
(root/marker).chmod(0o644)
launcher.write_text("""#!/bin/sh
set -eu
unset LD_PRELOAD LD_LIBRARY_PATH LD_AUDIT PYTHONPATH PYTHONHOME
exec /usr/bin/python3 -E -s -B /usr/libexec/banana/sm7750/psp/supervisor.py "$@"
""")
launcher.chmod(0o755)
session.write_text(session.read_text().replace('"ps2","psx","saturn"', '"ps2","psp","psx","saturn"'))
with reg.open('a') as f:
    f.write("""
[psp]
name = PlayStation Portable
maker = Sony
ext = iso cso chd pbp
run = /usr/libexec/banana/run-psp %ROM%
perf = steady
flat = yes
""")
shutil.copyfile(ui,root/'usr/bin/banana-ui')
