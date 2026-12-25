#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Seal and sign one independently reviewed private owner local test update.

Never creates a real enable marker, keypair, image, or release. The private
signing key is owner-provisioned offline only when the fresh image is ready.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tarfile
import tempfile
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec,spec_from_loader


ROOT=Path(__file__).resolve().parents[2]
spec=spec_from_loader("private_ota_policy",SourceFileLoader("private_ota_policy",str(ROOT/"system/rootfs/usr/libexec/banana/duolite-private-ota-policy")))
policy=module_from_spec(spec);spec.loader.exec_module(policy)
need=policy.need
REVIEW_SCHEMA="duolite-private-owner-test-ota-input-review-v1"


def measured(p):
    need(p.is_file() and not p.is_symlink() and p.resolve()==p.absolute(),"unsafe artifact path")
    with p.open("rb") as f:h=hashlib.file_digest(f,"sha256").hexdigest()
    return {"bytes":p.stat().st_size,"sha256":h}


def root_file(tool,root,rel):
    return subprocess.check_output([tool,"-cat",root,rel],timeout=60,stderr=subprocess.DEVNULL)


def root_mode(tool,root,rel,mode):
    text=subprocess.check_output([tool,"-lln",root,rel],text=True,timeout=60)
    rows=[l.split() for l in text.splitlines() if l.endswith("squashfs-root/"+rel)]
    need(len(rows)==1 and rows[0][:2]==[mode,"0/0"],"wrong immutable target mode/owner: "+rel)


def absent(tool,root,rel):
    got=subprocess.run([tool,"-ls",root,rel],timeout=60,capture_output=True,check=False)
    need(("squashfs-root/"+rel).encode() not in got.stdout.splitlines(),"unexpected root marker: "+rel)
    got=subprocess.run([tool,"-cat",root,rel],timeout=60,capture_output=True,check=False)
    need(got.returncode!=0,"unexpected root marker: "+rel)


def prepare_review(a):
    current_data=policy.regular_bytes(a.current_identity,16384)
    current=policy.immutable_identity(current_data)
    root=a.images/"rootfs.squashfs";kernel=a.images/"Image";dtb=a.images/policy.ota.DTB
    files={"rootfs.squashfs":root,"Image":kernel,policy.ota.DTB:dtb}
    actual={k:measured(v) for k,v in files.items()}
    need(actual["rootfs.squashfs"]["bytes"]<=policy.ota.MAX_ROOT,"private root exceeds 1 GiB slot")
    identity_data=root_file(a.unsquashfs,root,"etc/banana/private-ota-identity.json")
    target=policy.immutable_identity(identity_data)
    need(all(current[k]==target[k] for k in ("owner_id","key_sha256","mode","family","board","layout")) and
         policy.ota.version_key(target["release"])>policy.ota.version_key(current["release"]),"wrong private update destination")
    pub=policy.regular_bytes(a.public_key,4096)
    for name,expected in (("board",b"duolite\n"),("update-family",policy.ota.FAMILY),("release",(target["release"]+"\n").encode()),
            ("owner-local-test-only",policy.OWNER_MARKER),("private-ota-enabled",policy.MARKER),("private-ota-public.pem",pub)):
        need(root_file(a.unsquashfs,root,"etc/banana/"+name)==expected,"target root private identity mismatch: "+name)
    for name in ("owner-root-incomplete","update-enabled"):
        absent(a.unsquashfs,root,"etc/banana/"+name)
    for name in ("private-ota-enabled","private-ota-identity.json","private-ota-public.pem"):
        root_mode(a.unsquashfs,root,"etc/banana/"+name,"-r--r--r--")
    root_mode(a.unsquashfs,root,"etc/banana/owner-local-test-only","-rw-r--r--")
    for name in ("duolite-private-ota-policy","update-duolite-rgds"):
        rel="usr/libexec/banana/"+name
        need(policy.sha(root_file(a.unsquashfs,root,rel))==measured(ROOT/"system/rootfs"/rel)["sha256"],"target lacks exact reviewed private updater source")
    openssl=root_file(a.unsquashfs,root,"usr/bin/openssl")
    need(len(openssl)>20 and openssl[:6]==b"\x7fELF\x02\x01" and int.from_bytes(openssl[18:20],"little")==183,"target lacks actual ARM64 signature verifier CLI")
    need(measured(a.source_receipt)["sha256"]==target["source_receipt_sha256"] and
         measured(a.owner_firmware_receipt)["sha256"]==target["owner_firmware_receipt_sha256"],"actual source or local reconstruction receipt mismatch")
    policy.dtb_compatible(dtb.read_bytes())
    with kernel.open("rb") as f: need(f.read(64)[56:60]==b"ARM\x64","wrong ARM64 kernel")
    raw=policy.regular_bytes(a.review_receipt,16384)
    need(policy.SHA.fullmatch(a.review_sha256) and policy.sha(raw)==a.review_sha256,"independently reviewed input receipt SHA required")
    review=policy.parse(raw)
    expected={"schema":REVIEW_SCHEMA,"mode":policy.MODE,"board":policy.BOARD,"family":policy.FAMILY,
              "owner_id":target["owner_id"],"from_identity_sha256":policy.sha(current_data),"target_identity_sha256":policy.sha(identity_data),
              "source_receipt_sha256":target["source_receipt_sha256"],"owner_firmware_receipt_sha256":target["owner_firmware_receipt_sha256"],
              "artifacts":actual,"public_distribution_approved":False}
    need(type(review.get("physical_ab_rollback_verified")) is bool and {k:v for k,v in review.items() if k!="physical_ab_rollback_verified"}==expected,
         "review does not bind exact actual private root/kernel/DTB and owner receipts")
    return current_data,target,pub,files,actual,review


def seal(a):
    need(a.ack_private_owner_test,"explicit private owner test only acknowledgement required")
    ident,target,pub,files,actual,review=prepare_review(a)
    st=a.private_key.lstat()
    need(stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and not a.private_key.is_symlink() and stat.S_IMODE(st.st_mode)==0o600 and a.private_key.resolve()==a.private_key.absolute(), "private key must be a canonical owner-only file")
    out=a.out.absolute()
    need(not out.exists() and not out.is_symlink() and out.parent.resolve()==out.parent and shutil.disk_usage(out.parent).free>sum(v["bytes"] for v in actual.values())+128*1024**2,"fresh private output and sufficient local disk required")
    out.mkdir(mode=0o700)
    stem="banana-duolite-rgds-"+target["release"]+".update"
    with tempfile.TemporaryDirectory(prefix=".private-owner-ota-",dir=out) as temp:
        work=Path(temp)
        # Verify the actual private key belongs to the immutable owner key.
        der=policy.ssl(["pkey","-in",str(a.private_key),"-pubout","-outform","DER"],out=True)
        need(der.startswith(policy.SPKI) and len(der)==len(policy.SPKI)+32 and policy.sha(der)==target["key_sha256"],"wrong owner private signing key")
        for name,body in (("board",policy.ota.FAMILY),("family",policy.ota.FAMILY),("VERSION",(target["release"]+"\n").encode("ascii"))):
            file=work/name;file.write_bytes(body);files[name]=file
        members={n:measured(p) for n,p in files.items()}
        need(all(members[k]==v for k,v in actual.items()),"actual reviewed root/kernel/DTB changed before signing")
        sums=work/"sha256sums";sums.write_text("".join(members[n]["sha256"]+"  "+n+"\n" for n in sorted(members))); files["sha256sums"]=sums
        archive=work/(stem+".tar")
        with tarfile.open(archive,"w",format=tarfile.USTAR_FORMAT) as t:
            for name,file in sorted(files.items()):
                item=tarfile.TarInfo(stem+"/"+name);item.size=file.stat().st_size;item.mode=0o644;item.uid=item.gid=0;item.mtime=0
                with file.open("rb") as f:t.addfile(item,f)
        manifest={"schema":policy.UPDATE_SCHEMA,"mode":policy.MODE,"from_identity_sha256":policy.sha(ident),"target_identity":target,
                  "archive":{"name":archive.name,**measured(archive)},"members":members}
        md=work/(archive.name+".owner-manifest.json");md.write_bytes(policy.canonical(manifest))
        sig=work/(archive.name+".owner-manifest.sig")
        policy.ssl(["pkeyutl","-sign","-inkey",str(a.private_key),"-rawin","-in",str(md),"-out",str(sig)])
        policy.verify(ident,pub,md.read_bytes(),sig.read_bytes(),archive,work_parent=work)
        for file in (archive,md,sig):file.rename(out/file.name)
    (out/"PRIVATE-OWNER-TEST-ONLY.txt").write_text("Contains owner-local reconstructed firmware. Never publish or upload. Signed for this exact owner, starting version, board and layout only. Physical A/B rollback tested: "+str(review["physical_ab_rollback_verified"])+". No public OTA or distribution approval.\n")
    print("Private owner-only signed test package, no public or physical authorization:",out/(stem+".tar"))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("images","out","current-identity","public-key","private-key","source-receipt","owner-firmware-receipt","review-receipt"):
        p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--review-sha256",required=True);p.add_argument("--unsquashfs",default="unsquashfs")
    p.add_argument("--ack-private-owner-test",action="store_true")
    try:seal(p.parse_args())
    except (OSError,ValueError,TypeError,KeyError,tarfile.TarError,subprocess.SubprocessError) as e:p.exit(1,"Private owner OTA refused: "+str(e)+"\n")
