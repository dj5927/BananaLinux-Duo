# SPDX-License-Identifier: MIT
"""Exact per-file private Qt projection finalization, never in-place.

Only independently selected, actual postcompile ELF leaves may be copied.
No strip, no alias changes, no generic RPATH search or rootfs installation.
Preserve originals. Require deterministic removal and exact binary bytes
outside the independently verified RPATH string/dynamic entries.
"""
import argparse
import csv
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import re
import runpy
import shutil
import struct
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("qt_abi",HERE/"audit-projection-abi.py")
B=importlib.util.module_from_spec(spec);spec.loader.exec_module(B)
I=B.I;A=B.A;need=B.need
resources=runpy.run_path(str(HERE/"run-package-compile.py"))["resources"]
PATCHELF_SOURCE_SHA="4c7ed4bcfc1a114d6286e4a0d3c1a90db147a4c3adda1814ee0eee0f9ee917ed"
PATCHELF_NOTICE_SHA="8ceb4b9ee5adedde47b31e975c1d90c73ad27b6b165a1dcd80c7c545eb65b903"
PATCHELF_VERSION="patchelf 0.13.20210805.a949ff2"
EH=struct.Struct("<16sHHIQQQIHHHHHH")
SH=struct.Struct("<IIQQQQIIQQ")
DY=struct.Struct("<qQ")
ENV={"PATH":"/usr/bin:/bin","LC_ALL":"C","TZ":"UTC"}


def sha(p):return A.file_digest(p)
def read(p):return json.loads(p.read_text())
def ordinary(p):
    need(p.is_absolute() and p.resolve(strict=True)==p,"noncanonical reviewed path "+str(p))
    return p


def allowed_paths(rel,values,build):
    """Only literal target-confined origin or actual reviewed build paths."""
    need(values and all(isinstance(v,str) and v for v in values),"empty/unreviewed RPATH")
    for value in values:
        for part in value.split(":"):
            if part=="$ORIGIN" or part.startswith("$ORIGIN/"):
                dest=os.path.normpath(str(PurePosixPath(rel).parent)+part[len("$ORIGIN"):])
                need(dest in ("usr/lib","lib") or dest.startswith(("usr/lib/","lib/")),
                     "origin search escapes private target libraries "+rel)
            else:
                p=PurePosixPath(part)
                need(p.is_absolute() and ".." not in p.parts and p.is_relative_to(PurePosixPath(build)),
                     "unexpected raw build-host search path "+rel)


def layout(data):
    """Require normal ELF64 little endian, fixed section layout and dynamic strings."""
    h=EH.unpack_from(data)
    need(h[0][:6]==b"\x7fELF\x02\x01" and h[1]==3 and h[11]==SH.size and
         0<h[12]<65535 and 0<h[13]<h[12],"unexpected ELF section layout")
    off,num,strings=h[6],h[12],h[13]
    need(0<off and off+num*SH.size<=len(data),"section table outside ELF")
    rows=[SH.unpack_from(data,off+i*SH.size) for i in range(num)]
    st=rows[strings]
    need(st[1]==3 and st[4]+st[5]<=len(data),"invalid section names")
    names=data[st[4]:st[4]+st[5]]
    found={}
    for row in rows:
        n=row[0];end=names.find(b"\0",n)
        need(0<=n<len(names) and end>=n,"invalid ELF section name")
        name=names[n:end].decode("ascii")
        if name in (".dynamic",".dynstr"):
            need(name not in found and row[4]+row[5]<=len(data) and row[5]>0,"invalid dynamic section")
            found[name]=row
    need(set(found)=={".dynamic",".dynstr"} and found[".dynamic"][1]==6 and
         found[".dynstr"][1]==3 and found[".dynamic"][9]==DY.size and found[".dynamic"][5]%DY.size==0,
         "wrong ELF dynamic/string sections")
    d=found[".dynamic"];s=found[".dynstr"]
    need(d[4]+d[5]<=s[4] or s[4]+s[5]<=d[4],"overlapping ELF dynamic/string ranges")
    entries=[]
    for i in range(d[4],d[4]+d[5],DY.size):
        tag,value=DY.unpack_from(data,i)
        if tag==0:break
        entries.append((tag,value))
    else:raise ValueError("missing dynamic terminator")
    return h,rows,d,s,entries


def immutable_difference(before,after,values):
    """Reject any change outside exact dynamic table and original RPATH strings."""
    need(len(before)==len(after),"patchelf changed ELF size")
    bh,bs,bd,bt,be=layout(before);ah,ase,ad,at,ae=layout(after)
    need(bh==ah and bs==ase and bd==ad and bt==at,"patchelf changed ELF header/section layout")
    removable=[];observed=[]
    for tag,value in be:
        if tag not in (15,29):continue
        start=bt[4]+value
        end=before.find(b"\0",start,bt[4]+bt[5])
        need(bt[4]<=start<bt[4]+bt[5] and end>start,"bad raw dynamic search string")
        observed.append(before[start:end].decode("utf-8"))
        removable.append((start,end))
    need(observed==values and ae==[(tag,val) for tag,val in be if tag not in (15,29)],
         "patchelf changed non-RPATH dynamic entries or wrong original paths")
    ranges=sorted(removable+[(bd[4],bd[4]+bd[5])])
    end=0
    for start,stop in ranges:
        need(start>=end and before[end:start]==after[end:start],"changed bytes outside exact removable path/dynamic ranges")
        end=stop
    need(before[end:]==after[end:],"changed bytes outside exact removable ranges")


def contract(path):
    # Full exported/imported dynamic symbol table, GNU version sections,
    # relocations and build-id/notes; readelf output is independent evidence.
    results={}
    for flag in ("--dyn-syms","--version-info","--relocs","--notes"):
        out=subprocess.check_output(["/usr/bin/readelf","--wide",flag,str(path)],env=ENV,timeout=60)
        results[flag]=hashlib.sha256(out).hexdigest()
    return results


def tool_evidence(tool_build,review):
    b=ordinary(tool_build);tool=ordinary(b/"host/bin/patchelf")
    need(tool.is_file() and os.access(tool,os.X_OK),"missing own-model host finalization tool")
    host_manifest=ordinary(b/"legal-info/host-manifest.csv")
    archive=ordinary(b/"legal-info/host-sources/patchelf-0.13/patchelf-0.13.tar.bz2")
    notice=ordinary(b/"legal-info/host-licenses/patchelf-0.13/COPYING")
    with host_manifest.open(newline="") as f: rows=[r for r in csv.reader(f) if r and r[0]=="patchelf"]
    need(len(rows)==1 and rows[0][1:5]==["0.13","GPL-3.0+","COPYING","patchelf-0.13.tar.bz2"] and
         sha(archive)==PATCHELF_SOURCE_SHA and sha(notice)==PATCHELF_NOTICE_SHA,
         "actual own-model patchelf legal source/notice mismatch")
    version=subprocess.check_output([str(tool),"--version"],env=ENV,text=True,timeout=10).strip()
    need(version==PATCHELF_VERSION,"wrong exact host patchelf version")
    evidence={"build":str(b),"model":review["model"],"tool_sha256":sha(tool),"version":version,
              "host_manifest_sha256":sha(host_manifest),"source_sha256":sha(archive),"notice_sha256":sha(notice)}
    need(evidence==review["patchelf"],"own-model independently reviewed host tool evidence drift")
    return tool,evidence


def finalize_copy(src,dest,info,values,tool):
    before=src.read_bytes();before_contract=contract(src)
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="qt-rpath-",dir=dest.parent) as temp:
        copies=[]
        for n in ("first","repeat"):
            p=Path(temp)/n;shutil.copyfile(src,p);os.chmod(p,int(info["mode"],8))
            subprocess.run([str(tool),"--remove-rpath",str(p)],env=ENV,check=True,timeout=120)
            after=p.read_bytes()
            immutable_difference(before,after,values)
            need(contract(p)==before_contract,"actual ELF symbols/versions/relocs/notes changed")
            new=I.elf_info(p)
            need(new["rpaths"]==[],"patchelf did not remove every RPATH/RUNPATH")
            copies.append((p,new,hashlib.sha256(after).hexdigest()))
        need(copies[0][1:]==copies[1][1:],"non-deterministic exact finalization")
        need(not os.path.lexists(dest),"unexpected projected destination")
        os.replace(copies[0][0],dest)
    need(src.read_bytes()==before,"raw source bytes changed")
    return before_contract


def main(a):
    build=ordinary(a.build);target=ordinary(build/"target");out=a.output
    tool_build=ordinary(a.tool_build)
    need(build.name==a.model and os.getuid()!=0 and a.ack_private_finalize and
         os.readlink("/proc/self/ns/net")!=a.parent_netns and
         set(os.sched_getaffinity(0))==set(map(int,a.cpus.split(","))) and len(os.sched_getaffinity(0))==2 and
         out.is_absolute() and out.parent.resolve(strict=True)==out.parent and not out.exists() and
         not out.is_relative_to(build) and not out.is_relative_to(tool_build) and resources(out.parent),
         "separate reviewed unprivileged offline exact finalization required")
    actual_legal=sha(build/"runtime-legal-audit.json")
    legal=read(build/"runtime-legal-audit.json")
    need((build/"runtime-compile.exit").read_text().strip()=="0","actual full named runtime not completed")
    need(legal["exit_code"]==0 and legal["errors"]==[] and legal["distribution_approved"] is False and
         legal["plan_sha256"]==sha(build/"runtime-source-plan.json") and
         legal["archive_receipt_sha256"]==sha(build/"runtime-archive-receipt.json"),
         "actual complete named source/legal receipt drift")
    inv=read(ordinary(a.inventory));abi=read(ordinary(a.abi));review=read(ordinary(a.review))
    need(review["scope"]=="reviewed private exact Qt runtime RPATH finalization only" and review["model"]==a.model and
         review["distribution_approved"] is False and review["physical_qualified"] is False and
         review["inventory_sha256"]==sha(a.inventory) and review["projection_abi_sha256"]==sha(a.abi) and
         review["runtime_legal_sha256"]==actual_legal==inv["legal_sha256"]==abi["legal_sha256"] and
         inv["source_plan_sha256"]==abi["source_plan_sha256"]==sha(build/"runtime-source-plan.json") and
         inv["compile_log_sha256"]==abi["compile_log_sha256"]==sha(build/"runtime-compile.log") and
         abi["inventory_sha256"]==sha(a.inventory) and abi["target_root"]==str(target) and
         abi["static_provider_abi_passed"] is True and abi["errors"]==[] and abi["composition_approved"] is False and
         inv["projection_approved"] is False and inv["physical_qualified"] is False,
         "actual reviewed complete model inventory/ABI evidence drift")
    prior=ordinary(a.tool_build_receipt)
    need(review["tool_build_receipt_sha256"]==sha(prior),"own-model host tool source proof drift")
    tool,toolproof=tool_evidence(tool_build,review)
    chosen=review["files"]
    need(isinstance(chosen,dict) and chosen,"explicit per-file reviewed finalization set required")
    for rel,row in chosen.items():
        src=inv["files"][rel]
        elf=inv["elf"][rel]
        need(src["actual"]["kind"]=="regular" and not src["protected_base_provider"] and
             abi["checked"][rel]["action"] in ("replacement-review","new-provider") and
             not rel in inv["excluded_qpa_platforms"] and not rel.startswith(("lib/","lib64/")) and
             row=={"actual":src["actual"],"rpaths":elf["rpaths"]} and I.file_info(target,rel)==row["actual"] and
             I.elf_info(target/rel)==elf,"unexpected actual selected file/ABI or raw ELF drift "+rel)
        allowed_paths(rel,row["rpaths"],build)
    out.mkdir(mode=0o700);result={}
    for rel,row in sorted(chosen.items()):
        need(resources(out.parent),"resource guard before exact next file")
        src=target/rel;dest=out/rel;elf=inv["elf"][rel]
        c=finalize_copy(src,dest,row["actual"],row["rpaths"],tool)
        after=I.elf_info(dest)
        need(after=={**elf,"rpaths":[]} and I.file_info(target,rel)==row["actual"],
             "actual finalized ELF SONAME/NEEDED or original identity changed")
        after_info=I.file_info(out,rel)
        need(after_info["mode"]==row["actual"]["mode"],"finalized copy mode changed "+rel)
        result[rel]={"before":row["actual"],"removed_paths":row["rpaths"],"after":after_info,
                     "elf":after,"independent_readelf_contract":c,"deterministic_twice":True}
    receipt={"scope":"actual private exact Qt RPATH finalized copies only","model":a.model,
             "inventory_sha256":sha(a.inventory),"projection_abi_sha256":sha(a.abi),"source_review_sha256":sha(a.review),
             "runtime_legal_sha256":actual_legal,"tool_build_receipt_sha256":sha(prior),"patchelf":toolproof,
             "files":result,"no_original_mutation":True,"composition_approved":False,
             "physical_qualified":False,"distribution_approved":False}
    (out/"finalization-receipt.json").open("x").write(json.dumps(receipt,sort_keys=True,separators=(",",":"))+"\n")
    print(json.dumps({"files":len(result),"composition_approved":False}))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model",choices=("lite","sm7750"),required=True)
    for n in ("build","inventory","abi","review","tool-build","tool-build-receipt","output"):
        p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--parent-netns",required=True);p.add_argument("--cpus",required=True)
    p.add_argument("--ack-private-finalize",action="store_true")
    try:main(p.parse_args())
    except (OSError,ValueError,KeyError,TypeError,struct.error,subprocess.SubprocessError) as e:
        p.exit(1,"Qt exact RPATH finalization refused: "+str(e)+"\n")
