#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Private Beta3-to-Beta4 version-only offline updater smoke-test derivation.

No signing, private key access, device, SD image, public release or runtime
change. Ordinary Stage1/finalizer admission remains unchanged.
"""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from importlib.util import module_from_spec, spec_from_file_location

HERE = Path(__file__).resolve().parent
spec = spec_from_file_location("finalize", HERE / "finalize-private-ota-root.py")
F = module_from_spec(spec)
spec.loader.exec_module(F)
R, p = F.R, F.p
OLD, NEW = "0.8.0.41-beta3", "0.8.0.41-beta4"
REVIEW = "duolite-private-owner-maintenance-input-review-v1"
SOURCE = "duolite-private-owner-maintenance-source-v1"
RESULT = "duolite-private-owner-maintenance-packed-root-v1"
SCOPE = "version-only offline updater smoke test; no functional runtime changes"
IDENTITY = "etc/banana/private-ota-identity.json"
PUB = "etc/banana/private-ota-public.pem"
QT = "etc/banana/duolite-private-qt-widget-test"
OS = (b'NAME="BananaOS"\nID=bananaos\nID_LIKE=buildroot\n'
      b'VERSION="0.8.0.41-beta3"\nHW_DEVICE="Retroid Pocket Duo Lite"\n'
      b'PRETTY_NAME="BananaOS Duo Lite RGDS-based qualification"\n')
VERSION_FILES = {
    "etc/banana/release": ((OLD+"\n").encode(), (NEW+"\n").encode()),
    "etc/banana/version": ((OLD+"\n").encode(), (NEW+"\n").encode()),
    "etc/banana/build": (
        b"Duo Lite RGDS 0.8.0.41 Duo beta3 source qualification\n",
        b"Duo Lite RGDS 0.8.0.41 Duo beta4 OTA maintenance test\n"),
    "usr/lib/os-release": (OS, OS.replace(OLD.encode(), NEW.encode())),
}


def rec_bytes(raw):
    return {"bytes": len(raw), "sha256": p.sha(raw)}


def metadata(a):
    """Measure exact current inputs and selected small packed metadata only."""
    root = F.record(a.current_root)
    final = F.record(a.current_final_receipt)
    stage = F.record(a.stage1_receipt)
    source = F.record(a.current_source_receipt)
    firmware = F.record(a.owner_firmware_receipt)
    result = p.parse(p.regular_bytes(a.current_final_receipt, 16384))
    p.need(result.get("schema") == F.RESULT and result.get("release") == OLD and
           result.get("candidate_root") == root and result.get("stage1_receipt_sha256") == stage["sha256"] and
           result.get("source_receipt_sha256") == source["sha256"] and
           result.get("owner_firmware_receipt_sha256") == firmware["sha256"] and
           (result.get("board"),result.get("family"),result.get("layout"),result.get("mode")) ==
           (p.BOARD,p.FAMILY,p.LAYOUT,p.MODE) and
           all(result.get(k) is True for k in ("private_owner_local_only","owner_supervised_test_only")) and
           all(result.get(k) is False for k in ("public_ota_enabled","public_distribution_approved",
               "physical_boot_verified","physical_rollback_verified")), "wrong exact private Beta3 final receipt")
    F.check_stage1(a.stage1_receipt,result["stage1_root"],stage,source,firmware,OLD)
    boot=json.loads(a.stage1_receipt.read_bytes())["boot_assets"]
    p.need(set(boot)=={"Image","dtbs/qcom/"+p.ota.DTB} and all(
           type(v) is dict and set(v)=={"bytes","sha256"} and type(v["bytes"]) is int
           and v["bytes"]>0 and p.SHA.fullmatch(v["sha256"]) for v in boot.values()),
           "missing exact existing boot assets")
    R.tool_version(a.unsquashfs,"unsquashfs")
    R.image_info(a.current_root)
    cat=lambda rel:F.P.cat(a.unsquashfs,a.current_root,rel)
    for rel,(before,after) in VERSION_FILES.items():
        p.need(len(before)==len(after) and cat(rel)==before,"wrong exact Beta3 metadata: "+rel)
    for rel,value in (("etc/banana/board",b"duolite\n"),("etc/banana/update-family",p.ota.FAMILY),
                      ("etc/banana/owner-local-test-only",p.OWNER_MARKER),
                      ("etc/banana/private-ota-enabled",p.MARKER),("etc/banana/stage",b"Beta\n"),
                      (QT,b"duolite-private-qt-widget-test-v1\n")):
        p.need(cat(rel)==value,"wrong current marker: "+rel)
    ident,public=cat(IDENTITY),cat(PUB)
    old=p.immutable_identity(ident)
    p.need(old["release"]==OLD and old["source_receipt_sha256"]==source["sha256"] and
           old["owner_firmware_receipt_sha256"]==firmware["sha256"] and
           p.ota.version_key(NEW)>p.ota.version_key(OLD),"wrong current identity/version")
    profile={rel:{**rec_bytes(cat(rel)),"mode":"0444","uid":0,"gid":0}
             for rel in (IDENTITY,PUB,"etc/banana/private-ota-enabled")}
    p.need(profile==result["profile"],"actual profile differs from current final receipt")
    p.need(R.integer(a.pseudo_limit,4096,R.MAX_PSEUDO),"invalid pseudo budget")
    review={"schema":REVIEW,"scope":SCOPE,"from_release":OLD,"target_release":NEW,
            "board":p.BOARD,"family":p.FAMILY,"layout":p.LAYOUT,"mode":p.MODE,
            "current_root":root,"current_final_receipt_sha256":final["sha256"],
            "current_stage1_receipt_sha256":stage["sha256"],"current_source_receipt_sha256":source["sha256"],
            "owner_firmware_receipt_sha256":firmware["sha256"],"current_profile":profile,
            "boot_assets_unchanged":boot,"source_tool_sha256":R.digest(Path(__file__).resolve()),
            "version_files":{rel:{"before":rec_bytes(before),"after":rec_bytes(after)}
                             for rel,(before,after) in VERSION_FILES.items()},
            "pseudo_limit":a.pseudo_limit,"owner_supervised_test_only":True,
            "public_distribution_approved":False,"physical_boot_verified":False,"physical_rollback_verified":False}
    return review,old,ident,public,result


def full_check(base,review,identity,public,result,work):
    p.need(len(base.entries)==result["all_original_entries_verified"]+3 and
           len(base.attrs)==result["all_original_xattrs_verified"],"current packed count differs")
    p.need(base.entries.get("etc/os-release",("",))[0]=="S" and
           base.entries["etc/os-release"][-1]=="../usr/lib/os-release","os-release symlink changed")
    p.need("etc/banana/update-enabled" not in base.entries and
           "etc/banana/owner-root-incomplete" not in base.entries and
           not any(Path(rel).name=="OWNER-PRIVATE-KEY.pem" for rel in base.entries),"unsafe current profile")
    for rel,mode in [(rel,0o644) for rel in VERSION_FILES]+[(rel,0o444) for rel in review["current_profile"]]:
        row=base.entries.get(rel,("",))
        p.need(row[0]=="R" and row[2:5]==(mode,0,0) and row[7]==0,"version/profile inode metadata changed: "+rel)
    for rel,val,mode in (("etc/banana/owner-local-test-only",p.OWNER_MARKER,0o644),
                         (QT,b"duolite-private-qt-widget-test-v1\n",0o444)):
        p.need(base.entries[rel][2:5]==(mode,0,0) and base.read(rel)==val,"owner/Qt marker changed")
    p.need(p.key_fingerprint(public,work)==identity["key_sha256"],"wrong pinned public Ed25519 key")
    for name in ("duolite-private-ota-policy","update-duolite-rgds"):
        rel="usr/libexec/banana/"+name
        p.need(base.entries[rel][2:5]==(0o755,0,0) and
               base.file_hash(rel)==R.digest(R.regular(F.ROOT/"system/rootfs"/rel)),"updater changed")
    elf=base.read("usr/bin/openssl",16*1024**2)
    p.need(base.entries["usr/bin/openssl"][2:5]==(0o755,0,0) and len(elf)>20 and
           elf[:6]==b"\x7fELF\x02\x01" and int.from_bytes(elf[18:20],"little")==183,"target verifier changed")


def rewrite_equal(base,replacements,target):
    # Equal byte counts preserve every raw header record/offset. R.Pseudo has
    # already refused executable pseudo operations and checked full coverage.
    expected=base.semantics()
    changes=[]
    p.need(set(replacements)==set(VERSION_FILES)|{IDENTITY},"wrong replacement roster")
    p.need(not any(row[0]=="L" and row[1] in replacements for row in base.entries.values()),"replacement has a hardlink alias")
    for rel,(old,new) in replacements.items():
        row=base.entries[rel]
        p.need(row[0]=="R" and base.read(rel,16384)==old and len(old)==len(new)==row[5]
               and old!=new,"wrong replacement bytes: "+rel)
        changes.append((row[6],old,new))
        expected[rel]=expected[rel][:-1]+(p.sha(new),)
    with target.open("xb") as out,base.path.open("rb") as inp:
        out.writelines(base.lines);out.write(R.MARKER)
        inp.seek(base.data_start);pos=0
        for offset,old,new in sorted(changes):
            R.hash_stream(inp,offset-pos,out)
            p.need(inp.read(len(old))==old,"old version bytes changed")
            out.write(new);pos=offset+len(old)
        R.hash_stream(inp,base.data_bytes-pos,out)
    merged=R.Pseudo(target)
    p.need(merged.semantics()==expected and merged.attrs==base.attrs,"maintenance pseudo changed unrelated data")
    return expected


def derive(a):
    p.need(sys.platform.startswith("linux") and a.ack_version_only_private_test,"explicit private maintenance-test approval required")
    review,old,ident,public,current=metadata(a)
    raw=p.regular_bytes(a.review_receipt,16384)
    p.need(p.SHA.fullmatch(a.review_sha256) and p.sha(raw)==a.review_sha256 and p.parse(raw)==review,
           "independent exact maintenance input review required")
    source_raw=p.canonical({"schema":SOURCE,"scope":SCOPE,"input_review_sha256":a.review_sha256,
                            "reviewed_inputs":review,"all_binaries_reused_without_rebuild":True})
    next_identity=dict(old,release=NEW,source_receipt_sha256=p.sha(source_raw))
    next_raw=p.canonical(next_identity)
    p.need(p.immutable_identity(next_raw)==next_identity and
           set(k for k in old if old[k]!=next_identity[k])=={"release","source_receipt_sha256"},"unexpected identity change")
    out=a.out.absolute()
    p.need(not out.exists() and not out.is_symlink() and out.parent.resolve(strict=True)==out.parent,"fresh private output required")
    R.tool_version(a.mksquashfs,"mksquashfs")
    stamp,block,flags=R.image_info(a.current_root)
    cap=a.pseudo_limit
    p.need(shutil.disk_usage(out.parent).free>=3*cap+R.MAX_SLOT+32*1024**2,"insufficient private space")
    with tempfile.TemporaryDirectory(prefix=".private-maintenance-",dir=out.parent) as tmp:
        work=Path(tmp)
        R.export_pseudo(a.unsquashfs,a.current_root,work/"current.pf",cap)
        base=R.Pseudo(work/"current.pf")
        full_check(base,review,old,public,current,work)
        replacements=dict(VERSION_FILES);replacements[IDENTITY]=(ident,next_raw)
        expected=rewrite_equal(base,replacements,work/"next.pf")
        result=work/"result";result.mkdir(mode=0o700)
        empty=work/"empty";empty.mkdir()
        image=result/"rootfs.squashfs";r=base.entries["/"]
        R.run([a.mksquashfs,empty,image,"-pf",work/"next.pf","-noappend","-exit-on-error","-no-progress",
               "-comp","lz4","-b",str(block),"-processors","1","-mem","128M","-mkfs-time",str(stamp),
               "-root-time",str(r[1]),"-root-mode",format(r[2],"o"),"-root-uid",str(r[3]),"-root-gid",str(r[4])],
              R.MAX_SLOT)
        p.need(R.image_info(image)==(stamp,block,flags),"maintenance SquashFS profile changed")
        R.export_pseudo(a.unsquashfs,image,work/"readback.pf",cap+32768)
        rebuilt=R.Pseudo(work/"readback.pf")
        actual=rebuilt.semantics()
        p.need(actual==expected and rebuilt.attrs==base.attrs and set(actual)==set(base.entries) and
               all(rebuilt.read(rel,16384)==new for rel,(_,new) in replacements.items()),"packed readback changed unrelated content")
        p.need(metadata(a)[0]==review and p.sha(p.regular_bytes(a.review_receipt,16384))==a.review_sha256,"reviewed inputs changed")
        (result/"maintenance-source-receipt.json").write_bytes(source_raw)
        receipt={"schema":RESULT,"scope":SCOPE,"current_root":review["current_root"],
                 "current_final_receipt_sha256":review["current_final_receipt_sha256"],
                 "review_sha256":a.review_sha256,"maintenance_source_receipt_sha256":p.sha(source_raw),
                 "candidate_root":F.record(image),"from_release":OLD,"target_release":NEW,
                 "before_identity_sha256":p.sha(ident),"after_identity_sha256":p.sha(next_raw),
                 "public_key_sha256":p.sha(public),"unchanged_original_inodes":len(actual)-len(replacements),
                 "all_original_xattrs_verified":len(base.attrs),"changed":sorted(replacements),
                 "added":[],"removed":[],"boot_assets_unchanged":review["boot_assets_unchanged"],
                 "public_distribution_approved":False,"physical_boot_verified":False,
                 "physical_rollback_verified":False,"owner_supervised_test_only":True}
        (result/"receipt.json").write_bytes(p.canonical(receipt))
        p.need(not out.exists(),"output location appeared")
        result.rename(out)
    return receipt


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("current-root","current-final-receipt","stage1-receipt","current-source-receipt",
                 "owner-firmware-receipt","unsquashfs"):
        ap.add_argument("--"+name,type=Path,required=True)
    ap.add_argument("--pseudo-limit",type=int,required=True)
    ap.add_argument("--describe-only",action="store_true")
    for name in ("review-receipt","out","mksquashfs"):
        ap.add_argument("--"+name,type=Path)
    ap.add_argument("--review-sha256")
    ap.add_argument("--ack-version-only-private-test",action="store_true")
    a=ap.parse_args()
    try:
        if a.describe_only:
            p.need(not any((a.review_receipt,a.review_sha256,a.out,a.mksquashfs,a.ack_version_only_private_test)),
                   "describe-only does not accept derivation arguments")
            sys.stdout.buffer.write(p.canonical(metadata(a)[0]))
        else:
            p.need(all((a.review_receipt,a.review_sha256,a.out,a.mksquashfs)),"derivation requires reviewed inputs")
            sys.stdout.buffer.write(p.canonical(derive(a)))
    except (OSError,ValueError,TypeError,KeyError,subprocess.SubprocessError) as e:
        ap.exit(1,"Private OTA maintenance refused: "+str(e)+"\n")
