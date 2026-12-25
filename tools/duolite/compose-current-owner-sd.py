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
SA_TEST=runpy.run_path(str(HERE/"owner-local-sa-test.py"))
EXPANDED=runpy.run_path(str(HERE/"owner-local-expanded-sa-test.py"))
VERSION=(HERE.parents[1]/"buildroot/board/duolite/RELEASE").read_text().strip()
FORMAT="duolite-current-clean-boot-witness-v1"
SEAL_SCOPE="integrated sealed nonbootable development root only; no device/runtime/redistribution/OTA"
SEVEN_FORMAT="duolite-current-seven-clean-boot-witness-v1"
SEVEN_SCOPE="sealed nonbootable source-built development root only; no game, lease, driver runtime, firmware or OTA"
SEVEN_REVIEW_FORMAT="duolite-seven-sa-private-owner-composition-review-v1"
SEVEN_REVIEW_SCOPE="owner-local removable SD test only; no runtime admission, OTA activation or redistribution"
SEVEN_ENGINES={"ppsspp-sa202","armsx2","bananads","easyrpg","kyuhachi","gbads","duckstation-legacy"}
GPU_MARK="etc/banana/duolite-gpu-sa-dev-inert"
GPU_MARK_BYTES=b"duolite-gpu-sa-development-no-runtime-v1\n"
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
def check_seven_seal(seal):
    need(set(seal)=={"scope","rootfs_sha256","engines","dynamic_turnip","notice_count"} and
         seal.get("scope")==SEVEN_SCOPE and R.hexhash(seal.get("rootfs_sha256")) and
         seal.get("notice_count")==149 and type(seal.get("engines")) is dict and
         set(seal["engines"])==SEVEN_ENGINES and
         all(type(x) is dict and x.get("execution_admitted") is False for x in seal["engines"].values()),
         "not an exact inert seven-SA sealed development result")
    # The actual sealed verifier checks every engine's ELF + dependency
    # closure, the installed notices and the Turnip ICD/driver closure.
    need(type(seal.get("dynamic_turnip")) is dict and R.hexhash(seal["dynamic_turnip"].get("icd_sha256")) and
         R.hexhash(seal["dynamic_turnip"].get("driver_sha256")),"missing exact sealed Turnip identity")

def expected_seven_review(w):
    """Exact inputs the independent private composition reviewer must bind.

    This describes the required schema, never writes/approves a review.
    Public source/license/build gates remain development-only.
    """
    return {"format":SEVEN_REVIEW_FORMAT,"scope":SEVEN_REVIEW_SCOPE,"family":R.FAMILY,
            "version":w["version"],"source":w["source"],"integrated_lock_sha256":w["integrated_lock_sha256"],
            "sealed_receipt_sha256":w["sealed_receipt_sha256"],"owner_policy_sha256":w["owner_policy_sha256"],
            "clean":w["clean"],"boot_assets":w["boot_assets"],"kernel_config_sha256":w["kernel_config_sha256"],
            "private_owner_sd_approved":True,"gpu_runtime_admitted":False,"physical_boot_verified":False,
            "ota_enabled":False,"public_distribution_approved":False}

def check_seven_review(w,review,review_sha):
    # Dict equality alone would treat 1 as True and 0 as False; require
    # real booleans for every approval/nonapproval flag.
    need(type(review) is dict and R.hexhash(review_sha) and review_sha==w.get("seven_owner_review_sha256") and
         review.get("private_owner_sd_approved") is True and
         all(review.get(k) is False for k in ("gpu_runtime_admitted","physical_boot_verified","ota_enabled","public_distribution_approved")) and
         review==expected_seven_review(w),"independently approved exact private seven-SA composition review required")

def seven_source(work,src,approval):
    # Use the running trusted composer checkout to verify staged source
    # bytes before importing or executing any code from the build work.
    gate=runpy.run_path(str(HERE/"gpu-sa-seven-gate.py"))
    module=gate["M"]
    info=module["verify_source"](work)
    locksha=R.digest(record_file(src/gate["LOCK"]))
    need(approval.get("source")==info and approval.get("integrated_lock_sha256")==locksha,
         "private seven-SA review does not bind this staged source/lock")
    need(module["git"](work/"buildroot","rev-parse","HEAD").decode().strip()==gate["g"]["BUILDROOT"] and
         not module["git"](work/"buildroot","status","--porcelain","--untracked-files=no").strip(),
         "actual Buildroot source pin or tracked bytes changed")
    # Repeat immutable source/rights/graph, archive closure and exact
    # extra private notice checks. No build, download or new admission.
    lock,rights=gate["admission"](work)
    gate["downloads"](work)
    gate["additional_private_notices"](work,rights)
    need(module["verify_source"](work)==info and R.digest(record_file(src/gate["LOCK"]))==locksha,
         "staged source/lock changed during private verification")
    return info,locksha

def record(work,seal_receipt,seal_sha,out,unsquash,pseudo_limit,seven_review_path=None,seven_review_sha=None):
    version=exact_version()
    work=Path(work).resolve(strict=True);out=B["fresh_dir"](out)
    need(R.integer(pseudo_limit,4096,R.MAX_PSEUDO),"invalid clean pseudo budget")
    R.tool_version(unsquash,"unsquashfs")
    need(Path(shutil.which("unsquashfs") or "/nonexistent").resolve(strict=True)==Path(unsquash).resolve(strict=True),
        "sealed checker must see same reviewed unsquashfs")
    reviewed=checked(seal_receipt,seal_sha)
    src=work/"source"
    seven=reviewed.get("scope")==SEVEN_SCOPE
    if seven:
        check_seven_seal(reviewed)
        need(seven_review_path is not None and seven_review_sha is not None,"seven-SA owner SD requires a separate private composition review")
        approval=checked(seven_review_path,seven_review_sha,65536)
        info,locksha=seven_source(work,src,approval)
        verifier="gpu-sa-integrated-sealed.py";prefix="GPU_SA_SEALED_RESULT "
    else:
        need(seven_review_path is None and seven_review_sha is None,"seven-SA review cannot authorize a five-SA result")
        need(reviewed.get("scope")==SEAL_SCOPE and set(reviewed.get("installed",{}))=={"bananads","kyuhachi","easyrpg"}
             and set(reviewed.get("inert",{}))=={"gbads","duckstation"},"not exact existing five-SA sealed result")
        module=runpy.run_path(str(src/"tools/duolite/public-rootfs-metadata-witness.py"))
        info,lock,rights,locksha=module["integrated_bound"](work)
        need(module["integrated_mode"](work),"exact source admission missing")
        verifier="five-sa-integrated-sealed.py";prefix="SA_INTEGRATED_SEALED_ROOT "
    need((src/"buildroot/board/duolite/RELEASE").read_text().strip()==version,"current release missing")
    # Repeat only static sealed verification against actual existing outputs,
    # source/archive/legal receipt, no builds, execution or network.
    actual=subprocess.run([sys.executable,"-B",str(src/"tools/duolite"/verifier),str(work)],
                          capture_output=True,text=True,check=True,timeout=1800)
    lines=[x[len(prefix):] for x in actual.stdout.splitlines() if x.startswith(prefix)]
    need(len(lines)==1 and json.loads(lines[0])==reviewed,"actual repeated sealed result differs from reviewed receipt")
    root,kernel,dtb,kcfg=current_assets(work)
    clean_id=identity(root)
    need(clean_id["sha256"]==reviewed["rootfs_sha256"] and (seven or clean_id["bytes"]==reviewed["rootfs_bytes"]),"wrong actual clean root")
    p,psha=policy()
    witness_fields={"version":version,"source":info,"integrated_lock_sha256":locksha,"sealed_receipt_sha256":seal_sha,
                    "owner_policy_sha256":psha,"clean":clean_id,"boot_assets":{V.KERNEL:identity(kernel),V.DTB:identity(dtb)},
                    "kernel_config_sha256":R.digest(kcfg)}
    if seven:
        witness_fields.update({"seven_owner_review_sha256":seven_review_sha,"gpu_dev_inert":True})
        check_seven_review(witness_fields,approval,seven_review_sha)
    need(shutil.disk_usage(out.parent).free>=pseudo_limit+B["MAX_MODULE_PSEUDO"]+32*1024**2,"insufficient clean review workspace")
    with tempfile.TemporaryDirectory(prefix=".current-clean-review-",dir=out.parent) as tmp:
        t=Path(tmp);R.export_pseudo(unsquash,root,t/"clean.pf",pseudo_limit)
        base=R.Pseudo(t/"clean.pf");req,_=R.verify_clean(base,p,version)
        need(base.read(B["OLD"])==B["OLD_CONTENT"] and base.entries[B["OLD"]][2:5]==(0o644,0,0),
            "owner-clean marker missing")
        if seven:
            need(base.read(GPU_MARK)==GPU_MARK_BYTES and base.entries[GPU_MARK][2:5]==(0o644,0,0),"GPU development inert marker missing")
        modules=B["module_inventory"](root,unsquash,t)
        need(identity(root)==clean_id and {V.KERNEL:identity(kernel),V.DTB:identity(dtb)}==witness_fields["boot_assets"] and R.digest(kcfg)==witness_fields["kernel_config_sha256"],"clean root/boot changed")
        manifest={"format":R.FORMAT,"family":R.FAMILY,"version":version,
                  "clean_sha256":R.digest(root),"clean_bytes":root.stat().st_size,
                  "clean_pseudo_limit":pseudo_limit,"root_limit":R.MAX_SLOT,
                  "owner_sha256":p["owner_sha256"],"owner_bytes":p["owner_bytes"]}
        stage=t/"proof";stage.mkdir(mode=0o700)
        manifest_path=stage/"manifest.json";manifest_path.write_text(json.dumps(manifest,sort_keys=True,indent=2)+"\n")
        proof={**witness_fields,"format":SEVEN_FORMAT if seven else FORMAT,"family":R.FAMILY,
              "manifest_sha256":R.digest(manifest_path),
              "kernel_release":B["KERNEL_RELEASE"],
              "kernel_extra_firmware_empty":True,"modules":modules,"excluded_firmware_paths":len(req),
              "private_owner_local_only":True,"physical_boot_verified":False,
              "ota_enabled":False,"public_distribution_approved":False}
        (stage/"witness.json").write_text(json.dumps(proof,sort_keys=True,indent=2)+"\n")
        need(not os.path.lexists(out),"review output appeared");stage.rename(out)
    print("Current clean kernel/DTB/module receipt recorded. No artifact transfer or boot approval.")
def validate(witness,manifest,manifest_sha,psha,review=None,review_sha=None):
    version=exact_version()
    seven=witness.get("format")==SEVEN_FORMAT
    need(witness.get("format") in (FORMAT,SEVEN_FORMAT) and witness.get("version")==manifest["version"]==version and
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
    if seven:
        need(witness.get("gpu_dev_inert") is True,"seven-SA GPU development inert witness missing")
        check_seven_review(witness,review,review_sha)
    else:
        need(review is None and review_sha is None and "seven_owner_review_sha256" not in witness and "gpu_dev_inert" not in witness,
             "seven-SA witness/review cannot be used in the five-SA lane")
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
def build(witness_path,witness_sha,manifest_path,manifest_sha,clean,kernel,dtb,owner,out,unsquash,mksquash,mkfs,policy_sha,seven_review_path=None,seven_review_sha=None,sa_test_review_path=None,sa_test_review_sha=None,sa_components_path=None,sa_components_sha=None,sa_components_root=None,expanded_path=None,expanded_sha=None,expanded_root=None,expanded_review_path=None,expanded_review_sha=None,expanded_root_only=False):
    exact_version();p,psha=policy()
    need(psha==policy_sha,"independent owner firmware policy approval required")
    w=checked(witness_path,witness_sha,65536);m=R.load_manifest(record_file(manifest_path),manifest_sha,VERSION)
    seven=w.get("format")==SEVEN_FORMAT
    need((seven_review_path is not None)==(seven_review_sha is not None),"seven-SA review path and approval SHA must be paired")
    approval=checked(seven_review_path,seven_review_sha,65536) if seven_review_path is not None else None
    validate(w,m,manifest_sha,psha,approval,seven_review_sha) # fail before opening owner bytes
    need((sa_test_review_path is not None)==(sa_test_review_sha is not None),"SA test review path and digest must be paired")
    sa_test=sa_test_review_path is not None
    components=None
    present=sum(x is not None for x in (sa_components_path,sa_components_sha,sa_components_root))
    need(present in (0,3) and (not present or sa_test),"component manifest/digest/root require explicit private SA review")
    if sa_test:
        need(seven,"owner SA test requires independently reviewed seven-SA development root")
        SA_TEST["verify_review"](w,seven_review_sha,checked(sa_test_review_path,sa_test_review_sha,65536),sa_components_sha)
        if present:
            components=SA_TEST["load_components"](w,checked(sa_components_path,sa_components_sha,65536),sa_components_root)
    expanded_count=sum(x is not None for x in (expanded_path,expanded_sha,expanded_root,expanded_review_path,expanded_review_sha))
    need(expanded_count in (0,5) and (not expanded_count or (sa_test and present==3)),
         "expanded test requires exact original private review plus separately approved expanded manifest/root/review")
    need(bool(expanded_count)==bool(expanded_root_only),
         "expanded first build must be an unprofiled root-only candidate; separately review signed owner profile before SD assembly")
    expanded_manifest=None;expanded=None;expanded_size=0
    if expanded_count:
        expanded_manifest=checked(expanded_path,expanded_sha,4*1024**2)
        EXPANDED["verify_review"](w,sa_components_sha,expanded_sha,expanded_manifest,
                                   checked(expanded_review_path,expanded_review_sha,65536))
        expanded,expanded_size=EXPANDED["load"](w,sa_components_sha,expanded_manifest,expanded_root)
    clean,kernel,dtb=map(record_file,(clean,kernel,dtb))
    need(identity(clean)==w["clean"] and identity(kernel)==w["boot_assets"][V.KERNEL] and identity(dtb)==w["boot_assets"][V.DTB],
        "clean root/kernel/DTB not exact current build witness")
    boot_headers(kernel,dtb);out=B["fresh_dir"](out)
    R.tool_version(unsquash,"unsquashfs");R.tool_version(mksquash,"mksquashfs")
    owner=record_file(owner)
    need(identity(owner)=={"bytes":p["owner_bytes"],"sha256":p["owner_sha256"]},"not exact authorized local alpha6 compact root")
    cap=R.MAX_HEADER+sum(x["bytes"] for x in p["firmware"]);limit=m["clean_pseudo_limit"]+cap
    # Reserve the full established cap for the expanded scratch passes, but
    # don't add their payload to the sealed clean manifest's conservative
    # maximum. The expanded switch measures the actual reconstructed input
    # and bounds each subsequent write before it starts.
    reserve=R.MAX_PSEUDO if expanded_count else limit
    need(limit<=R.MAX_PSEUDO and shutil.disk_usage(out.parent).free>=6*reserve+2*V.SIZE+2*R.MAX_SLOT+64*1024**2,
         "insufficient bounded owner-local workspace")
    with tempfile.TemporaryDirectory(prefix=".current-owner-sd-",dir=out.parent) as tmp:
        work=Path(tmp);need(B["module_inventory"](clean,unsquash,work)==w["modules"],"clean module inventory mismatch")
        reconstructed=work/"root";R.reconstruct(m,clean,owner,reconstructed,unsquash,mksquash,p,VERSION)
        test_root=work/"current-owner-test.squashfs";marker=work/"marker";marker.mkdir()
        if expanded_count:
            expanded_budget=EXPANDED["switch"](reconstructed/"rootfs.owner-local.squashfs",test_root,marker,limit,m["root_limit"],
                               unsquash,mksquash,VERSION,components,expanded_manifest,expanded)
        elif sa_test:
            SA_TEST["switch"](reconstructed/"rootfs.owner-local.squashfs",test_root,marker,limit,m["root_limit"],unsquash,mksquash,VERSION,components)
        else:
            B["switch_marker"](reconstructed/"rootfs.owner-local.squashfs",test_root,marker,limit,m["root_limit"],unsquash,mksquash,VERSION)
        need(B["module_inventory"](test_root,unsquash,work)==w["modules"],"owner merge changed actual current modules")
        if seven:
            # Reconstruct and marker-switch already prove every inode except
            # the approved firmware additions and owner-local marker is
            # unchanged; explicitly retain the GPU runtime-denial marker.
            need(V.run(unsquash,"-cat",test_root,GPU_MARK)==GPU_MARK_BYTES,"owner reconstruction lost GPU runtime denial")
        stage=work/"private-output";stage.mkdir(mode=0o700)
        image_name="banana-duolite-owner-local-expanded-test-beta3.img.gz" if expanded_count else "banana-duolite-owner-local-sa-test-beta3.img.gz" if sa_test else ("banana-duolite-owner-local-seven-beta3.img.gz" if seven else "banana-duolite-owner-local-beta3.img.gz")
        if expanded_root_only:
            root_artifact=stage/"rootfs.expanded-unprofiled.squashfs"
            shutil.copyfile(test_root,root_artifact)
            need(identity(root_artifact)==identity(test_root),"expanded root copy mismatch")
            proof={"candidate_root":identity(root_artifact),"boot_assets":{V.KERNEL:identity(kernel),V.DTB:identity(dtb)},
                   "root_only":True,"private_ota_profile_present":False,"no_sd_image":True,
                   "owner_firmware_policy_sha256":psha,"owner_firmware":identity(owner)}
        else:proof=assemble(test_root,kernel,dtb,stage/image_name,work,mkfs)
        need(identity(clean)==w["clean"] and identity(kernel)==w["boot_assets"][V.KERNEL] and
             identity(dtb)==w["boot_assets"][V.DTB] and identity(owner)=={"bytes":p["owner_bytes"],"sha256":p["owner_sha256"]},"source changed during assembly")
        proof.update({"format":"duolite-current-seven-private-owner-sd-v1" if seven else "duolite-current-private-owner-sd-v1","version":VERSION,"witness_sha256":witness_sha,
                      "manifest_sha256":manifest_sha,"source":w["source"],"modules":w["modules"],
                      "owner_local_test_marker":B["NEW"],"physical_boot_verified":False,"ota_enabled":False,
                      "public_distribution_approved":False})
        if seven:proof.update({"seven_owner_review_sha256":seven_review_sha,"gpu_dev_inert":True,"gpu_runtime_admitted":False})
        if sa_test:proof.update({"owner_sa_test_review_sha256":sa_test_review_sha,
            "owner_sa_test_engines":list(SA_TEST["ENGINES"]),"physical_runtime_qualified":False,
            "private_component_manifest_sha256":sa_components_sha,
            "private_component_deltas":{k:v["row"] for k,v in components.items()} if components else {}})
        if expanded_count:
            proof.update({"format":"duolite-current-expanded-unprofiled-root-v1","expanded_test_review_sha256":expanded_review_sha,
                "expanded_manifest_sha256":expanded_sha,"expanded_source_groups":expanded_manifest["groups"],
                "expanded_components":{k:v["row"] for k,v in expanded.items()},"expanded_directories":expanded_manifest["directories"],
                "private_test_routes_enabled":True,"qt_widget":expanded_manifest["qt_widget"],
                "expanded_pseudo_budget":expanded_budget,
                "physical_runtime_qualified":False,"gpu_runtime_admitted":False,
                "ota_enabled":False,"public_distribution_approved":False})
        (stage/"receipt.json").write_text(json.dumps(proof,sort_keys=True,indent=2)+"\n")
        (stage/"PRIVATE-OWNER-ONLY.txt").write_text("Owner-local firmware. Never upload or distribute. Expendable external SD only. No OTA or physical boot proof.\n")
        need(not os.path.lexists(out),"owner output appeared");stage.rename(out)
    if expanded_root_only:print("Private expanded unprofiled root verified offline; no SD image, key, physical or OTA activation.")
    else:print("Private Beta3 SD candidate verified offline with current source-built boot assets; no physical or OTA claim.")
if __name__=="__main__":
    a=argparse.ArgumentParser();sub=a.add_subparsers(dest="command",required=True)
    r=sub.add_parser("record")
    for n in ("work","seal-receipt","out","unsquashfs"):r.add_argument("--"+n,type=Path,required=True)
    r.add_argument("--approved-seal-sha256",required=True);r.add_argument("--pseudo-limit",type=int,required=True)
    b=sub.add_parser("build")
    for n in ("witness","manifest","clean","kernel","dtb","owner","out","unsquashfs","mksquashfs","mkfs-fat"):
        b.add_argument("--"+n,type=Path,required=True)
    for n in ("witness","manifest","owner-policy"):b.add_argument("--approved-"+n+"-sha256",required=True)
    b.add_argument("--sa-test-review",type=Path);b.add_argument("--approved-sa-test-review-sha256")
    b.add_argument("--sa-test-components",type=Path);b.add_argument("--approved-sa-test-components-sha256");b.add_argument("--sa-test-component-root",type=Path)
    b.add_argument("--expanded-components",type=Path);b.add_argument("--approved-expanded-components-sha256");b.add_argument("--expanded-component-root",type=Path)
    b.add_argument("--expanded-review",type=Path);b.add_argument("--approved-expanded-review-sha256")
    b.add_argument("--expanded-root-only",action="store_true")
    for arg in (r,b):
        arg.add_argument("--seven-review",type=Path);arg.add_argument("--approved-seven-review-sha256")
    try:
        x=a.parse_args()
        if x.command=="record":record(x.work,x.seal_receipt,x.approved_seal_sha256,x.out,x.unsquashfs,x.pseudo_limit,x.seven_review,x.approved_seven_review_sha256)
        else:build(x.witness,x.approved_witness_sha256,x.manifest,x.approved_manifest_sha256,x.clean,x.kernel,x.dtb,x.owner,x.out,x.unsquashfs,x.mksquashfs,x.mkfs_fat,x.approved_owner_policy_sha256,x.seven_review,x.approved_seven_review_sha256,x.sa_test_review,x.approved_sa_test_review_sha256,x.sa_test_components,x.approved_sa_test_components_sha256,x.sa_test_component_root,x.expanded_components,x.approved_expanded_components_sha256,x.expanded_component_root,x.expanded_review,x.approved_expanded_review_sha256,x.expanded_root_only)
    except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError) as e:sys.exit("REFUSED: "+str(e))
