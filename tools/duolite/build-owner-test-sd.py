#!/usr/bin/env python3
"""Owner-local fresh test SD image. Never open live devices, upload, or enable OTA."""
import argparse
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import uuid
import zlib

HERE=Path(__file__).resolve().parent
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
R=load("reconstruct",HERE/"reconstruct-owner-root.py")
V=load("layout",HERE.parents[1]/"buildroot/board/duolite/verify-duolite-ab.py")
OLD="etc/banana/owner-root-incomplete"
NEW="etc/banana/owner-local-test-only"
OLD_CONTENT=b"duolite-owner-clean-root-not-bootable-v1\n"
NEW_CONTENT=b"duolite-owner-local-sd-test-not-ota-v1.0\n"
MAX_MODULE_PSEUDO=512*1024**2
RECEIPT_FORMAT="duolite-owner-clean-component-qualification-v1"
WITNESS_FORMAT="duolite-clean-boot-witness-v1"
KERNEL_RELEASE="7.3.5-banana-duolite"
PIN="679b9ead7620bbf193620d1ebf56f53c1764d37a"
UPDATE_POLICY=b"for marker in /etc/banana/owner-root-incomplete /etc/banana/owner-local-test-only; do"

require=R.require
def regular(p,limit=None):
    p=R.regular(p)
    require(p.parts[1:2] not in (("dev",),("sys",),("proc",)),"device/sys/proc path refused")
    if limit is not None:require(0<p.stat().st_size<=limit,"input size bound")
    return p
def fresh_dir(p):
    p=Path(p).absolute()
    require(p.parts[1:2] not in (("dev",),("sys",),("proc",)) and
            p.parent.resolve(strict=True)==p.parent and not os.path.lexists(p),"new canonical private output required")
    return p
def checked_json(path,sha):
    p=regular(path,65536)
    require(R.hexhash(sha) and R.digest(p)==sha,"independently approved receipt SHA required")
    def no_dup(items):
        result={}
        for k,v in items:
            require(k not in result,"duplicate receipt key");result[k]=v
        return result
    value=json.loads(p.read_text(),object_pairs_hook=no_dup)
    require(type(value) is dict,"invalid receipt")
    return value
def bytes_sha(p):
    return {"bytes":p.stat().st_size,"sha256":R.digest(p)}
def data_sha(b):return hashlib.sha256(b).hexdigest()

def module_inventory(root,tool,work,limit=MAX_MODULE_PSEUDO):
    require(R.integer(limit,4096,MAX_MODULE_PSEUDO),"invalid module audit budget")
    path=work/"modules.pf"
    R.export_pseudo(tool,root,path,limit,("lib/modules",))
    p=R.Pseudo(path);base="lib/modules/"+KERNEL_RELEASE
    require(p.entries.get(base,("",))[0]=="D","wrong/missing module kernel release")
    records={}
    modules=0
    for name,r in p.semantics().items():
        if name in ("/","lib","lib/modules"):continue
        require(name==base or name.startswith(base+"/"),"unexpected module release or path")
        # File content + metadata, not filesystem creation times from
        # different reproducible source installs. No ELF-byte normalization.
        records[name]=list(r if r[0]=="L" else (r[0],*r[2:]))
        if re.search(r"\.ko(?:\.(?:xz|gz|zst))?$",name):
            require(r[0]=="R","nonregular kernel module");modules+=1
    require(modules>0,"no installed kernel modules to prove")
    attrs=sorted([list(k)+[v] for k,v in p.attrs.items() if k[0]==base or k[0].startswith(base+"/")])
    encoded=json.dumps({"records":records,"attrs":attrs},sort_keys=True,separators=(",",":")).encode()
    path.unlink()
    return {"kernel_release":KERNEL_RELEASE,"module_count":modules,"entry_count":len(records),"sha256":data_sha(encoded)}

def validate_clean_receipt(receipt,manifest,manifest_sha):
    require(receipt.get("format")==RECEIPT_FORMAT and receipt.get("clean_sha256")==manifest["clean_sha256"] and
            receipt.get("manifest_sha256")==manifest_sha and receipt.get("kernel_extra_firmware_empty") is True and
            receipt.get("no_firmware_files_or_aliases") is True and receipt.get("private_component_only") is True and
            receipt.get("excluded_firmware_paths")==17 and receipt.get("ota_enabled") is False and
            receipt.get("physical_boot_verified") is False and receipt.get("public_distribution_approved") is False,
            "not the verified private clean component receipt")
    require(receipt.get("buildroot_commit")==PIN and
            all(re.fullmatch(r"[0-9a-f]{40}",receipt.get(k,"")) for k in ("source_commit","source_tree")) and
            all(R.hexhash(receipt.get(k)) for k in ("resolved_config_sha256","resolved_kernel_config_sha256")) and
            re.fullmatch(r"[1-9][0-9]*",receipt.get("workflow_run_id","")),"missing clean build provenance")

def verify_compatibility(receipt,boot_policy):
    w=receipt.get("boot_compatibility")
    require(type(w) is dict and w.get("format")==WITNESS_FORMAT and w.get("clean_sha256")==receipt["clean_sha256"] and
            w.get("kernel_release")==boot_policy["kernel_release"]==KERNEL_RELEASE and
            w.get("kernel_extra_firmware_empty") is True and
            w.get("resolved_kernel_config_sha256")==receipt["resolved_kernel_config_sha256"],
            "missing independent actual clean boot witness; current root-only receipt is insufficient")
    for key in (V.KERNEL,V.DTB):
        require(w.get("boot_assets",{}).get(key)==boot_policy["boot_assets"][key],
                "clean/owner exact kernel or DTB mismatch; owner alpha6 boot reuse refused")
    modules=w.get("modules")
    require(type(modules) is dict and modules.get("kernel_release")==KERNEL_RELEASE and
            R.integer(modules.get("module_count"),1,100000) and
            R.integer(modules.get("entry_count"),modules["module_count"],100000) and
            R.hexhash(modules.get("sha256")),"missing actual complete module inventory")
    return modules

def record_witness(build,transfer,receipt_path,receipt_sha,out,unsquash,source):
    """Future actual clean build metadata only, no owner bytes and no boot upload."""
    build=Path(build).absolute();transfer=Path(transfer).absolute();out=fresh_dir(out)
    require(build.resolve()==build and transfer.resolve()==transfer and out.parent.resolve()==out.parent
            and not os.path.lexists(out),"invalid witness output/build path")
    r=checked_json(receipt_path,receipt_sha)
    require("boot_compatibility" not in r,"receipt already has a boot witness")
    manifest_path=regular(transfer/"manifest.json",65536)
    m=R.load_manifest(manifest_path,r.get("manifest_sha256"))
    validate_clean_receipt(r,m,r["manifest_sha256"])
    root=regular(transfer/"owner-clean-rootfs.squashfs",R.MAX_SLOT)
    require(bytes_sha(root)=={"bytes":m["clean_bytes"],"sha256":m["clean_sha256"]},
            "clean transfer root mismatch")
    buildroot=regular(build/"images/rootfs.squashfs",R.MAX_SLOT)
    require(bytes_sha(buildroot)==bytes_sha(root),"not the current clean build root")
    from subprocess import check_output
    require(check_output(["git","-C",str(source),"rev-parse","HEAD"],text=True).strip()==r["source_commit"]
            and check_output(["git","-C",str(source),"rev-parse","HEAD^{tree}"],text=True).strip()==r["source_tree"]
            and not check_output(["git","-C",str(source),"status","--porcelain","--untracked-files=no"],text=True).strip(),
            "witness source commit/tree mismatch")
    kernel_cfg=regular(build/"build/linux-custom/.config",16*1024**2)
    release=regular(build/"build/linux-custom/include/config/kernel.release",4096)
    require(R.digest(kernel_cfg)==r["resolved_kernel_config_sha256"] and
            'CONFIG_EXTRA_FIRMWARE=""' in kernel_cfg.read_text().splitlines() and
            release.read_text().strip()==KERNEL_RELEASE,"actual built kernel config/release mismatch")
    kernel=regular(build/"images/Image",128*1024**2)
    dtb=regular(build/"images/sm6125-retroid-pocket-duo-lite.dtb",4*1024**2)
    with kernel.open("rb") as f:header=f.read(64)
    require(len(header)==64 and header[56:60]==b"ARM\x64","not an ARM64 Image")
    with dtb.open("rb") as f:require(f.read(4)==b"\xd0\x0d\xfe\xed","not a DTB")
    R.tool_version(unsquash,"unsquashfs")
    require(shutil.disk_usage(out.parent).free>=MAX_MODULE_PSEUDO+16*1024**2,"insufficient module witness workspace")
    with tempfile.TemporaryDirectory(prefix=".clean-boot-witness-",dir=out.parent) as tmp:
        modules=module_inventory(root,unsquash,Path(tmp))
    r["boot_compatibility"]={"format":WITNESS_FORMAT,"clean_sha256":r["clean_sha256"],"kernel_release":KERNEL_RELEASE,
      "kernel_extra_firmware_empty":True,"resolved_kernel_config_sha256":r["resolved_kernel_config_sha256"],
      "boot_assets":{V.KERNEL:bytes_sha(kernel),V.DTB:bytes_sha(dtb)},"modules":modules}
    r["prior_qualification_receipt_sha256"]=receipt_sha
    with out.open("x") as f:json.dump(r,f,indent=2,sort_keys=True);f.write("\n")
    print("Clean kernel/DTB/module hashes recorded only. Separate review required; no boot authorization.")

def switch_marker(reconstructed,output,work,limit,root_limit,unsquash,mksquash,version=R.VERSION):
    """New SquashFS only: preserve every inode except the explicit marker transition."""
    stamp,block,flags=R.image_info(reconstructed)
    R.export_pseudo(unsquash,reconstructed,work/"reconstructed.pf",limit)
    old=R.Pseudo(work/"reconstructed.pf")
    R.check_root(old,version)
    require(UPDATE_POLICY in old.read("usr/libexec/banana/update-duolite-rgds",128*1024),
            "clean root lacks explicit owner-local updater refusal; test boot refused")
    require(old.read(OLD)==OLD_CONTENT and old.entries[OLD][2:5]==(0o644,0,0) and
            NEW not in old.entries and len(OLD_CONTENT)==len(NEW_CONTENT),"wrong immutable incomplete marker")
    require(not any(name==OLD for name,_ in old.attrs) and
            not any(r[0]=="L" and r[1]==OLD for r in old.entries.values()),"unexpected marker alias")
    expected=old.semantics();entry=expected.pop(OLD)
    expected[NEW]=entry[:-1]+(data_sha(NEW_CONTENT),)
    rec=old.entries[OLD];count=0
    changed=work/"test-marker.pf"
    with changed.open("xb") as out:
        for line in old.lines:
            if line.startswith((OLD+" R ").encode()):
                line=NEW.encode()+line[len(OLD):];count+=1
            out.write(line)
        require(count==1,"marker pseudo record not unique")
        out.write(R.MARKER)
        with old.path.open("rb") as f:
            f.seek(old.data_start);R.hash_stream(f,rec[6],out)
            require(f.read(rec[5])==OLD_CONTENT,"marker data mismatch")
            out.write(NEW_CONTENT);R.hash_stream(f,old.data_bytes-rec[6]-rec[5],out)
    switched=R.Pseudo(changed)
    require(switched.semantics()==expected and switched.attrs==old.attrs,"unexpected marker change")
    (work/"empty").mkdir();root=old.entries["/"]
    R.run([mksquash,work/"empty",output,"-pf",changed,"-noappend","-exit-on-error","-no-progress",
           "-comp","lz4","-b",str(block),"-processors","1","-mem","128M","-mkfs-time",str(stamp),
           "-root-time",str(root[1]),"-root-mode",format(root[2],"o"),"-root-uid",str(root[3]),"-root-gid",str(root[4])],root_limit)
    require(R.image_info(output)==(stamp,block,flags),"marker output profile mismatch")
    R.export_pseudo(unsquash,output,work/"marker-result.pf",limit)
    actual=R.Pseudo(work/"marker-result.pf");R.check_root(actual,version)
    require(actual.semantics()==expected and actual.attrs==old.attrs and actual.read(NEW)==NEW_CONTENT and OLD not in actual.entries,
            "marker output changed other inodes")
    return expected

def sparse_copy(source,out,offset,source_offset,size):
    out.seek(offset)
    with V.local(source) as f:
        f.seek(source_offset)
        while size:
            b=f.read(min(V.CHUNK,size));require(bool(b),"truncated source extent")
            if b.count(0)==len(b):out.seek(len(b),os.SEEK_CUR)
            else:out.write(b)
            size-=len(b)

def write_gpt(donor,out):
    with V.local(donor) as old:
        previous=V.layout(old)
        array=bytearray(V.pread(old,2*V.S,128*128))
        disk=uuid.uuid4();part=[uuid.uuid4() for _ in range(3)]
        require(not set(previous)&set(part) and len(set(part+[disk]))==4 and
                disk.bytes_le!=V.pread(old,V.S, V.S)[56:72],"GPT UUID collision")
        for i,g in enumerate(part):array[i*128+16:i*128+32]=g.bytes_le
        crc=zlib.crc32(array)
        protective=bytearray(V.pread(old,0,V.S));protective[440:444]=disk.bytes_le[:4]
        out.seek(0);out.write(protective)
        for pos,at in ((1,2),(V.SIZE//V.S-1,V.SIZE//V.S-33)):
            header=bytearray(V.pread(old,pos*V.S,V.S));header[56:72]=disk.bytes_le
            struct.pack_into("<I",header,88,crc);struct.pack_into("<I",header,16,0)
            struct.pack_into("<I",header,16,zlib.crc32(header[:92]))
            out.seek(pos*V.S);out.write(header);out.seek(at*V.S);out.write(array)
    return part

def assemble(donor,root,out,work,boot_policy):
    boot=work/"boot.vfat"
    with boot.open("xb+") as f:
        sparse_copy(donor,f,0,V.PARTS[0][0]*V.S,V.PARTS[0][1]*V.S)
        f.truncate(V.PARTS[0][1]*V.S)
    raw=work/"new-test.raw"
    with raw.open("xb+") as f:
        f.truncate(V.SIZE)
        ids=write_gpt(donor,f)
        bls=work/"new-banana.conf"
        bls.write_text((V.HERE/"banana.conf").read_text().replace("@DUO_ROOT_A@",str(ids[1])))
        V.run("mcopy","-o","-i",boot,bls,"::/"+V.BLS)
        sparse_copy(boot,f,V.PARTS[0][0]*V.S,0,V.PARTS[0][1]*V.S)
        require(root.stat().st_size<=R.MAX_SLOT,"test root exceeds 1 GiB")
        for part in V.PARTS[1:]:sparse_copy(root,f,part[0]*V.S,0,root.stat().st_size)
        f.truncate(V.SIZE)
    check=work/"new-boot-check";check.mkdir()
    with V.local(raw) as f:
        require(V.layout(f)==ids,"new GPT mismatch")
        require(all(V.zero_extent(f,p[0]*V.S+root.stat().st_size,(p[0]+p[1])*V.S) for p in V.PARTS[1:]),"new slot tail not zero")
    boot_evidence=V.verify_boot(raw,ids,check)
    require(all(boot_evidence[k]==boot_policy["boot_assets"][k] for k in (V.KERNEL,V.DTB)), "new boot files differ")
    require(boot_evidence[V.BLS]==bytes_sha(bls),"new BLS does not bind new root A")
    pair=V.check_pairs(raw,root)
    with raw.open("rb") as f,out.open("xb") as target:
        with gzip.GzipFile(fileobj=target,mode="wb",mtime=0,compresslevel=3,filename="") as g:
            shutil.copyfileobj(f,g,V.CHUNK)
    V.check_gzip(raw,out)
    return {"raw_bytes":V.SIZE,"raw_sha256":R.digest(raw),"gzip":bytes_sha(out),"boot":boot_evidence,"ab":pair,
            "fresh_unique_gpt":True,"empty_data_partition_not_precreated":True}

def build(manifest,manifest_sha,receipt,receipt_sha,clean,owner_gzip,out,policy,boot_policy,unsquash,mksquash):
    validate_clean_receipt(receipt,manifest,manifest_sha)
    require(R.hexhash(receipt_sha),"missing independently approved clean receipt hash")
    expected_modules=verify_compatibility(receipt,boot_policy) # fail before reading owner file
    clean=regular(clean,R.MAX_SLOT);owner_gzip=regular(owner_gzip,V.SIZE)
    out=fresh_dir(out)
    require(bytes_sha(clean)=={"bytes":manifest["clean_bytes"],"sha256":manifest["clean_sha256"]},"clean source mismatch")
    require(bytes_sha(owner_gzip)=={"bytes":boot_policy["gzip_bytes"],"sha256":boot_policy["gzip_sha256"]},"not exact authorized alpha6 gzip")
    R.tool_version(unsquash,"unsquashfs");R.tool_version(mksquash,"mksquashfs")
    owner_cap=R.MAX_HEADER+sum(x["bytes"] for x in policy["firmware"])
    limit=manifest["clean_pseudo_limit"]+owner_cap
    require(limit<=R.MAX_PSEUDO,"combined pseudo budget exceeds bound")
    budget=3*limit+2*V.SIZE+MAX_MODULE_PSEUDO+2*R.MAX_SLOT+64*1024**2
    require(shutil.disk_usage(out.parent).free>=budget,"insufficient private local workspace before owner reconstruction")
    with tempfile.TemporaryDirectory(prefix=".owner-test-sd-",dir=out.parent) as tmp:
        work=Path(tmp);input_work=work/"input";input_work.mkdir()
        donor,raw_sha=V.extract_exact(owner_gzip,boot_policy["gzip_sha256"],input_work)
        require(raw_sha==boot_policy["raw_sha256"],"exact alpha6 raw image mismatch")
        boot_work=work/"old-boot";boot_work.mkdir()
        with V.local(donor) as d:
            ids=V.layout(d)
            require(V.verify_boot(donor,ids,boot_work)==boot_policy["boot_assets"],"owner boot files incompatible")
        owner_root=work/"alpha6-root.squashfs"
        with owner_root.open("xb+") as f:sparse_copy(donor,f,0,V.PARTS[1][0]*V.S,policy["owner_bytes"])
        require(bytes_sha(owner_root)=={"bytes":policy["owner_bytes"],"sha256":policy["owner_sha256"]},"owner compact root mismatch")
        V.check_pairs(donor,owner_root)
        with V.local(donor) as d:
            require(all(V.zero_extent(d,p[0]*V.S+policy["owner_bytes"],(p[0]+p[1])*V.S) for p in V.PARTS[1:]),"owner A/B tail nonzero")
        require(module_inventory(clean,unsquash,work)==expected_modules==module_inventory(owner_root,unsquash,work),
                "clean/owner installed module bytes/metadata incompatible")
        original=work/"reconstructed"
        R.reconstruct(manifest,clean,owner_root,original,unsquash,mksquash,policy)
        test_root=work/"private-test.squashfs";marker_work=work/"marker";marker_work.mkdir()
        switch_marker(original/"rootfs.owner-local.squashfs",test_root,marker_work,limit,manifest["root_limit"],unsquash,mksquash)
        stage=work/"private-test-output";stage.mkdir(mode=0o700)
        proof=assemble(donor,test_root,stage/"banana-duolite-owner-local-test.img.gz",work,boot_policy)
        require(R.digest(clean)==manifest["clean_sha256"] and R.digest(owner_gzip)==boot_policy["gzip_sha256"],
                "source changed during private assembly")
        proof.update({"format":"duolite-private-owner-local-sd-test-v1","version":R.VERSION,
            "clean_sha256":manifest["clean_sha256"],"owner_sha256":manifest["owner_sha256"],
            "manifest_sha256":manifest_sha,"clean_receipt_sha256":receipt_sha,"clean_source_commit":receipt["source_commit"],
            "kernel_release":KERNEL_RELEASE,"modules":expected_modules,
            "exact_owner_boot_compatible":True,"owner_local_test_marker":NEW,
            "physical_boot_verified":False,"ota_enabled":False,"public_distribution_approved":False})
        (stage/"receipt.json").write_text(json.dumps(proof,indent=2,sort_keys=True)+"\n")
        (stage/"PRIVATE-OWNER-SD-TEST-ONLY.txt").write_text("Private owner-local test SD contains owner firmware. Do not distribute or upload. Flash only a separate expendable SD using raw image writing/verification. Keep old SD intact. No OTA. Physical not verified.\n")
        require(not os.path.lexists(out),"output appeared during construction");stage.rename(out)
    print("Private owner-local SD test candidate verified offline. No physical boot or OTA claim.")

def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest="command",required=True)
    a=sub.add_parser("record-clean-witness")
    for name in ("build","transfer","receipt","out","unsquashfs","source"):a.add_argument("--"+name,type=Path,required=True)
    a.add_argument("--approved-receipt-sha256",required=True)
    a=sub.add_parser("build")
    for name in ("manifest","receipt","clean","owner-gzip","out","unsquashfs","mksquashfs"):a.add_argument("--"+name,type=Path,required=True)
    a.add_argument("--approved-manifest-sha256",required=True);a.add_argument("--approved-receipt-sha256",required=True)
    x=p.parse_args()
    if x.command=="record-clean-witness":record_witness(x.build,x.transfer,x.receipt,x.approved_receipt_sha256,x.out,x.unsquashfs,x.source)
    else:
        m=R.load_manifest(regular(x.manifest,65536),x.approved_manifest_sha256)
        r=checked_json(x.receipt,x.approved_receipt_sha256)
        policy=json.loads((HERE/"owner-alpha6-firmware-policy.json").read_text())
        boot=json.loads((HERE/"owner-alpha6-boot-policy.json").read_text())
        build(m,x.approved_manifest_sha256,r,x.approved_receipt_sha256,x.clean,x.owner_gzip,x.out,policy,boot,x.unsquashfs,x.mksquashfs)
if __name__=="__main__":
    try:main()
    except (OSError,ValueError,subprocess.SubprocessError) as e:sys.exit(str(e))
