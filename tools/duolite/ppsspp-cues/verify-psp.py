"""Run only the component verifiers from trusted staged launchers, never the games."""
from pathlib import Path
import runpy,sys
root=Path(sys.argv[1]).resolve(strict=True)
lib=root/'usr/lib/banana/owner-gpu-test'
tools=root/'usr/libexec/banana'
sys.path.insert(0,str(tools))
import re
engine=(lib/"ppsspp/PPSSPPSDL").read_bytes()
names=set(re.findall(rb"\x00(sfx_[a-z_]+\.wav)(?=\x00)",engine))
if len(names)!=7 or any(not (lib/"ppsspp/assets"/name.decode()).is_file() for name in names):
    raise ValueError("expected all seven compiled menu sound assets")
psp=runpy.run_path(str(tools/'run-owner-ppsspp'))['verify_components']
psp(lib)
ps2=runpy.run_path(str(tools/'run-owner-armsx2'))['verify']
ps2.__globals__.update(R=lib,ARM=lib/'armsx2')
ps2()
print('PASS both launcher component verifiers')
