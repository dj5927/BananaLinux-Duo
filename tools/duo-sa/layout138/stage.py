from pathlib import Path
import hashlib
import sys

root, out = map(Path,sys.argv[1:])
targets = {
    "run-owner-ppsspp": ("e6f676839218931038e6739fd6a14d00ee0af4648c02608e9c6932f85ea3c6eb", "                child=subprocess.Popen", "env"),
    "run-owner-armsx2": ("c398b8705a188d6f000b842af84a98332a16789e64f8dfc2c75b52d3cf490e4c", "            ee.update(profile)", "ee"),
}
db = root / "usr/share/banana/portmaster"
for suffix, digest in [("", "79976f63cc19d1c5400bbef926812c7198a1d583e2624af09025e60e5cc4cb59"),
                       ("-xbox", "1145a477d8eff97b65ab101586605fb42d4e191bc4931a2aa2a44ee5b6467ad0")]:
    if hashlib.sha256((db/f"gamecontrollerdb-duolite{suffix}.txt").read_bytes()).hexdigest()!=digest:
        raise ValueError("unexpected gamepad mapping")
out.mkdir()
for name, (digest, anchor, var) in targets.items():
    original = root/"usr/libexec/banana"/name
    if hashlib.sha256(original.read_bytes()).hexdigest()!=digest:
        raise ValueError(name)
    code = original.read_text()
    if code.count(anchor)!=1:
        raise ValueError(anchor)
    indent = anchor[:len(anchor)-len(anchor.lstrip())]
    code = code.replace(anchor,indent+"import face138\n"+indent+f'face138.configure({var},DATA/"banana/settings.conf")\n'+anchor)
    compile(code,name,"exec")
    (out/name).write_text(code)
    (out/name).chmod(0o755)
(out/"face138.py").write_bytes(Path(__file__).with_name("face138.py").read_bytes())
