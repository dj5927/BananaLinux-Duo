#!/usr/bin/env python3
"""Assemble/re-read a separately reviewed private profiled Lite root, files only.

No key generation or private-key path, device, public update or release action.
The existing exact 3-partition layout creates its user-data area at first boot.
"""
import argparse,hashlib,json,os,runpy,shutil,subprocess,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/"compose-current-owner-sd.py"))
F=runpy.run_path(str(HERE/"finalize-private-ota-root.py"))
R=C["R"];B=C["B"];V=C["V"];P=F["p"];need=R.require
PROFILE={F["PREFIX"]+n:limit for n,limit in F["PROFILE"].items()}
REVIEW="duolite-private-profiled-owner-sd-review-v1"
RESULT="duolite-private-profiled-owner-sd-result-v1"
IMAGE="banana-duolite-owner-local-private-ota-beta3.img.gz"

def identity(path):return C["identity"](path)
def write(path,obj):
    with path.open("xb") as fp:fp.write(P.canonical(obj))
    return R.digest(path)

def tools(a):
    manifest=C["record_file"](a.host_tools)
    need(R.digest(manifest)==a.host_tools_sha,"reviewed local host-tools manifest mismatch")
    rows={}
    for line in manifest.read_text().splitlines():
        h,name=line.split(None,1);name=Path(name)
        need(name not in rows and R.hexhash(h) and R.digest(C["record_file"](name))==h,"wrong host tool")
        rows[name]=h
    mkfs=C["record_file"](a.mkfs_fat);unsquash=C["record_file"](a.unsquashfs)
    mtools=mkfs.parent/"mtools"
    need(set(rows)=={mkfs,unsquash,mtools,Path("/usr/bin/mksquashfs")},"wrong exact local host tool set")
    for n in ("mcopy","mdir","mmd","mtools"):
        path=Path(shutil.which(n) or "/missing")
        need(path==mkfs.parent/n and path.resolve(strict=True)==mtools,"foreign mtools command")
    R.tool_version(unsquash,"unsquashfs");C["check_boot_tools"](mkfs)
    return {"manifest":identity(manifest),"tools":{str(k):v for k,v in rows.items()}}

def inputs(a):
    need(sys.platform.startswith("linux") and a.ack_supervised_disposable_sd_test,"supervised expendable external SD acknowledgement required")
    version=C["exact_version"]();policy,psha=C["policy"]()
    need(psha==a.owner_policy_sha,"reviewed owner policy mismatch")
    w=C["checked"](a.witness,a.witness_sha,65536)
    m=R.load_manifest(C["record_file"](a.manifest),a.manifest_sha,version)
    seven=C["checked"](a.seven_review,a.seven_review_sha,65536);C["validate"](w,m,a.manifest_sha,psha,seven,a.seven_review_sha)
    clean,kernel,dtb,owner,old,root=map(C["record_file"],(a.clean,a.kernel,a.dtb,a.owner,a.stage1_root,a.root))
    owner_id={"bytes":policy["owner_bytes"],"sha256":policy["owner_sha256"]}
    boot={V.KERNEL:identity(kernel),V.DTB:identity(dtb)}
    need(identity(clean)==w["clean"] and boot==w["boot_assets"] and identity(owner)==owner_id,"wrong original clean/owner/boot bytes")
    C["boot_headers"](kernel,dtb)
    b=C["checked"](a.stage1_receipt,a.stage1_receipt_sha,8*1024**2);bi=identity(old);ri=identity(root)
    need(old!=root and bi!=ri and bi["bytes"]<=R.MAX_SLOT and ri["bytes"]<=R.MAX_SLOT
         and R.image_info(old)==R.image_info(root),"invalid distinct profiled root or slot/profile drift")
    need(b.get("format")=="duolite-current-expanded-unprofiled-root-v1" and b.get("version")==version and
         b.get("candidate_root")==bi and b.get("source")==w["source"] and b.get("witness_sha256")==a.witness_sha and
         b.get("manifest_sha256")==a.manifest_sha and b.get("owner_firmware_policy_sha256")==psha and
         b.get("owner_firmware")==owner_id and b.get("boot_assets")==boot and b.get("modules")==w["modules"] and
         b.get("seven_owner_review_sha256")==a.seven_review_sha and all(b.get(k) is True for k in
         ("root_only","no_sd_image","private_test_routes_enabled","gpu_dev_inert")) and all(b.get(k) is False for k in
         ("private_ota_profile_present","ota_enabled","physical_boot_verified","physical_runtime_qualified","public_distribution_approved","gpu_runtime_admitted")),
         "wrong exact Stage1-B readback provenance")
    marker=C["checked"](a.marker_proof,a.marker_proof_sha,65536)
    probe=C["checked"](a.probe,a.probe_sha,2*1024**2)
    need(marker.get("format")=="duolite-private-qt-widget-marker-only-result-v1" and marker.get("after")==bi and
         marker.get("after_receipt_sha256")==a.stage1_receipt_sha and marker.get("probe_sha256")==a.probe_sha and
         marker.get("only_exact_marker_added") is True and marker.get("exact_added_path")==C["EXPANDED"]["QT_WIDGET_MARKER"] and
         marker.get("after_inodes")==marker.get("before_inodes",0)+1 and marker.get("physical_runtime_qualified") is False and
         marker.get("public_distribution_approved") is False and b.get("qt_widget")=={"enabled":True,"probe_sha256":a.probe_sha,
         "candidate_sha256":marker.get("before",{}).get("sha256")} and probe.get("candidate")==marker.get("before") and
         probe.get("actual_three_exit_codes")==[0,0,0] and probe.get("actual_qpa_trace") is True and
         probe.get("physical_scanout_qualified") is False and probe.get("physical_input_qualified") is False and
         probe.get("actual_device_open_attempts") is False and probe.get("distribution_approved") is False,"wrong actual Qt marker/probe proof")
    f=C["checked"](a.stage2_receipt,a.stage2_receipt_sha,65536)
    fr=C["checked"](a.stage2_review,a.stage2_review_sha,65536)
    shared={"board":P.BOARD,"family":P.FAMILY,"layout":P.LAYOUT,"mode":P.MODE,"release":version}
    need(f.get("schema")==F["RESULT"] and fr.get("schema")==F["REVIEW"] and
         all(f.get(k)==v and fr.get(k)==v for k,v in shared.items()) and f.get("candidate_root")==ri and
         f.get("stage1_root")==bi and fr.get("candidate_root")==bi and f.get("review_sha256")==a.stage2_review_sha and
         all(f.get(k)==v and fr.get(k)==v for k,v in {"stage1_receipt_sha256":a.stage1_receipt_sha,
         "source_receipt_sha256":a.stage1_receipt_sha,"owner_firmware_receipt_sha256":psha}.items()) and
         f.get("profile")==fr.get("profile") and set(f.get("profile",{}))==set(PROFILE) and
         f.get("all_original_entries_verified")==marker["after_inodes"] and
         all(f.get(k) is True for k in ("private_owner_local_only","owner_supervised_test_only")) and
         all(f.get(k) is False for k in ("public_ota_enabled","public_distribution_approved","physical_boot_verified","physical_rollback_verified")) and
         all(fr.get(k) is True for k in ("owner_supervised_test_only","backup_disposable_external_sd_confirmed")) and
         all(fr.get(k) is False for k in ("public_distribution_approved","physical_boot_verified","physical_rollback_verified")),
         "wrong independently finalized private profile/receipt")
    cap=fr.get("pseudo_limit")
    need(R.integer(cap,4096,R.MAX_PSEUDO-32768),"invalid reviewed profile pseudo limit")
    info={"schema":REVIEW,**shared,"witness_sha256":a.witness_sha,"manifest_sha256":a.manifest_sha,
          "seven_review_sha256":a.seven_review_sha,"owner_firmware_policy_sha256":psha,"owner_firmware":owner_id,
          "clean":w["clean"],"boot_assets":boot,"modules":w["modules"],"stage1_root":bi,
          "stage1_receipt_sha256":a.stage1_receipt_sha,"qt_marker_proof_sha256":a.marker_proof_sha,"qt_probe_sha256":a.probe_sha,
          "stage2_root":ri,"stage2_receipt_sha256":a.stage2_receipt_sha,"stage2_review_sha256":a.stage2_review_sha,
          "profile":f["profile"],"pseudo_limit":cap+32768,"host_tools":tools(a),"raw_bytes":V.SIZE,"root_slot_bytes":R.MAX_SLOT,
          "owner_supervised_test_only":True,"backup_disposable_external_sd_confirmed":True,
          "public_ota_enabled":False,"public_distribution_approved":False,"physical_boot_verified":False,"physical_rollback_verified":False}
    return info,f

def profile_delta(before,after,info,receipt,work):
    F["check_unprofiled"](before,info["release"])
    a,b=before.semantics(),after.semantics()
    need(set(b)==set(a)|set(PROFILE) and not set(PROFILE)&set(a) and
         all(b[k]==v for k,v in a.items()) and before.attrs==after.attrs,"profiled root changes original packed files or metadata")
    need(len(a)==receipt["all_original_entries_verified"] and len(before.attrs)==receipt["all_original_xattrs_verified"],
         "finalizer inode or xattr count differs")
    values={}
    for path,cap in PROFILE.items():
        r=after.entries[path];raw=after.read(path,cap)
        need(r[0]=="R" and r[2:5]==(0o444,0,0) and r[7]==0 and
             info["profile"][path]=={"bytes":len(raw),"sha256":P.sha(raw),"mode":"0444","uid":0,"gid":0},"wrong exact public profile bytes")
        values[path]=raw
    identity=P.immutable_identity(values["etc/banana/private-ota-identity.json"])
    key=values["etc/banana/private-ota-public.pem"]
    need(key.startswith(b"-----BEGIN PUBLIC KEY-----\n") and key.endswith(b"-----END PUBLIC KEY-----\n") and
         identity["release"]==info["release"] and identity["source_receipt_sha256"]==info["stage1_receipt_sha256"] and
         identity["owner_firmware_receipt_sha256"]==info["owner_firmware_policy_sha256"] and
         P.key_fingerprint(key,work)==identity["key_sha256"] and values["etc/banana/private-ota-enabled"]==P.MARKER,
         "not exact reviewed owner public profile")
    return {"before_inodes":len(a),"after_inodes":len(b),"original_xattrs":len(before.attrs),
            "only_exact_three_public_profile_additions":True,"public_marker_absent":True,"private_signing_key_included":False}

def check_profile(a,info,receipt,work):
    cap=info["pseudo_limit"]
    R.export_pseudo(a.unsquashfs,a.stage1_root,work/"stage1.pf",cap)
    R.export_pseudo(a.unsquashfs,a.root,work/"stage2.pf",cap)
    proof=profile_delta(R.Pseudo(work/"stage1.pf"),R.Pseudo(work/"stage2.pf"),info,receipt,work)
    need(B["module_inventory"](a.root,a.unsquashfs,work)==info["modules"],"profiled root kernel modules differ")
    return proof

def run(a):
    info,receipt=inputs(a)
    out=B["fresh_dir"](a.out)
    if a.command=="review-template":
        print("Independent approval of exact prospective review required:",write(out,info));return
    got=C["checked"](a.review,a.review_sha,65536)
    need(got==info,"independent review does not bind exact current inputs")
    need(shutil.disk_usage(out.parent).free>=2*info["pseudo_limit"]+3*V.SIZE+2*R.MAX_SLOT+128*1024**2,
         "insufficient bounded file-only scratch")
    with tempfile.TemporaryDirectory(prefix=".private-profiled-sd-",dir=out.parent) as tmp:
        work=Path(tmp);profile=check_profile(a,info,receipt,work)
        if a.command=="build":
            stage=work/"result";stage.mkdir(mode=0o700)
            proof=C["assemble"](a.root,a.kernel,a.dtb,stage/IMAGE,work,a.mkfs_fat)
            need(proof["ab"]["sha256"]==info["stage2_root"]["sha256"] and proof["ab"]["squashfs_bytes"]==info["stage2_root"]["bytes"],"wrong profiled A/B roots")
            result={"schema":RESULT,"review_sha256":a.review_sha,"inputs":info,"profile_readback":profile,**proof}
            write(stage/"receipt.json",result)
            (stage/"PRIVATE-OWNER-ONLY.txt").write_text("Private signed local OTA test only. External expendable SD; user data area created on first boot. Never upload or distribute. No private signing key, physical boot or rollback qualification.\n")
            need(inputs(a)[0]==info,"reviewed inputs changed during assembly")
            need(not os.path.lexists(out),"output appeared");stage.rename(out)
            print("PASS private profiled SD regular file assembled and replayed; no device write")
        else:
            result=C["checked"](a.image_receipt,a.image_receipt_sha,65536)
            need(result.get("schema")==RESULT and result.get("review_sha256")==a.review_sha and result.get("inputs")==info and
                 result.get("profile_readback")==profile and identity(a.image)==result.get("gzip"),"wrong exact image/assembly receipt")
            raw,rawsha=V.extract_exact(a.image,result["gzip"]["sha256"],work)
            with V.local(raw) as fd:
                ids=V.layout(fd)
                need(all(V.zero_extent(fd,p[0]*V.S+info["stage2_root"]["bytes"],(p[0]+p[1])*V.S) for p in V.PARTS[1:]),"nonzero root slot tail")
            check=work/"boot-check";check.mkdir()
            boot,ab=V.verify_boot(raw,ids,check),V.check_pairs(raw,a.root)
            need(boot==result["boot"] and ab==result["ab"] and rawsha==result["raw_sha256"] and
                 result["raw_bytes"]==V.SIZE and all(result.get(k) is True for k in ("new_gpt","no_precreated_data_partition","no_donor_boot_bytes")) and
                 inputs(a)[0]==info and identity(a.image)==result["gzip"],"independent image replay differs")
            proof={"schema":"duolite-private-profiled-owner-sd-replay-v1","image":result["gzip"],"raw_sha256":rawsha,
                   "raw_bytes":V.SIZE,"image_receipt_sha256":a.image_receipt_sha,"review_sha256":a.review_sha,"boot":boot,"ab":ab,
                   "profile_readback":profile,"exact_gpt_fat_bls_ab_pass":True,"no_precreated_data_partition":True,
                   "public_ota_enabled":False,"physical_boot_verified":False,"physical_rollback_verified":False,"public_distribution_approved":False}
            print("PASS independent regular image replay:",write(out,proof))

if __name__=="__main__":
    q=argparse.ArgumentParser(description=__doc__);q.add_argument("command",choices=("review-template","build","verify"))
    for n in ("witness","manifest","clean","kernel","dtb","owner","seven-review","stage1-root","stage1-receipt","marker-proof","probe",
              "root","stage2-receipt","stage2-review","host-tools","unsquashfs","mkfs-fat","out"):
        q.add_argument("--"+n,type=Path,required=True)
    for n in ("witness-sha","manifest-sha","owner-policy-sha","seven-review-sha","stage1-receipt-sha","marker-proof-sha","probe-sha",
              "stage2-receipt-sha","stage2-review-sha","host-tools-sha"):q.add_argument("--"+n,required=True)
    q.add_argument("--ack-supervised-disposable-sd-test",action="store_true")
    q.add_argument("--review",type=Path);q.add_argument("--review-sha")
    q.add_argument("--image",type=Path);q.add_argument("--image-receipt",type=Path);q.add_argument("--image-receipt-sha")
    a=q.parse_args()
    if a.command!="review-template" and not (a.review and a.review_sha):q.error("explicit independently approved review required")
    if a.command=="verify" and not (a.image and a.image_receipt and a.image_receipt_sha):q.error("exact verified image and receipt required")
    try:run(a)
    except (OSError,ValueError,KeyError,TypeError,RuntimeError,subprocess.SubprocessError) as e:sys.exit("Private profiled SD refused: "+str(e))
