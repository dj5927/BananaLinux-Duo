"""Integrate a private Lab64 tree into a new disposable staging directory."""
from pathlib import Path
import os
import sys
import tempfile

root, executable = map(Path,sys.argv[1:])
if root.resolve()==Path('/') or root.is_symlink():
    raise SystemExit('expected a disposable staging root')
def put(path,data,mode):
    target=root/path
    if target.is_symlink() or not target.resolve().is_relative_to(root.resolve()):
        raise SystemExit(f'unsafe staging path: {target}')
    with tempfile.NamedTemporaryFile(dir=target.parent,delete=False) as tmp:
        tmp.write(data)
    os.chmod(tmp.name,mode)
    os.replace(tmp.name,target)
marker='etc/banana/sm7750-pirry-owner-test'
launcher='usr/libexec/banana/run-saturn'
session='usr/libexec/banana/sm7750/beta3-owner-test-session.py'
registry='etc/banana/systems.conf'
if any((root/name).exists() for name in (marker,launcher,'etc/banana/update-enabled')):
    raise SystemExit('unexpected pre-existing route or updater')
for path in ('usr/libexec/banana/sm7750/pirry/supervisor.py',
             'usr/lib/banana/sm7750-saturn-test/yabasanshiro',
             'usr/lib/banana/sm7750-saturn-test/libSDL2-2.0.so.0'):
    if not (root/path).is_file() or (root/path).is_symlink():
        raise SystemExit('missing private runtime')
s=(root/session).read_text()
cfg=(root/registry).read_text()
if s.count('"psx","snes"')!=1 or '[saturn]' in cfg or 'owner-dashboard-check'.encode() in executable.read_bytes():
    raise SystemExit('unexpected registry/session or instrumented executable')
s=s.replace('"psx","snes"','"psx","saturn","snes"')
compile(s,session,'exec')
cfg+='''\n[saturn]
name = Sega Saturn
maker = Sega
ext = chd cue iso m3u
run = /usr/libexec/banana/run-saturn %ROM%
perf = steady
flat = yes
'''
put(session,s.encode(),(root/session).stat().st_mode & 0o777)
put(registry,cfg.encode(),0o644)
put(launcher,Path('run-saturn').read_bytes(),0o755)
put('usr/bin/banana-ui',executable.read_bytes(),0o755)
put(marker,b'sm7750-pirry-owner-test-v1\n',0o644)
