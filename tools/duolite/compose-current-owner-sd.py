#!/usr/bin/env python3
"""Current Lite private owner SD composition from *new* clean boot assets.

No donor boot sectors, device paths, firmware download, network, publication
or OTA activation. Two independently approved receipts bind the exact clean
build/manifest and locally authorized owner firmware. Physical boot unverified.
"""
import argparse,gzip,hashlib,json,os,re,runpy,shutil,struct,subprocess,sys,tempfile,uuid,zlib
from pathlib import Path

HERE=Path(__file__).resolve().parent
B=runpy.run_path(str(HERE/"build-owner-test-sd.py"))
R=B["R"];V=B["V"];need=R.require
VERSION=(HERE.parents[1]/"buildroot/board/duolite/RELEASE").read_text().strip()
FORMAT="duolite-current-clean-boot-witness-v1"
SEAL_SCOPE="integrated sealed nonbootable development root only; no device/runtime/redistribution/OTA"
POLICY=HERE/"owner-alpha6-firmware-policy.json"
DTB_FILE=Path(V.DTB).name
def record_file(p):
    return B["regular"](p)
def identity(p):
    p=record_file(p)
    return {"bytes":p.stat().st_size,"sha256":R.digest(p)}
def checked(path,sha,limit=512*1024):
    p=B["regular"](path,limit)
    need(R.hexhash(sha) and R.digest(p)==sha,"independently approved receipt hash mismatch")
    def no_duplicates(items):
        out={}
        for k,v in items:
            need(k not in out,"duplicate receipt field");out[k]=v
        return out
    value=json.loads(p.read_text(),object_pairs_hook=no_duplicates)
    need(type(value) is dict,"invalid receipt")
    return value
def exact_version():
    need(VERSION=="0.8.0.41-beta3","this candidate only admits exact Beta3 Lite source version")
    return VERSION
def policy():
    p=record_file(POLICY);v=json.loads(p.read_text())
    need(v["format"]=="duolite-owner-alpha6-firmware-policy-v1" and len(v["firmware"])==17,
        "unexpected exact historical owner firmware policy")
    return v,R.digest(p)
def current_assets(work):
    out=Path(work)/"out";root=B["regular"](out/"images/rootfs.squashfs",R.MAX_SLOT)
    kernel=B["regular"](out/"images/Image",128*1024**2);dtb=B["regular"](out/"images"/DTB_FILE,4*1024**2)
    built=out/"build/linux-custom"
    need(identity(kernel)==identity(built/"arch/arm64/boot/Image"),"image/kernel build output differs")
    need(identity(dtb)==identity(built/"arch/arm64/boot/dts/qcom"/DTB_FILE),"image/DTB build output differs")
    cfg=B["regular"](built/".config",16*1024**2)
    release=B["regular"](built/"include/config/kernel.release",4096)
    need('CONFIG_EXTRA_FIRMWARE=""' in cfg.read_text().splitlines() and
        release.read_text().strip()==B["KERNEL_RELEASE"],"wrong actual clean kernel config/release")
    need(B["regular"](built/".stamp_built").is_file(),"missing actual built kernel stamp")
    boot_headers(kernel,dtb)
    return root,kernel,dtb,cfg
def boot_headers(kernel,dtb):
    with record_file(kernel).open("rb") as f:h=f.read(64)
    need(len(h)==64 and h[56:60]==b"ARM\x64","not a native ARM64 Image")
    with record_file(dtb).open("rb") as f:h=f.read(8)
    need(len(h)==8 and h[:4]==b"\xd0\x0d\xfe\xed" and 40<=struct.unpack(">I",h[4:])[0]<=Path(dtb).stat().st_size,
        "not a bounded DTB")
def record(work,seal_receipt,seal_sha,out,unsquash,pseudo_limit):
    version=exact_version()
    work=Path(work).resolve(strict=True);out=B["fresh_dir"](out)
    need(R.integer(pseudo_limit,4096,R.MAX_PSEUDO),"invalid clean pseudo budget")
    R.tool_version(unsquash,"unsquashfs")
    need(Path(shutil.which("unsquashfs") or "/nonexistent").resolve(strict=True)==Path(unsquash).resolve(strict=True),
        "sealed checker must see same reviewed unsquashfs")
    reviewed=checked(seal_receipt,seal_sha)
    need(reviewed.get("scope")==SEAL_SCOPE and set(reviewed.get("installed",{}))=={"bananads","kyuhachi","easyrpg"}
         and set(reviewed.get("inert",{}))=={"gbads","duckstation"},"not exact existing five-SA sealed result")
    src=work/"source"
    module=runpy.run_path(str(src/"tools/duolite/public-rootfs-metadata-witness.py"))
    info,lock,rights,locksha=module["integrated_bound"](work)
    need(module["integrated_mode"](work) and (src/"buildroot/board/duolite/RELEASE").read_text().strip()==version,
         "exact source admission/current release missing")
    # Repeat only static sealed verification against actual existing outputs,
    # source/archive/legal receipt, no builds, execution or network.
    actual=subprocess.run([sys.executable,"-B",str(src/"tools/duolite/five-sa-integrated-sealed.py"),str(work)],
                          capture_output=True,text=True,check=True,timeout=1800)
    lines=[x[len("SA_INTEGRATED_SEALED_ROOT "):] for x in actual.stdout.splitlines() if x.startswith("SA_INTEGRATED_SEALED_ROOT ")]
    need(len(lines)==1 and json.loads(lines[0])==reviewed,"actual repeated sealed result differs from reviewed receipt")
    root,kernel,dtb,kcfg=current_assets(work)
    need(identity(root)=={"bytes":reviewed["rootfs_bytes"],"sha256":reviewed["rootfs_sha256"]},"wrong actual clean root")
    p,psha=policy()
    need(shutil.disk_usage(out.parent).free>=pseudo_limit+B["MAX_MODULE_PSEUDO"]+32*1024**2,"insufficient clean review workspace")
    with tempfile.TemporaryDirectory(prefix=".current-clean-review-",dir=out.parent) as tmp:
        t=Path(tmp);R.export_pseudo(unsquash,root,t/"clean.pf",pseudo_limit)
        base=R.Pseudo(t/"clean.pf");req,_=R.verify_clean(base,p,version)
        need(base.read(B["OLD"])==B["OLD_CONTENT"] and base.entries[B["OLD"]][2:5]==(0o644,0,0),
            "owner-clean marker missing")
        modules=B["module_inventory"](root,unsquash,t)
        need(identity(root)=={"bytes":reviewed["rootfs_bytes"],"sha256":reviewed["rootfs_sha256"]},"clean root changed")
        manifest={"format":R.FORMAT,"family":R.FAMILY,"version":version,
                  "clean_sha256":R.digest(root),"clean_bytes":root.stat().st_size,
                  "clean_pseudo_limit":pseudo_limit,"root_limit":R.MAX_SLOT,
                  "owner_sha256":p["owner_sha256"],"owner_bytes":p["owner_bytes"]}
        stage=t/"proof";stage.mkdir(mode=0o700)
        manifest_path=stage/"manifest.json";manifest_path.write_text(json.dumps(manifest,sort_keys=True,indent=2)+"\n")
        proof={"format":FORMAT,"family":R.FAMILY,"version":version,"source":info,
              "integrated_lock_sha256":locksha,"sealed_receipt_sha256":seal_sha,
              "manifest_sha256":R.digest(manifest_path),"owner_policy_sha256":psha,
              "clean":identity(root),"boot_assets":{V.KERNEL:identity(kernel),V.DTB:identity(dtb)},
              "kernel_release":B["KERNEL_RELEASE"],"kernel_config_sha256":R.digest(kcfg),
              "kernel_extra_firmware_empty":True,"modules":modules,"excluded_firmware_paths":len(req),
              "private_owner_local_only":True,"physical_boot_verified":False,
              "ota_enabled":False,"public_distribution_approved":False}
        (stage/"witness.json").write_text(json.dumps(proof,sort_keys=True,indent=2)+"\n")
        need(not os.path.lexists(out),"review output appeared");stage.rename(out)
    print("Current clean kernel/DTB/module receipt recorded. No artifact transfer or boot approval.")
def validate(witness,manifest,manifest_sha,psha):
    version=exact_version()
    need(witness.get("format")==FORMAT and witness.get("version")==manifest["version"]==version and
         witness.get("family")==manifest["family"]==R.FAMILY and witness.get("manifest_sha256")==manifest_sha and
         witness.get("owner_policy_sha256")==psha and
         witness.get("clean")=={"sha256":manifest["clean_sha256"],"bytes":manifest["clean_bytes"]} and
         witness.get("kernel_release")==B["KERNEL_RELEASE"] and witness.get("kernel_extra_firmware_empty") is True and
         witness.get("excluded_firmware_paths")==17 and witness.get("private_owner_local_only") is True and
         all(witness.get(x)is False for x in ("physical_boot_verified","ota_enabled","public_distribution_approved")),
         "wrong current owner-clean component receipt")
    s=witness.get("source",{});need(s.get("repository")=="dj5927/BananaLinux-Duo" and
         all(re.fullmatch("[0-9a-f]{40}",s.get(k,"")) for k in ("commit","tree")) and
         all(R.hexhash(witness.get(k)) for k in ("integrated_lock_sha256","sealed_receipt_sha256","kernel_config_sha256")) and
         R.hexhash(s.get("source_inventory_sha256")),"incomplete exact source identity")
    need(set(witness.get("boot_assets",{}))=={V.KERNEL,V.DTB},"wrong clean boot asset set")
    for item in witness["boot_assets"].values():
        need(type(item)is dict and set(item)=={"bytes","sha256"} and
             R.integer(item["bytes"],1,128*1024**2) and R.hexhash(item["sha256"]),"invalid boot asset identity")
    m=witness.get("modules",{})
    need(m.get("kernel_release")==B["KERNEL_RELEASE"] and R.integer(m.get("module_count"),1,100000) and
         R.integer(m.get("entry_count"),m["module_count"],100000) and R.hexhash(m.get("sha256")),"invalid module inventory")
def write_gpt(out,ids,disk):
    """Generate exact independent Lite GPT, no existing boot-sector read."""
    need(len(ids)==3 and len(set(ids+[disk]))==4 and all(x.int for x in ids+[disk]),"invalid new GPT UUIDs")
    total=V.SIZE//V.S;tab=bytearray(128*128)
    for i,(start,count,name,typ,attrs) in enumerate(V.PARTS):
        struct.pack_into("<16s16sQQQ72s",tab,i*128,uuid.UUID(typ).bytes_le,ids[i].bytes_le,
                         start,start+count-1,attrs,name.encode("utf-16le"))
    arr_crc=zlib.crc32(tab)
    m=bytearray(V.S);m[440:444]=disk.bytes_le[:4]
    struct.pack_into("<B3sB3sII",m,446,0,b"\x00\x02\x00",0xee,b"\xff\xff\xff",1,min(total-1,0xffffffff))
    m[510:512]=b"\x55\xaa"
    out.seek(0);out.write(m)
    for pos,other,at in ((1,total-1,2),(total-1,1,total-33)):
        h=bytearray(V.S)
        struct.pack_into("<8sIIIIQQQQ16sQIII",h,0,b"EFI PART",65536,92,0,0,pos,other,34,total-34,disk.bytes_le,at,128,128,arr_crc)
        struct.pack_into("<I",h,16,zlib.crc32(h[:92]))
        out.seek(pos*V.S);out.write(h);out.seek(at*V.S);out.write(tab)
def check_boot_tools(mkfs):
    tool=record_file(mkfs)
    r=subprocess.run([str(tool),"--help"],capture_output=True,text=True,timeout=10,check=True)
    need(re.search(r"(?m)^mkfs\.fat 4\.2(?:\s|$)",r.stdout),"unqualified FAT16 host tool")
    need(re.search(rb"(?m)^mtools \(GNU mtools\) 4\.0\.48(?:\s|$)",V.run("mtools","-V")),"unqualified mtools version")
def fresh_boot(boot,kernel,dtb,bls,mkfs):
    check_boot_tools(mkfs)
    size=V.PARTS[0][1]*V.S
    with boot.open("xb") as f:f.truncate(size)
    # Same actual known-good FAT16 profile; a new regular file only.
    V.run(mkfs,"-a","-F","16","-S","512","-s","8","-R","8","-r","512","-n","BANANA-BOOT",boot)
    for directory in ("dtbs","dtbs/qcom","loader","loader/entries"):
        V.run("mmd","-i",boot,"::/"+directory)
    for path,name in ((kernel,V.KERNEL),(dtb,V.DTB),(bls,V.BLS)):
        V.run("mcopy","-i",boot,path,"::/"+name)
    need(boot.stat().st_size==size,"fresh FAT size changed")
def assemble(root,kernel,dtb,packed,work,mkfs):
    # This function composes only regular files. Caller supplies fully
    # reconstructed current owner root with immutable test-only marker.
    root,kernel,dtb=map(record_file,(root,kernel,dtb))
    need(root.stat().st_size<=R.MAX_SLOT,"root exceeds Lite A/B slot")
    R.image_info(root);boot_headers(kernel,dtb)
    ids=[uuid.uuid4() for _ in V.PARTS];disk=uuid.uuid4()
    bls=work/"banana.conf";bls.write_text((V.HERE/"banana.conf").read_text().replace("@DUO_ROOT_A@",str(ids[1])))
    boot=work/"boot.vfat";fresh_boot(boot,kernel,dtb,bls,mkfs)
    raw=work/"new-test.raw"
    with raw.open("xb+") as f:
        f.truncate(V.SIZE);write_gpt(f,ids,disk)
        B["sparse_copy"](boot,f,V.PARTS[0][0]*V.S,0,boot.stat().st_size)
        for part in V.PARTS[1:]:B["sparse_copy"](root,f,part[0]*V.S,0,root.stat().st_size)
        f.truncate(V.SIZE)
    with V.local(raw) as f:
        need(V.layout(f)==ids and all(V.zero_extent(f,p[0]*V.S+root.stat().st_size,(p[0]+p[1])*V.S) for p in V.PARTS[1:]),
             "new GPT or root tail mismatch")
    w=work/"boot-check";w.mkdir()
    observed=V.verify_boot(raw,ids,w)
    need(observed=={V.KERNEL:identity(kernel),V.DTB:identity(dtb),V.BLS:identity(bls)},"fresh FAT boot bytes differ")
    ab=V.check_pairs(raw,root)
    with raw.open("rb") as f,packed.open("xb") as target:
        with gzip.GzipFile(fileobj=target,mode="wb",mtime=0,compresslevel=3,filename="") as g:
            shutil.copyfileobj(f,g,V.CHUNK)
    V.check_gzip(raw,packed)
    return {"raw_bytes":V.SIZE,"raw_sha256":R.digest(raw),"gzip":identity(packed),"boot":observed,
            "ab":ab,"new_gpt":True,"no_precreated_data_partition":True,"no_donor_boot_bytes":True}
def build(witness_path,witness_sha,manifest_path,manifest_sha,clean,kernel,dtb,owner,out,unsquash,mksquash,mkfs,policy_sha):
    exact_version();p,psha=policy()
    need(psha==policy_sha,"independent owner firmware policy approval required")
    w=checked(witness_path,witness_sha,65536);m=R.load_manifest(record_file(manifest_path),manifest_sha,VERSION)
    validate(w,m,manifest_sha,psha) # fail before opening owner bytes
    clean,kernel,dtb=map(record_file,(clean,kernel,dtb))
    need(identity(clean)==w["clean"] and identity(kernel)==w["boot_assets"][V.KERNEL] and identity(dtb)==w["boot_assets"][V.DTB],
        "clean root/kernel/DTB not exact current build witness")
    boot_headers(kernel,dtb);out=B["fresh_dir"](out)
    R.tool_version(unsquash,"unsquashfs");R.tool_version(mksquash,"mksquashfs")
    owner=record_file(owner)
    need(identity(owner)=={"bytes":p["owner_bytes"],"sha256":p["owner_sha256"]},"not exact authorized local alpha6 compact root")
    cap=R.MAX_HEADER+sum(x["bytes"] for x in p["firmware"]);limit=m["clean_pseudo_limit"]+cap
    need(limit<=R.MAX_PSEUDO and shutil.disk_usage(out.parent).free>=4*limit+2*V.SIZE+2*R.MAX_SLOT+64*1024**2,
         "insufficient bounded owner-local workspace")
    with tempfile.TemporaryDirectory(prefix=".current-owner-sd-",dir=out.parent) as tmp:
        work=Path(tmp);need(B["module_inventory"](clean,unsquash,work)==w["modules"],"clean module inventory mismatch")
        reconstructed=work/"root";R.reconstruct(m,clean,owner,reconstructed,unsquash,mksquash,p,VERSION)
        test_root=work/"current-owner-test.squashfs";marker=work/"marker";marker.mkdir()
        B["switch_marker"](reconstructed/"rootfs.owner-local.squashfs",test_root,marker,limit,m["root_limit"],unsquash,mksquash,VERSION)
        need(B["module_inventory"](test_root,unsquash,work)==w["modules"],"owner merge changed actual current modules")
        stage=work/"private-output";stage.mkdir(mode=0o700)
        proof=assemble(test_root,kernel,dtb,stage/"banana-duolite-owner-local-beta3.img.gz",work,mkfs)
        need(identity(clean)==w["clean"] and identity(kernel)==w["boot_assets"][V.KERNEL] and
             identity(dtb)==w["boot_assets"][V.DTB] and identity(owner)=={"bytes":p["owner_bytes"],"sha256":p["owner_sha256"]},"source changed during assembly")
        proof.update({"format":"duolite-current-private-owner-sd-v1","version":VERSION,"witness_sha256":witness_sha,
                      "manifest_sha256":manifest_sha,"source":w["source"],"modules":w["modules"],
                      "owner_local_test_marker":B["NEW"],"physical_boot_verified":False,"ota_enabled":False,
                      "public_distribution_approved":False})
        (stage/"receipt.json").write_text(json.dumps(proof,sort_keys=True,indent=2)+"\n")
        (stage/"PRIVATE-OWNER-ONLY.txt").write_text("Owner-local firmware. Never upload or distribute. Expendable external SD only. No OTA or physical boot proof.\n")
        need(not os.path.lexists(out),"owner output appeared");stage.rename(out)
    print("Private Beta3 SD candidate verified offline with current source-built boot assets; no physical or OTA claim.")
if __name__=="__main__":
    a=argparse.ArgumentParser();sub=a.add_subparsers(dest="command",required=True)
    r=sub.add_parser("record")
    for n in ("work","seal-receipt","out","unsquashfs"):r.add_argument("--"+n,type=Path,required=True)
    r.add_argument("--approved-seal-sha256",required=True);r.add_argument("--pseudo-limit",type=int,required=True)
    b=sub.add_parser("build")
    for n in ("witness","manifest","clean","kernel","dtb","owner","out","unsquashfs","mksquashfs","mkfs-fat"):
        b.add_argument("--"+n,type=Path,required=True)
    for n in ("witness","manifest","owner-policy"):b.add_argument("--approved-"+n+"-sha256",required=True)
    try:
        x=a.parse_args()
        if x.command=="record":record(x.work,x.seal_receipt,x.approved_seal_sha256,x.out,x.unsquashfs,x.pseudo_limit)
        else:build(x.witness,x.approved_witness_sha256,x.manifest,x.approved_manifest_sha256,x.clean,x.kernel,x.dtb,x.owner,x.out,x.unsquashfs,x.mksquashfs,x.mkfs_fat,x.approved_owner_policy_sha256)
    except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError) as e:sys.exit("REFUSED: "+str(e))
