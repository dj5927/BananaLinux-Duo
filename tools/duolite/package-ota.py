#!/usr/bin/env python3
"""Seal a new-family update from qualified Duo image files, not host extraction."""
import argparse
import hashlib
from importlib.machinery import SourceFileLoader
from importlib.util import spec_from_loader, module_from_spec
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile

ROOT=Path(__file__).resolve().parents[2]
spec=spec_from_loader("duo_ota_preflight", SourceFileLoader("duo_ota_preflight", str(ROOT/"system/rootfs/usr/libexec/banana/duolite-ota-preflight")))
preflight=module_from_spec(spec); spec.loader.exec_module(preflight)
DTB=preflight.DTB

def digest(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()

def package(images,out,unsquashfs,qualification_only=False):
    if not qualification_only:
        raise ValueError("public Duo OTA sealing disabled: firmware redistribution and physical A/B qualification not approved; use --qualification-only for private testing")
    ver=(ROOT/"buildroot/board/duolite/RELEASE").read_text().strip()
    if not re.fullmatch(preflight.VERSION,ver):raise ValueError("not a Duo alpha/beta version")
    root=images/"rootfs.squashfs";kernel=images/"Image";dtb=images/DTB
    for file in (root,kernel,dtb):
        if not file.is_file() or file.is_symlink():raise ValueError("missing image file: "+file.name)
    for name,value in (("board",b"duolite\n"),("update-family",preflight.FAMILY),("release",(ver+"\n").encode())):
        observed=subprocess.run([str(unsquashfs),"-cat",str(root),"etc/banana/"+name],check=True,capture_output=True,timeout=30).stdout
        if observed!=value:raise ValueError("wrong root marker "+name)
    for marker in ("owner-root-incomplete","owner-local-test-only","private-ota-enabled","private-ota-identity.json","private-ota-public.pem"):
        path="etc/banana/"+marker
        contents=subprocess.run([str(unsquashfs),"-cat",str(root),path],check=False,capture_output=True,timeout=30)
        listing=subprocess.run([str(unsquashfs),"-ls",str(root),path],check=False,capture_output=True,timeout=30)
        if contents.returncode==0 or ("squashfs-root/"+path).encode() in listing.stdout.splitlines():
            raise ValueError("owner-clean incomplete root cannot be sealed as OTA" if marker=="owner-root-incomplete" else "owner-local test root/private identity cannot be sealed as public OTA")
    enabled=subprocess.run([str(unsquashfs),"-cat",str(root),"etc/banana/update-enabled"],check=False,capture_output=True,timeout=30)
    if enabled.returncode == 0:
        raise ValueError("unexpected OTA activation marker on private qualification root")
    out.mkdir(parents=True,exist_ok=True)
    stem="banana-duolite-rgds-"+ver+".update"
    output=out/(stem+".tar")
    sums=out/"SHA256SUMS-duolite-rgds.txt"
    notice=out/"QUALIFICATION-ONLY.txt"
    if output.exists() or sums.exists() or notice.exists():raise ValueError("refusing to overwrite sealed files")
    with tempfile.TemporaryDirectory(prefix=".duolite-ota-",dir=out) as tmp:
        tmp=Path(tmp)
        (tmp/"board").write_bytes(preflight.FAMILY)
        (tmp/"family").write_bytes(preflight.FAMILY)
        (tmp/"VERSION").write_text(ver+"\n")
        assets={"Image":kernel,DTB:dtb,"rootfs.squashfs":root,"VERSION":tmp/"VERSION","board":tmp/"board","family":tmp/"family"}
        (tmp/"sha256sums").write_text("".join(digest(path)+"  "+name+"\n" for name,path in sorted(assets.items())))
        assets["sha256sums"]=tmp/"sha256sums"
        candidate=tmp/(stem+".tar")
        with tarfile.open(candidate,"w",format=tarfile.USTAR_FORMAT) as t:
            for name,file in sorted(assets.items()):
                info=tarfile.TarInfo(stem+"/"+name)
                info.size=file.stat().st_size;info.mode=0o644;info.uid=info.gid=0;info.mtime=0
                with file.open("rb") as f:t.addfile(info,f)
        if preflight.verify(candidate)!=ver:raise ValueError("packager self-check failed")
        checksum=digest(candidate)
        candidate.rename(output)
        (tmp/"SHA256SUMS-duolite-rgds.txt").write_text(checksum+"  "+output.name+"\n")
        (tmp/"SHA256SUMS-duolite-rgds.txt").rename(sums)
    notice.write_text("PRIVATE OWNER QUALIFICATION ONLY. Public redistribution and A/B physical qualification not approved. Do not publish.\n")
    print("QUALIFICATION ONLY; not approved for release")
    print(output)
    return output

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--images",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--unsquashfs",default="unsquashfs")
    p.add_argument("--qualification-only",action="store_true")
    args=p.parse_args()
    package(args.images,args.out,args.unsquashfs,args.qualification_only)
