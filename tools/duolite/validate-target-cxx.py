#!/usr/bin/env python3
"""Validate the witnessed Buildroot AArch64 C++ wrapper; no host fallback."""
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile

def require(ok,detail):
    if not ok:
        raise ValueError(detail)

def static_arm64(path):
    b=path.read_bytes()
    require(len(b)>=64 and b[:6]==b"\x7fELF\x02\x01"
            and struct.unpack_from("<HH",b,16) in ((2,183),(3,183)),
            "fixture compiler did not emit an AArch64 ELF")
    phoff=struct.unpack_from("<Q",b,32)[0]
    entsize,count=struct.unpack_from("<HH",b,54)
    require(entsize>=56 and count and phoff+entsize*count<=len(b)
            and all(struct.unpack_from("<I",b,phoff+i*entsize)[0]!=3 for i in range(count)),
            "fixture is not a static executable")
    return hashlib.sha256(b).hexdigest()

def validate(given,evidence):
    host=given.absolute()
    require(host.is_dir() and host.resolve(strict=True)==host,"noncanonical host directory")
    evidence=evidence.resolve(strict=True)
    require(evidence.is_dir() and not evidence.is_relative_to(host),"noncanonical evidence directory")
    # The Buildroot wrapper dispatches by argv[0], so execute its alias rather
    # than the resolved toolchain-wrapper filename. Reject an escaped symlink.
    cxx=host/"bin/aarch64-linux-g++"
    require(cxx.is_file() and cxx.stat().st_mode&0o111
            and cxx.resolve(strict=True).is_relative_to(host),"missing/escaped AArch64 compiler wrapper")
    def query(option):
        return subprocess.check_output([str(cxx),option],text=True,timeout=15).strip()
    machine=query("-dumpmachine")
    require(re.fullmatch(r"aarch64(?:-[A-Za-z0-9_.+]+)*-linux(?:-[A-Za-z0-9_.+]+)*",machine) is not None,
            "wrong compiler target: "+machine)
    raw=Path(query("-print-sysroot"))
    require(raw.is_absolute(),"nonabsolute sysroot")
    root=raw.resolve(strict=True)
    header=(root/"usr/include/stdio.h").resolve(strict=True)
    require(root.is_dir() and root.is_relative_to(host) and root!=host
            and header.is_file() and header.is_relative_to(root)
            and (root/"usr/lib").is_dir(),"invalid/foreign target sysroot")
    with tempfile.TemporaryDirectory(prefix="target-cxx-",dir=evidence) as t:
        probe=Path(t)/"probe"
        subprocess.run([str(cxx),"-static","-x","c++","-","-o",str(probe)],
                       input=b'#include <cstdio>\nint main(){std::puts("AArch64");return 0;}\n',
                       check=True,timeout=60)
        digest=static_arm64(probe)
    (evidence/"target-cxx.json").write_text(json.dumps({
        "compiler":str(cxx),"machine":machine,"sysroot":str(root),
        "static_arm64_probe_sha256":digest},indent=2)+"\n")
    print(cxx)
    print(root)

if __name__=="__main__":
    if len(sys.argv)!=3:
        raise SystemExit("usage: validate-target-cxx.py HOST EVIDENCE")
    validate(Path(sys.argv[1]),Path(sys.argv[2]))
