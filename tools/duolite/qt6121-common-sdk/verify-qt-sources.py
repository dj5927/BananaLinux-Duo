#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Verify selected official Qt tarball + package-recorded license bytes; not a full release audit."""
import argparse
import hashlib
import json
from pathlib import Path,PurePosixPath
import re
import tarfile

QT = {
    "base":"cd837bb9fd631e20439a04eaa0c2f252f19ad92fdf5adf10229d0fbc2fab2d53",
    "multimedia":"5a125bc2bede8c6512296e0f3204a9922741fd144fcae7d4a66b3c007bb125e3",
    "shadertools":"f8c5b9c91eca0927198918c537d1b4d515f96dc9a3b178a88a1ff1d2f85c7877",
    "tools":"0d3d1a7eba32d1477f36211fb527c2c75f60cb10f3ddc41fdb804fd94147b640",
}
def sha(path):
    if path.is_symlink() or not path.is_file(): raise ValueError("not a regular source: "+str(path))
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def verify(br,dl):
    result={}
    for module,expected in QT.items():
        name=f"qt{module}-everywhere-src-6.12.1.tar.xz"
        prefix=name.removesuffix(".tar.xz")
        archive=dl/f"qt6{module}"/name
        if not archive.parent.resolve(strict=True).is_relative_to(dl.resolve(strict=True)):
            raise ValueError("Qt archive escaped dedicated download root")
        if sha(archive)!=expected:
            raise ValueError("Qt source hash mismatch: "+name)
        values={}
        p=br/"package/qt6"/f"qt6{module}"/f"qt6{module}.hash"
        for line in p.read_text().splitlines():
            s=line.strip()
            if not s or s.startswith("#"):continue
            parts=s.split(None,2)
            if len(parts)!=3 or parts[0]!="sha256" or not re.fullmatch("[0-9a-f]{64}",parts[1]):
                raise ValueError("unexpected hash row "+str(p))
            rel=parts[2]
            if rel in values:raise ValueError("duplicate hash row "+rel)
            values[rel]=parts[1]
        if values.pop(name,None)!=expected or not values:
            raise ValueError("selected Qt package recipe hash mismatch")
        licenses={}
        with tarfile.open(archive,"r:xz") as tar:
            members={}
            for m in tar:
                rel=PurePosixPath(m.name)
                if len(rel.parts)>1 and rel.parts[0]==prefix:
                    key=str(PurePosixPath(*rel.parts[1:]))
                    if key in values:
                        if key in members or not m.isfile() or not 0<m.size<=2**20:
                            raise ValueError("unsafe/duplicate license archive entry "+key)
                        f=tar.extractfile(m)
                        members[key]=hashlib.sha256(f.read()).hexdigest()
            if members!=values:
                raise ValueError("license file hash mismatch "+module)
            licenses=members
        result[module]={"archive":name,"sha256":expected,"checked_package_license_files":licenses}
    return {"schema":1,"selected_sources":result,"distribution_qualified":False,
        "notice":"Exact source and recipe license bytes only. Full corresponding source and dependency notices required before distribution."}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("buildroot",type=Path)
    p.add_argument("download",type=Path)
    p.add_argument("receipt",type=Path)
    a=p.parse_args()
    try:
        a.receipt.write_text(json.dumps(verify(a.buildroot,a.download),indent=2,sort_keys=True)+"\n")
    except (OSError,ValueError,tarfile.TarError) as err:p.exit(1,str(err)+"\n")
    print("Qt 6.12.1 four official sources and package license-file hashes verified")
