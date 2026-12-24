#!/usr/bin/env python3
"""Package gate fixture only, never run a real game or install this stub."""
import argparse
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("qualify",HERE/"qualify-ps1-cores.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("--cc",type=Path,required=True)
p.add_argument("--pcsx",type=Path,required=True)
p.add_argument("--notices",type=Path,required=True,help="exact public notice copies in contract order")
a=p.parse_args()
with tempfile.TemporaryDirectory(prefix="ps1-package-fixture-") as temp:
    d=Path(temp)
    for path in ("etc/banana","usr/lib/libretro","usr/share/licenses/swanstation","usr/lib"):
        (d/path).mkdir(parents=True,exist_ok=True)
    (d/"etc/banana/systems.conf").write_text("[psx]\nrun = /usr/libexec/banana/run-ps1 %ROM%\n")
    marker=d/m.MARKER
    marker.write_text("stale")
    assert m.stage(d) is False and not marker.exists()
    shutil.copyfile(a.pcsx,d/m.PCSX)
    shutil.copyfile(a.pcsx,d/m.SWAN)
    for i,row in enumerate(m.CONTRACT["files"]):
        shutil.copyfile(a.notices/str(i),d/"usr/share/licenses/swanstation"/row["target"])
    libs={"libc.so.6","libm.so.6","ld-linux-aarch64.so.1"}
    for name in libs:
        f=Path(subprocess.check_output([a.cc,"-print-file-name="+name],text=True).strip())
        shutil.copyfile(f,d/"usr/lib"/name)
    try:m.stage(d)
    except ValueError as e:assert "wrong SwanStation compiled identity" in str(e),e
    else:raise AssertionError("renamed PCSX incorrectly admitted")
    stub=d/"stub.c"
    stub.write_text('#include <stdlib.h>\n#include <stdio.h>\n'
                    'const char* probe1="SwanStation"; const char* probe2="1.0.0 631f0fb"; const char* probe3="Banana Lite software-only renderer";\n'+
                    '\n'.join('void '+symbol+'(void){ puts(probe1); puts(probe2); puts(probe3); }' for symbol in m.EXPORTS))
    subprocess.run([a.cc,"-shared","-fPIC",stub,"-o",d/m.SWAN],check=True)
    assert m.stage(d) is True and marker.read_text()==m.EXPECTED
    note=d/"usr/share/licenses/swanstation/LICENSE"
    good=note.read_bytes()
    note.write_bytes(b"wrong")
    try:m.stage(d)
    except ValueError:assert not marker.exists()
    else:raise AssertionError("corrupt license admitted")
    note.write_bytes(good)
    (d/"etc/banana/systems.conf").write_text("[gba]\n")
    try:m.stage(d)
    except ValueError:assert not marker.exists()
    else:raise AssertionError("Swan admitted without qualified PS1 shelf")
    print("PASS package gate: absent, real renamed PCSX, fixture-only ARM ELF, corrupt notice, absent registry; NO actual Swan build qualified")
