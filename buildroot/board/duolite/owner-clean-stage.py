#!/usr/bin/env python3
"""Strip exact approved firmware only from isolated clean staging; audit final copy."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import posixpath
import re
import stat
import sys

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]
POLICY=REPO/"tools/duolite/owner-alpha6-firmware-policy.json"
PRIVATE_FLAG="BR2_BANANA_DUOLITE_OWNER_CLEAN_ROOT=y"
SENTINEL=".banana-duolite-owner-clean-build-v1"
STAMP="duolite-owner-clean-root-only-v1\n"
MARKER="etc/banana/owner-root-incomplete"
MARKER_TEXT="duolite-owner-clean-root-not-bootable-v1\n"
ROOTS=("lib/firmware","usr/lib/firmware")
OFF=("BR2_PACKAGE_ROCKNIX_EXTRA_FIRMWARE","BR2_PACKAGE_QCOM_ADRENO_FIRMWARE",
     "BR2_PACKAGE_WIRELESS_REGDB","BR2_PACKAGE_LINUX_FIRMWARE",
     "BR2_PACKAGE_HOST_GENIMAGE","BR2_PACKAGE_HOST_DOSFSTOOLS","BR2_PACKAGE_HOST_MTOOLS")

def reject(message): raise ValueError(message)

def canonical_dir(path):
    path=Path(path)
    if not path.is_absolute() or path==Path("/") or path.resolve(strict=True)!=path or not path.is_dir():
        reject("expected canonical private Buildroot staging directory")
    return path

def confined(root,relative,directory=False):
    p=root
    for part in PurePosixPath(relative).parts:
        if part in ("",".","..","/"):reject("bad policy path")
        p=p/part
        if p.exists() or p.is_symlink():
            if p.is_symlink():reject("symlink in firmware directory: "+relative)
            if p!=root/relative or directory:
                if not p.is_dir():reject("non-directory firmware ancestor: "+relative)
        else:
            if not directory:
                if p!=root/relative:reject("missing directory ancestor: "+relative)
                return p
            p.mkdir(mode=0o755)
    return p

def verify_context(root,base,config,phase):
    root=canonical_dir(root);base=canonical_dir(base)
    cfg=Path(config)
    if cfg!=base/".config" or cfg.is_symlink() or not cfg.is_file():
        reject("owner-clean resolved build config is not in the marked output directory")
    marker=base/SENTINEL
    if marker.is_symlink() or not marker.is_file() or marker.read_text()!=STAMP:
        reject("owner-clean requires a newly allocated output directory")
    text=set(cfg.read_text().splitlines())
    if "BR2_ROOTFS_MERGED_USR=y" in text or "BR2_PER_PACKAGE_DIRECTORIES=y" in text:
        reject("unqualified owner-clean staging layout")
    required={PRIVATE_FLAG,"BR2_TARGET_ROOTFS_SQUASHFS=y","BR2_TARGET_ROOTFS_SQUASHFS4_LZ4=y",
        'BR2_ROOTFS_POST_FAKEROOT_SCRIPT="$(BR2_EXTERNAL_BANANA_PATH)/board/duolite/owner-clean-pre-compression.sh"',
        'BR2_ROOTFS_POST_IMAGE_SCRIPT="$(BR2_EXTERNAL_BANANA_PATH)/board/duolite/post-image.sh"'}
    if required-text or any(s+"=y" in text for s in OFF):
        reject("owner-clean profile has firmware or factory-image packages")
    if any(s.startswith("BR2_PACKAGE_LINUX_FIRMWARE") and s.endswith("=y") for s in text):
        reject("owner-clean profile selects Linux firmware")
    expected=base/"target" if phase in ("preflight","prepare") else base/"build/buildroot-fs/squashfs/target"
    if root!=expected:reject("not the selected clean staging tree")
    return root

def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""): h.update(block)
    return h.hexdigest()

def load_policy():
    data=json.loads(POLICY.read_text())
    records={entry["path"]:entry for entry in data["firmware"]}
    if len(records)!=17 or len(records)!=len(data["firmware"]):reject("unexpected exact alpha6 firmware policy")
    for path,e in records.items():
        if (not re.fullmatch(r"lib/firmware/[A-Za-z0-9._+-]+(?:/[A-Za-z0-9._+-]+)*",path)
                or any(x in (".","..") for x in path.split("/")) or
                e["uid"]!=0 or e["gid"]!=0 or e["mode"]!="644" or not re.fullmatch(r"[0-9a-f]{64}",e["sha256"])):
            reject("invalid exact firmware file policy")
    return records

def in_firmware(path):
    path=path.casefold().lstrip("/")
    return any(path==prefix or path.startswith(prefix+"/") for prefix in ROOTS)

def inventory(root,records,allow_present):
    found=[]
    size_hashes={}
    for entry in records.values():
        size_hashes.setdefault(entry["bytes"],set()).add(entry["sha256"])
    # No links in firmware directories or their lib/usr/lib ancestors.
    for rel in ("lib","usr","usr/lib",*ROOTS):
        p=root/rel
        if p.is_symlink() or (p.exists() and not p.is_dir()):reject("unsafe firmware root/alias: "+rel)
    # Never follow symlinks; detect names and complete hashes even outside firmware.
    def walk_error(exc): raise exc
    for current,dirs,files in os.walk(root,followlinks=False,onerror=walk_error):
        for name in dirs+files:
            p=Path(current)/name;relative=p.relative_to(root).as_posix()
            mode=p.lstat().st_mode
            if stat.S_ISDIR(mode):continue
            if stat.S_ISLNK(mode):
                target=os.readlink(p)
                lexical=posixpath.normpath(posixpath.join("/"+str(PurePosixPath(relative).parent),target))
                if in_firmware(relative) or in_firmware(lexical):
                    reject("firmware symlink or alias: "+relative)
                continue
            if in_firmware(relative):
                if relative not in records or not stat.S_ISREG(mode):
                    reject("unknown/non-regular firmware payload: "+relative)
                if not allow_present:reject("firmware payload remains before compression: "+relative)
                e=records[relative];info=p.lstat()
                if info.st_nlink!=1 or stat.S_IMODE(mode)!=0o644 or info.st_size!=e["bytes"] or digest(p)!=e["sha256"]:
                    reject("unexpected firmware metadata/hash: "+relative)
                found.append(p)
            elif stat.S_ISREG(mode) and p.stat().st_size in size_hashes:
                if digest(p) in size_hashes[p.stat().st_size]:
                    reject("firmware bytes also found outside approved paths: "+relative)
    return found

def prepare(root,records):
    # Validate every candidate and all aliases before removing a single file.
    found=inventory(root,records,True)
    marker=confined(root,MARKER)
    if marker.exists() and not marker.is_file():reject("unsafe owner-clean marker")
    if os.path.lexists(root/"etc/banana/update-enabled"):reject("OTA marker forbidden")
    for path in found:path.unlink()
    for name in records:
        for parent in reversed(PurePosixPath(name).parents):
            if str(parent)!=".":confined(root,str(parent),True)
    marker.write_text(MARKER_TEXT)
    marker.chmod(0o644)
    audit(root,records,final=False)
    print("Owner-clean staging: removed "+str(len(found))+" exact approved stale firmware files; remaining firmware directories only")

def audit(root,records,final=False):
    inventory(root,records,False)
    marker=root/MARKER
    if marker.is_symlink() or not marker.is_file() or marker.read_text()!=MARKER_TEXT:
        reject("owner-clean non-bootable marker missing")
    if os.path.lexists(root/"etc/banana/update-enabled"):reject("OTA marker forbidden")
    for name in records:
        for parent in PurePosixPath(name).parents:
            if str(parent)==".":continue
            p=root/str(parent);s=p.lstat()
            if not stat.S_ISDIR(s.st_mode) or stat.S_IMODE(s.st_mode)&0o022:
                reject("unsafe firmware directory skeleton")
            if final and (s.st_uid!=0 or s.st_gid!=0):
                reject("final firmware directory not root-owned")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("phase",choices=("preflight","prepare","audit"))
    p.add_argument("root",type=Path);p.add_argument("base",type=Path);p.add_argument("config",type=Path)
    args=p.parse_args()
    try:
        root=verify_context(args.root,args.base,args.config,args.phase)
        if args.phase=="prepare":prepare(root,load_policy())
        elif args.phase=="audit":audit(root,load_policy(),final=True)
        # Preflight is read-only and occurs before inherited post-build mutations.
    except (OSError,ValueError) as error:sys.exit(str(error))

if __name__=="__main__":main()
