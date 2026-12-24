#!/usr/bin/env python3
"""Generate a fresh owner-clean Buildroot output profile; no Buildroot run."""
import argparse
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
PRIVATE=ROOT/"buildroot/configs/banana_duolite_defconfig"
FLAG="BR2_BANANA_DUOLITE_OWNER_CLEAN_ROOT"
SENTINEL=".banana-duolite-owner-clean-build-v1"
STAMP="duolite-owner-clean-root-only-v1\n"
DISABLED=("BR2_PACKAGE_ROCKNIX_EXTRA_FIRMWARE","BR2_PACKAGE_QCOM_ADRENO_FIRMWARE",
          "BR2_PACKAGE_WIRELESS_REGDB","BR2_PACKAGE_LINUX_FIRMWARE",
          "BR2_PACKAGE_HOST_GENIMAGE","BR2_PACKAGE_HOST_DOSFSTOOLS","BR2_PACKAGE_HOST_MTOOLS")
FAKEROOT='BR2_ROOTFS_POST_FAKEROOT_SCRIPT="$(BR2_EXTERNAL_BANANA_PATH)/board/duolite/owner-clean-pre-compression.sh"'
POSTIMAGE='BR2_ROOTFS_POST_IMAGE_SCRIPT="$(BR2_EXTERNAL_BANANA_PATH)/board/duolite/post-image.sh"'

def symbol(line):
    if line.startswith("# BR2_") and line.endswith(" is not set"):
        return line[2:].split()[0]
    if line.startswith("BR2_") and "=" in line:
        return line.split("=",1)[0]
    return None

def requested(text):
    lines=text.splitlines()
    if POSTIMAGE not in lines or "BR2_BANANA_DUOLITE=y" not in lines:
        raise ValueError("wrong private board defconfig")
    if any(line.startswith("BR2_ROOTFS_POST_FAKEROOT_SCRIPT=") and line!='BR2_ROOTFS_POST_FAKEROOT_SCRIPT=""' for line in lines):
        raise ValueError("review existing fakeroot hooks before adding final firmware audit")
    replace={FLAG,*DISABLED,"BR2_ROOTFS_POST_FAKEROOT_SCRIPT"}
    lines=[line for line in lines if symbol(line) not in replace]
    return "\n".join(lines+["", "# Owner-clean root-only profile generated from the otherwise identical private defconfig.",
        FLAG+"=y",FAKEROOT,*("# "+key+" is not set" for key in DISABLED)])+"\n"

def verify(config, private_text):
    actual=set(config.splitlines())
    expected=requested(private_text)
    for line in expected.splitlines():
        if symbol(line) and line not in actual:
            # Some unset dependency-gated symbols disappear entirely in resolved Kconfig.
            if line.startswith("# ") and line.endswith(" is not set") and symbol(line) in DISABLED:
                if symbol(line)+"=y" not in actual:continue
            raise ValueError("dropped owner-clean defconfig setting: "+line)
    if any(key+"=y" in actual for key in DISABLED):
        raise ValueError("firmware or factory-image package selected")
    # Reject other firmware options selected by a new dependency.
    for line in actual:
        if line.startswith("BR2_PACKAGE_LINUX_FIRMWARE") and line.endswith("=y"):
            raise ValueError("unexpected Linux firmware enabled")
    if FLAG+"=y" not in actual or FAKEROOT not in actual or POSTIMAGE not in actual:
        raise ValueError("clean-root post-build/fakeroot guards not resolved")
    if "BR2_ROOTFS_MERGED_USR=y" in actual:
        raise ValueError("unexpected merged-/usr firmware alias")
    return True

def generate(out, private_text):
    out=Path(out).absolute()
    if out.exists() or out.is_symlink() or out.parent.resolve(strict=True)!=out.parent:
        raise ValueError("owner-clean build output must be new, canonical private directory")
    text=requested(private_text)
    out.mkdir(mode=0o700)
    (out/SENTINEL).write_text(STAMP)
    (out/"owner-clean.defconfig").write_text(text)
    return out/"owner-clean.defconfig"

if __name__=="__main__":
    p=argparse.ArgumentParser()
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--out",type=Path);mode.add_argument("--verify",type=Path)
    args=p.parse_args()
    try:
        if args.out: print(generate(args.out,PRIVATE.read_text()))
        else:
            verify(args.verify.read_text(),PRIVATE.read_text())
            print("Owner-clean resolved Buildroot profile: no firmware/factory-image packages")
    except (OSError,ValueError) as exc: sys.exit(str(exc))
