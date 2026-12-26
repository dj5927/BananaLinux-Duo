"""Patch a fresh private Lab104 A overlay only."""
from pathlib import Path
import hashlib, sys
root = Path(sys.argv[1]).resolve(strict=True)
src = Path(__file__).resolve().parent
base = root/'usr/libexec/banana/sm7750'
launcher = base/'beta3-owner-test-session.py'
if root == Path('/') or launcher.resolve(strict=True)!=launcher:
    raise ValueError('expected private staging root')
blob=launcher.read_bytes()
if hashlib.sha256(blob).hexdigest()!='48b2c2c09f6e86786a052fb800bfc353e3a0a8dd26509a51ddcb49d5ebf04d28':
    raise ValueError('expected Lab104 launcher')
anchor='        env["ALSA_CONFIG_PATH"]=str(muted)\n'
assert blob.decode().count(anchor)==1
text=blob.decode().replace(anchor,anchor+'''        try:
            import runpy
            runpy.run_path(str(pathlib.Path(__file__).with_name("audio111")/"report.py"))["record"](model)
        except Exception as error:
            print("SM7750 audio inventory unavailable:",type(error).__name__,file=sys.stderr)
''')
dest=base/'audio111'
dest.mkdir()
for path in (src/'report.py',src.parent/'playback-plan.py'):
    (dest/path.name).write_bytes(path.read_bytes())
    (dest/path.name).chmod(0o444)
tmp=launcher.with_suffix('.new111')
with tmp.open('x') as out:
    out.write(text)
tmp.chmod(launcher.stat().st_mode & 0o777)
tmp.replace(launcher)
