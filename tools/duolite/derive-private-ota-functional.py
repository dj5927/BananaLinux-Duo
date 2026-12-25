#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compose a reviewed private Lite Beta5 functional audio/display OTA root.

No signing, private key access, public update, device/SD/image mutation or
generic overlays. Exact Beta3 and version-only Beta4 ancestry required.
"""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from importlib.util import module_from_spec,spec_from_file_location

HERE=Path(__file__).resolve().parent
s=spec_from_file_location("maintenance",HERE/"derive-private-ota-maintenance.py")
M=module_from_spec(s);s.loader.exec_module(M)
F,R,p=M.F,M.R,M.p
NEW="0.8.0.41-beta5"
DELTA="duolite-private-owner-functional-delta-v1"
REVIEW="duolite-private-owner-functional-input-review-v1"
SOURCE="duolite-private-owner-functional-source-v1"
RESULT="duolite-private-owner-functional-packed-root-v1"
SCOPE="private functional audio/display/standalone launch correction; exact reviewed changed leaves only"
AUDIO_MARKER="etc/banana/duolite-owner-shared-audio-test"
PSP_RUNNER="usr/libexec/banana/run-owner-ppsspp"
PSP_BEFORE="02126d7a203dd5a1db37b2c85b39e0886e779542b5afdc768cdaf1bf614cfbd0"
PSP_AFTER="0c59d804f91f085189347b65196b7f5e001f178e1454113fe04de90a015b0cce"
PSP_SOURCES={"5528e4982669e207fe2c31459c0b3a910e5048e2","66597320ba1ae63828cc9bba431899cb12553100"}
RETIRED=b"duolite-shared-audio-transport-retired-v1\n"
ACTIVE=b"duolite-shared-audio-owner-test-v1\n"
# This roster is intentionally finite: no arbitrary marker, provider, emulator,
# updater or firmware replacement, no added/deleted paths.
ELFS={"usr/bin/banana-ui","usr/sbin/bananad","usr/bin/bananafront"}
SCRIPTS={"usr/libexec/banana/run-bananafront","usr/libexec/banana/run-retroarch",
         "usr/libexec/banana/duolite-shared-ra-audio.py",PSP_RUNNER}
ALLOWED=ELFS|SCRIPTS|{AUDIO_MARKER}
MAX_LEAF=64*1024**2
VERSIONS={rel:(after,after.replace(M.NEW.encode(),NEW.encode())) for rel,(_,after) in M.VERSION_FILES.items()}
VERSIONS["etc/banana/build"]=(M.VERSION_FILES["etc/banana/build"][1],
                              b"Duo Lite RGDS 0.8.0.41 Duo beta5 functional OTA update\n")


def packed_cat(tool,root,rel):
    return F.P.cat(tool,root,rel)


def check_ppsspp_runner(row):
    # Only the reviewed generated-state retry/exit diagnostics wrapper. Never
    # admit an arbitrary PSP wrapper or native PSP executable as a fix.
    p.need(row["before"]["sha256"]==PSP_BEFORE and row["after"]["sha256"]==PSP_AFTER and
           row["source_commit"] in PSP_SOURCES and row["mode"]=="0755",
           "PPSSPP runner is not the exact approved retry-state correction")


def records(a):
    r3=p.parse(p.regular_bytes(a.beta3_receipt,16384))
    r4=p.parse(p.regular_bytes(a.beta4_receipt,16384))
    b3,b4=F.record(a.beta3_root),F.record(a.beta4_root)
    rr3,rr4,src4,fw=map(F.record,(a.beta3_receipt,a.beta4_receipt,a.beta4_source_receipt,a.owner_firmware_receipt))
    p.need(r3.get("schema")==F.RESULT and r3.get("release")==M.OLD and r3.get("candidate_root")==b3 and
           r3.get("owner_firmware_receipt_sha256")==fw["sha256"] and
           (r3.get("board"),r3.get("family"),r3.get("layout"),r3.get("mode"))==
           (p.BOARD,p.FAMILY,p.LAYOUT,p.MODE) and r3.get("owner_supervised_test_only") is True and
           r3.get("private_owner_local_only") is True and r3.get("public_ota_enabled") is False,
           "wrong initial reviewed Beta3 receipt")
    p.need(r4.get("schema")==M.RESULT and r4.get("scope")==M.SCOPE and
           r4.get("from_release")==M.OLD and r4.get("target_release")==M.NEW and
           r4.get("current_root")==b3 and r4.get("candidate_root")==b4 and
           r4.get("current_final_receipt_sha256")==rr3["sha256"] and
           r4.get("maintenance_source_receipt_sha256")==src4["sha256"] and
           r4.get("changed")==sorted(set(M.VERSION_FILES)|{M.IDENTITY}) and
           r4.get("added")==r4.get("removed")==[],"wrong reviewed version-only Beta4 receipt")
    for receipt in (r3,r4):
        p.need(all(receipt.get(k) is False for k in ("public_distribution_approved","physical_boot_verified","physical_rollback_verified")),
               "unexpected public/physical claim")
    provenance=p.parse(p.regular_bytes(a.beta4_source_receipt,16384))
    p.need(provenance.get("schema")==M.SOURCE and provenance.get("scope")==M.SCOPE and
           provenance.get("reviewed_inputs",{}).get("current_root")==b3 and
           provenance["reviewed_inputs"].get("current_final_receipt_sha256")==rr3["sha256"] and
           provenance["reviewed_inputs"].get("owner_firmware_receipt_sha256")==fw["sha256"],
           "wrong Beta4 provenance")
    R.tool_version(a.unsquashfs,"unsquashfs")
    p.need(R.image_info(a.beta3_root)==R.image_info(a.beta4_root),"base SquashFS profiles differ")
    raws=[packed_cat(a.unsquashfs,b,M.IDENTITY) for b in (a.beta3_root,a.beta4_root)]
    olds=[p.immutable_identity(x) for x in raws]
    publics=[packed_cat(a.unsquashfs,b,M.PUB) for b in (a.beta3_root,a.beta4_root)]
    p.need(publics[0]==publics[1] and p.sha(publics[0])==r4.get("public_key_sha256") and
           p.sha(raws[0])==r4.get("before_identity_sha256") and p.sha(raws[1])==r4.get("after_identity_sha256") and
           r3["profile"][M.IDENTITY]["sha256"]==p.sha(raws[0]) and r3["profile"][M.PUB]["sha256"]==p.sha(publics[0]) and
           olds[0]["release"]==M.OLD and olds[1]["release"]==M.NEW and
           olds[0]["source_receipt_sha256"]==r3["source_receipt_sha256"] and
           olds[1]["source_receipt_sha256"]==src4["sha256"] and
           all(i["owner_firmware_receipt_sha256"]==fw["sha256"] for i in olds) and
           set(k for k in olds[0] if olds[0][k]!=olds[1][k])=={"release","source_receipt_sha256"} and
           p.ota.version_key(NEW)>p.ota.version_key(M.NEW),"Beta3/Beta4 identities not same owner")
    for rel,(before,after) in M.VERSION_FILES.items():
        p.need(packed_cat(a.unsquashfs,a.beta3_root,rel)==before and
               packed_cat(a.unsquashfs,a.beta4_root,rel)==after,"wrong actual version metadata: "+rel)
    boot=r4["boot_assets_unchanged"]
    p.need(boot==provenance["reviewed_inputs"]["boot_assets_unchanged"],"boot asset provenance changed")
    return r3,r4,b3,b4,rr3,rr4,src4,fw,raws,olds,publics[0],boot


def delta(a,b3,b4):
    manifest=p.regular_bytes(a.delta_manifest,16384)
    p.need(p.SHA.fullmatch(a.delta_manifest_sha256) and p.sha(manifest)==a.delta_manifest_sha256,
           "independently reviewed exact functional delta required")
    d=p.parse(manifest)
    p.need(set(d)=={"schema","scope","board","family","layout","target_release","beta3_root","beta4_root","changes"} and
           (d["schema"],d["scope"],d["board"],d["family"],d["layout"],d["target_release"])==
           (DELTA,SCOPE,p.BOARD,p.FAMILY,p.LAYOUT,NEW) and d["beta3_root"]==b3 and d["beta4_root"]==b4 and
           type(d["changes"]) is list,"wrong functional delta schema/root/scope")
    inputs=a.input_dir.absolute()
    p.need(inputs.is_dir() and inputs.resolve(strict=True)==inputs,"canonical private inputs directory required")
    replacements={}
    total=0
    for row in d["changes"]:
        p.need(type(row) is dict and set(row)=={"path","before","after","mode","source_commit","source_receipt","source_receipt_identity"},
               "wrong functional leaf record")
        rel=row["path"]
        p.need(rel in ALLOWED and rel not in replacements and row["mode"]==("0644" if rel==AUDIO_MARKER else "0755") and
               re.fullmatch("[0-9a-f]{40}",row["source_commit"]) and
               re.fullmatch(r"receipts/[A-Za-z0-9._-]+\.json",row["source_receipt"]),"unreviewed leaf/kind/source")
        p.need(F.record(inputs/row["source_receipt"])==row["source_receipt_identity"],"source/build/test receipt changed")
        for rec in (row["before"],row["after"]):
            p.need(type(rec) is dict and set(rec)=={"bytes","sha256"} and type(rec["bytes"]) is int and
                   0<rec["bytes"]<=MAX_LEAF and p.SHA.fullmatch(rec["sha256"]),"invalid leaf hash/size")
        if rel==PSP_RUNNER:check_ppsspp_runner(row)
        new=p.regular_bytes(inputs/"payload"/rel,MAX_LEAF)
        p.need(M.rec_bytes(new)==row["after"],"new functional artifact changed")
        old=packed_cat(a.unsquashfs,a.beta4_root,rel)
        p.need(M.rec_bytes(old)==row["before"] and old!=new,"old functional leaf mismatch/no change")
        if rel in ELFS:
            p.need(all(len(x)>20 and x[:6]==b"\x7fELF\x02\x01" and int.from_bytes(x[18:20],"little")==183
                       for x in (old,new)),"functional executable not exact AArch64 ELF")
        elif rel in SCRIPTS:
            p.need(all(x.startswith(b"#!") and b"\0" not in x for x in (old,new)),"not ordinary script replacement")
        else:
            p.need(old==ACTIVE and new==RETIRED,"only exact shared-audio marker retirement allowed")
        total+=len(old)+len(new);replacements[rel]=(old,new)
    p.need(bool(set(replacements)&(ELFS|SCRIPTS)) and total<=128*1024**2,
           "at least one independently reviewed functional runtime leaf required")
    return d,replacements


def metadata(a):
    data=records(a)
    r3,r4,b3,b4,rr3,rr4,src4,fw,raws,olds,public,boot=data
    d,replacements=delta(a,b3,b4)
    p.need(R.integer(a.pseudo_limit,4096,R.MAX_PSEUDO),"invalid pseudo cap")
    review={"schema":REVIEW,"scope":SCOPE,"board":p.BOARD,"family":p.FAMILY,"layout":p.LAYOUT,"mode":p.MODE,
            "beta3_root":b3,"beta4_root":b4,"beta3_receipt_sha256":rr3["sha256"],"beta4_receipt_sha256":rr4["sha256"],
            "beta4_source_receipt_sha256":src4["sha256"],"owner_firmware_receipt_sha256":fw["sha256"],
            "starting_identity_sha256":{M.OLD:p.sha(raws[0]),M.NEW:p.sha(raws[1])},
            "target_release":NEW,"public_key_sha256":p.sha(public),"boot_assets_unchanged":boot,
            "delta_manifest_sha256":a.delta_manifest_sha256,"functional_changes":d["changes"],
            "version_changes":{rel:{"before":M.rec_bytes(old),"after":M.rec_bytes(new)} for rel,(old,new) in VERSIONS.items()},
            "source_tool_sha256":R.digest(Path(__file__).resolve()),"pseudo_limit":a.pseudo_limit,
            "owner_supervised_test_only":True,"public_distribution_approved":False,"physical_boot_verified":False,
            "physical_rollback_verified":False}
    return review,data,replacements


def rewrite_variable(base,replacements,target):
    expected=base.semantics()
    p.need(not any(row[0]=="L" and row[1] in replacements for row in base.entries.values()),"replacement has hardlink alias")
    for rel,(old,new) in replacements.items():
        row=base.entries[rel]
        mode=0o644 if rel in VERSIONS or rel==AUDIO_MARKER else 0o444 if rel==M.IDENTITY else 0o755
        p.need(row[0]=="R" and row[2:5]==(mode,0,0) and row[7]==0 and
               base.read(rel,MAX_LEAF)==old and old!=new,"wrong original leaf/mode: "+rel)
        expected[rel]=row[:5]+(len(new),row[7],p.sha(new))
    segments=sorted((row[6],row[5],rel) for rel,row in base.entries.items() if row[0]=="R")
    offsets={};pos=0
    for offset,size,rel in segments:
        length=len(replacements[rel][1]) if rel in replacements else size
        offsets[rel]=(length,pos);pos+=length
    with target.open("xb") as out,base.path.open("rb") as inp:
        for line in base.lines:
            name,record=R.split_path(line[:-1].decode("utf-8"))
            if record.startswith("R "):
                prefix,_,_,sparse=line[:-1].rsplit(b" ",3)
                size,offset=offsets[name]
                line=prefix+b" "+str(size).encode()+b" "+str(offset).encode()+b" "+sparse+b"\n"
            out.write(line)
        out.write(R.MARKER);inp.seek(base.data_start)
        for off,size,rel in segments:
            p.need(inp.tell()==base.data_start+off,"old raw range mismatch")
            if rel in replacements:
                old,new=replacements[rel]
                p.need(inp.read(size)==old,"old bytes changed during copy")
                out.write(new)
            else:R.hash_stream(inp,size,out)
    merged=R.Pseudo(target)
    p.need(merged.semantics()==expected and merged.attrs==base.attrs,"unexpected merged functional data")
    return expected


def derive(a):
    p.need(sys.platform.startswith("linux") and a.ack_private_functional_test,"explicit supervised functional test approval required")
    review,data,delta_replacements=metadata(a)
    raw=p.regular_bytes(a.review_receipt,16384)
    p.need(p.SHA.fullmatch(a.review_sha256) and p.sha(raw)==a.review_sha256 and p.parse(raw)==review,"exact independent input review required")
    r3,r4,b3,b4,rr3,rr4,src4,fw,raws,olds,public,boot=data
    source=p.canonical({"schema":SOURCE,"scope":SCOPE,"input_review_sha256":a.review_sha256,
                        "reviewed_inputs":review,"separate_beta3_and_beta4_start_identities":True})
    new_ident=p.canonical(dict(olds[1],release=NEW,source_receipt_sha256=p.sha(source)))
    nxt=p.immutable_identity(new_ident)
    p.need(all(set(k for k in old if old[k]!=nxt[k])=={"release","source_receipt_sha256"} for old in olds),
           "unexpected new immutable identity change")
    out=a.out.absolute();cap=a.pseudo_limit
    p.need(not out.exists() and not out.is_symlink() and out.parent.resolve(strict=True)==out.parent,"fresh private output required")
    p.need(shutil.disk_usage(out.parent).free>=4*cap+R.MAX_SLOT+128*1024**2,"insufficient private composition storage")
    R.tool_version(a.mksquashfs,"mksquashfs")
    stamp,block,flags=R.image_info(a.beta4_root)
    with tempfile.TemporaryDirectory(prefix=".private-functional-",dir=out.parent) as tmp:
        w=Path(tmp)
        R.export_pseudo(a.unsquashfs,a.beta3_root,w/"b3.pf",cap)
        R.export_pseudo(a.unsquashfs,a.beta4_root,w/"b4.pf",cap)
        prior,base=R.Pseudo(w/"b3.pf"),R.Pseudo(w/"b4.pf")
        for n,obj,old in (("b3",prior,olds[0]),("b4",base,olds[1])):
            q=w/n;q.mkdir()
            M.full_check(obj,{"current_profile":r3["profile"]},old,public,r3,q)
        b3sem,b4sem=prior.semantics(),base.semantics()
        p.need(set(b3sem)==set(b4sem) and prior.attrs==base.attrs and
               sorted(k for k in b3sem if b3sem[k]!=b4sem[k])==sorted(set(M.VERSION_FILES)|{M.IDENTITY}),
               "Beta3/Beta4 full packed ancestry differs from maintenance-only proof")
        replacements=dict(VERSIONS);replacements.update(delta_replacements);replacements[M.IDENTITY]=(raws[1],new_ident)
        expected=rewrite_variable(base,replacements,w/"next.pf")
        result=w/"result";result.mkdir(mode=0o700);empty=w/"empty";empty.mkdir()
        image=result/"rootfs.squashfs";r=base.entries["/"]
        R.run([a.mksquashfs,empty,image,"-pf",w/"next.pf","-noappend","-exit-on-error","-no-progress",
               "-comp","lz4","-b",str(block),"-processors","1","-mem","128M","-mkfs-time",str(stamp),
               "-root-time",str(r[1]),"-root-mode",format(r[2],"o"),"-root-uid",str(r[3]),"-root-gid",str(r[4])],R.MAX_SLOT)
        p.need(R.image_info(image)==(stamp,block,flags),"functional SquashFS profile changed")
        R.export_pseudo(a.unsquashfs,image,w/"readback.pf",cap+128*1024**2)
        rebuilt=R.Pseudo(w/"readback.pf");actual=rebuilt.semantics()
        p.need(actual==expected and rebuilt.attrs==base.attrs and set(actual)==set(b4sem) and
               sorted(k for k in b4sem if b4sem[k]!=actual[k])==sorted(replacements) and
               all(rebuilt.read(rel,MAX_LEAF)==new for rel,(_,new) in replacements.items()),"packed functional delta mismatch")
        p.need(metadata(a)[0]==review and p.sha(p.regular_bytes(a.review_receipt,16384))==a.review_sha256,"reviewed inputs changed")
        (result/"functional-source-receipt.json").write_bytes(source)
        receipt={"schema":RESULT,"scope":SCOPE,"beta3_root":b3,"beta4_root":b4,"review_sha256":a.review_sha256,
                 "functional_source_receipt_sha256":p.sha(source),"candidate_root":F.record(image),
                 "starting_identity_sha256":review["starting_identity_sha256"],"target_identity_sha256":p.sha(new_ident),
                 "public_key_sha256":p.sha(public),"target_release":NEW,"changed":sorted(replacements),"added":[],"removed":[],
                 "functional_changes":review["functional_changes"],"boot_assets_unchanged":boot,
                 "unchanged_original_inodes":len(actual)-len(replacements),"all_original_xattrs_verified":len(base.attrs),
                 "owner_supervised_test_only":True,"public_distribution_approved":False,"physical_boot_verified":False,
                 "physical_rollback_verified":False}
        (result/"receipt.json").write_bytes(p.canonical(receipt))
        p.need(not out.exists(),"output location appeared");result.rename(out)
    return receipt


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("beta3-root","beta3-receipt","beta4-root","beta4-receipt","beta4-source-receipt",
                 "owner-firmware-receipt","delta-manifest","input-dir","unsquashfs"):
        ap.add_argument("--"+name,type=Path,required=True)
    ap.add_argument("--delta-manifest-sha256",required=True);ap.add_argument("--pseudo-limit",type=int,required=True)
    ap.add_argument("--describe-only",action="store_true")
    for name in ("review-receipt","mksquashfs","out"):ap.add_argument("--"+name,type=Path)
    ap.add_argument("--review-sha256");ap.add_argument("--ack-private-functional-test",action="store_true")
    a=ap.parse_args()
    try:
        if a.describe_only:
            p.need(not any((a.review_receipt,a.review_sha256,a.mksquashfs,a.out,a.ack_private_functional_test)),
                   "describe-only does not accept derivation options")
            sys.stdout.buffer.write(p.canonical(metadata(a)[0]))
        else:
            p.need(all((a.review_receipt,a.review_sha256,a.mksquashfs,a.out)),"missing reviewed derivation options")
            sys.stdout.buffer.write(p.canonical(derive(a)))
    except (OSError,ValueError,TypeError,KeyError,subprocess.SubprocessError) as e:
        ap.exit(1,"Private functional OTA refused: "+str(e)+"\n")
