"""Check trusted extracted Lite image using QEMU, without starting a game."""
import os
from pathlib import Path
import re
import subprocess as sp
import sys

base = Path(sys.argv[1]).resolve(strict=True)
r = base / "usr/lib/banana/duolite-mkxp"
loader = base / "lib/ld-linux-aarch64.so.1"
count = 0
for folder in [r / "mkxp", *(r / "mkxp/runtimes" / ("ruby" + v) for v in ("18","19","31"))]:
    if not os.access(folder / "mkxp-z", os.X_OK):
        raise SystemExit(f"missing launcher {folder}")
for p in sorted(r.rglob("*")):
    if p.is_symlink():
        if not p.resolve(strict=True).is_relative_to(r):
            raise SystemExit(f"external link {p}")
        continue
    if not p.is_file():
        continue
    with p.open("rb") as f:
        if f.read(4) != b"\x7fELF":
            continue
    info = sp.check_output(["readelf", "-hd", p], text=True)
    if "AArch64" not in info or re.search(r"\((?:RUNPATH|RPATH)\)", info):
        raise SystemExit(f"unexpected ABI or library path {p}")
    folder = next((d for d in p.parents if d.parent.name == "runtimes"), r/"mkxp")
    libs = ":".join(map(str, [folder/"lib", r/"mkxp/lib", r/"common/lib", base/"usr/lib", base/"lib"]))
    out = sp.check_output(["qemu-aarch64", "-cpu", "cortex-a53", "-L", base,
                           loader, "--inhibit-cache", "--library-path", libs, "--list", p],
                          text=True, timeout=10, env={"PATH": os.environ["PATH"], "LC_ALL":"C"})
    for path in re.findall(r"=> (.*?) \(0x", out):
        if not Path(path).resolve(strict=True).is_relative_to(base):
            raise SystemExit(f"external dependency {path}")
    count += 1
if count != 333:
    raise SystemExit(f"unexpected ELF count {count}")
print("PASS", count, "AArch64 loader dependency lists")
