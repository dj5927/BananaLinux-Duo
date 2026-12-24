#!/usr/bin/env python3
"""Qualify a locally built clean component; no release, image or OTA packaging."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tempfile

HERE=Path(__file__).resolve().parent

def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

R=module("reconstruction",HERE/"reconstruct-owner-root.py")
C=module("clean_config",HERE/"prepare-owner-clean-config.py")

def qualify(build_dir,out,unsquash,pseudo_limit):
    build_dir=Path(build_dir).absolute();out=Path(out).absolute()
    R.require(build_dir.resolve(strict=True)==build_dir and build_dir.is_dir(),"expected canonical isolated build")
    sentinel=R.regular(build_dir/C.SENTINEL)
    R.require(sentinel.read_text()==C.STAMP,"missing isolated clean-build marker")
    cfg=R.regular(build_dir/".config")
    C.verify(cfg.read_text(),C.PRIVATE.read_text())
    # Current pinned Buildroot config uses linux-custom. Check its actual
    # resolved kernel configuration too, not just the requested fragment.
    kernel_cfg=R.regular(build_dir/"build/linux-custom/.config")
    R.require('CONFIG_EXTRA_FIRMWARE=""' in kernel_cfg.read_text().splitlines(),
              "kernel built-in extra firmware is not explicitly empty")
    root=R.regular(build_dir/"images/rootfs.squashfs")
    R.require(R.integer(pseudo_limit,4096,R.MAX_PSEUDO),"invalid pseudo budget")
    R.require(out.parent.resolve(strict=True)==out.parent and not out.exists() and not out.is_symlink(),"expected new private qualification directory")
    R.require(shutil.disk_usage(out.parent).free>=pseudo_limit+32*1024**2,"insufficient qualification workspace")
    R.tool_version(unsquash,"unsquashfs");R.image_info(root)
    original=R.digest(root)
    policy=json.loads((HERE/"owner-alpha6-firmware-policy.json").read_text())
    with tempfile.TemporaryDirectory(prefix=".clean-qualification-",dir=out.parent) as tmp:
        tmp=Path(tmp)
        R.export_pseudo(unsquash,root,tmp/"clean.pf",pseudo_limit)
        pseudo=R.Pseudo(tmp/"clean.pf")
        requirements,_=R.verify_clean(pseudo,policy)
        marker="etc/banana/owner-root-incomplete"
        R.require(pseudo.read(marker)==b"duolite-owner-clean-root-not-bootable-v1\n" and
                  pseudo.entries[marker][2:5]==(0o644,0,0),"owner-clean incomplete marker missing/wrong")
        R.require(R.digest(root)==original,"clean input changed during audit")
        manifest={"format":R.FORMAT,"family":R.FAMILY,"version":R.VERSION,"clean_sha256":original,
                  "clean_bytes":root.stat().st_size,"clean_pseudo_limit":pseudo_limit,"root_limit":R.MAX_SLOT,
                  "owner_sha256":policy["owner_sha256"],"owner_bytes":policy["owner_bytes"]}
        staged=tmp/"proof";staged.mkdir(mode=0o700)
        mp=staged/"manifest.json";mp.write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
        proof={"format":"duolite-owner-clean-component-qualification-v1","clean_sha256":original,
               "manifest_sha256":R.digest(mp),"pseudo_bytes":(tmp/"clean.pf").stat().st_size,
               "checked_inodes":len(pseudo.entries),"excluded_firmware_paths":len(requirements),
               "no_firmware_files_or_aliases":True,"ota_enabled":False,"physical_boot_verified":False,
               "public_distribution_approved":False}
        (staged/"receipt.json").write_text(json.dumps(proof,indent=2,sort_keys=True)+"\n")
        (staged/"QUALIFICATION-ONLY.txt").write_text("Incomplete root. No physical boot or distribution approval. No OTA. Manifest digest needs independent review.\n")
        staged.rename(out)
    return proof

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--build-dir",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--unsquashfs",type=Path,required=True)
    p.add_argument("--pseudo-limit",type=int,required=True)
    args=p.parse_args()
    try:
        print(json.dumps(qualify(args.build_dir,args.out,args.unsquashfs,args.pseudo_limit),indent=2))
    except (OSError,ValueError) as exc:sys.exit(str(exc))
