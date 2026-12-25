#!/usr/bin/env python3
"""Prepare exact private component manifests; never approve or compose an image.

Inputs are an independently enumerated local plan, exact original clean
witness, source Git archive, and reviewed candidate receipts. This helper
copies only enumerated bytes/links into new private staging and exercises
the actual loaders against original packed-root metadata. It intentionally
does not create either review approval, owner firmware, key, root or SD.
"""
import argparse,hashlib,json,os,re,runpy,shutil,stat,subprocess,sys,tarfile,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/"compose-current-owner-sd.py"))
R=C["R"];B=C["B"];SA=C["SA_TEST"];X=C["EXPANDED"];need=R.require
FORMAT="duolite-expanded-manifest-preparation-plan-v2"
SCOPE="prepare exact private component manifests only; independent review required; no root/image/key/runtime approval"
def canonical_file(path,sha,n=None):
    p=R.regular(Path(path))
    need(p.stat().st_nlink==1 and R.hexhash(sha) and R.digest(p)==sha and (n is None or p.stat().st_size==n),"local planned input identity mismatch")
    return p
def write_json(path,obj):
    with path.open("x") as f:json.dump(obj,f,sort_keys=True,indent=2);f.write("\n")
    return R.digest(path)
def archive_bytes(tar,rel,sha,n,mode):
    X["safe_name"](rel)
    need(R.integer(n,1,512*1024),"Git script member size outside source boundary")
    found=[m for m in tar.getmembers() if m.name==rel]
    need(len(found)==1 and found[0].isreg() and found[0].size==n and found[0].mode&0o777==mode,"exact Git source archive member mismatch")
    h=hashlib.sha256()
    with tar.extractfile(found[0]) as f:
        raw=f.read(n+1);h.update(raw)
    need(len(raw)==n and h.hexdigest()==sha,"exact Git source archive bytes mismatch")
    return raw
def stage_file(out,rel,p,row):
    q=out/rel;need(not os.path.lexists(q),"duplicate staged output path")
    q.parent.mkdir(parents=True,exist_ok=True)
    if row["kind"]=="file":
        need(p.is_file() and p.resolve(strict=True)==p and p.stat().st_nlink==1 and X["file_info"](p)==row,"planned file mode/hash/bytes differs")
        with p.open("rb") as f,q.open("xb") as g:
            need(R.hash_stream(f,row["bytes"],g)==row["sha256"] and not f.read(1),"planned staged file changed")
        q.chmod(row["mode"])
        need(X["file_info"](q)==row,"staged file readback differs")
    else:
        need(p.is_symlink() and p.parent.resolve(strict=True)==p.parent and os.readlink(p)==row["target"] and stat.S_IMODE(p.lstat().st_mode)==0o777,"planned target link differs")
        X["safe_link"](rel,row["target"]);q.symlink_to(row["target"])
def widget_probe(plan,base,expanded,group_meta,dirs):
    """Activation is only the independently reviewed marker delta after the
    real fixed three-child QEMU probe on the previous packed inert Stage1."""
    probe=plan["qt_widget_probe"];marker=X["QT_WIDGET_MARKER"]
    if probe is None:
        need(marker not in expanded,"inert first candidate may not contain Qt Widget marker")
        return {"enabled":False,"probe_sha256":None,"candidate_sha256":None}
    need(type(probe)is dict and set(probe)=={"probe_path","probe_sha256","candidate_path","candidate_sha256",
         "candidate_bytes","stage1_receipt_path","stage1_receipt_sha256"},"invalid exact Qt activation input")
    need(marker in expanded,"positive Qt proof requires the exact marker delta")
    q=canonical_file(probe["probe_path"],probe["probe_sha256"])
    candidate=canonical_file(probe["candidate_path"],probe["candidate_sha256"],probe["candidate_bytes"])
    oldreceipt=canonical_file(probe["stage1_receipt_path"],probe["stage1_receipt_sha256"])
    previous=C["checked"](oldreceipt,probe["stage1_receipt_sha256"],8*1024**2)
    actual=C["checked"](q,probe["probe_sha256"],2*1024**2)
    candidate_id=C["identity"](candidate)
    need(previous.get("format")=="duolite-current-expanded-unprofiled-root-v1" and previous.get("candidate_root")==candidate_id and
         previous.get("qt_widget")=={"enabled":False,"probe_sha256":None,"candidate_sha256":None} and
         all(previous.get(k) is True for k in ("root_only","no_sd_image")) and
         all(previous.get(k) is False for k in ("private_ota_profile_present","ota_enabled","public_distribution_approved","physical_runtime_qualified")),
         "previous packed Qt candidate is not the exact inert Stage1")
    need(previous.get("private_component_deltas")==base and
         previous.get("expanded_components")=={k:v for k,v in expanded.items() if k!=marker} and
         previous.get("expanded_directories")==dirs,"positive Qt marker must be the sole packed component delta")
    prior_groups=previous.get("expanded_source_groups")
    need(type(prior_groups)is dict and set(prior_groups)==set(group_meta) and
         all(prior_groups[g]==group_meta[g] for g in group_meta if g!="qt-widget-bridge") and
         prior_groups["qt-widget-bridge"]["source_commits"]==group_meta["qt-widget-bridge"]["source_commits"],
         "unrelated reviewed runtime group changed during Qt activation")
    need(type(actual)is dict and actual.get("scope")=="actual fixed target QEMU software compositor/Widget capture only" and
         actual.get("model")=="lite" and actual.get("candidate")==candidate_id and actual.get("geometry")==[1707,960] and
         R.hexhash(actual.get("review_sha256")) and isinstance(actual.get("generation"),str) and
         re.fullmatch(r"[0-9a-f]{32}",actual["generation"]) and actual["generation"]!="0"*32 and
         actual.get("actual_three_exit_codes")==[0,0,0] and all(type(x)is int for x in actual["actual_three_exit_codes"]) and
         actual.get("actual_qpa_trace") is True and all(actual.get(k) is False for k in
            ("actual_device_open_attempts","physical_scanout_qualified","physical_input_qualified","distribution_approved")),
         "Qt Widget proof must be the actual positive fixed Lite nondevice probe")
    fixed={"usr/bin/weston","usr/lib/libweston-14/headless-backend.so","usr/lib/weston/kiosk-shell.so",
           *X["BRIDGE_ELFS"],X["QT_QPA"]}
    need(type(actual.get("artifacts"))is dict and set(actual["artifacts"])==fixed,
         "positive proof must bind exact fixed runtime and Wayland QPA")
    for rel,ident in actual["artifacts"].items():
        row=expanded.get(rel,{}).get("after",{})
        need(row.get("kind")=="file" and ident=={"bytes":row.get("bytes"),"sha256":row.get("sha256")},
             "probe fixed ELF differs from final manifest "+rel)
    observations=actual.get("observations")
    need(type(observations)is list and len(observations)==3,"missing actual capture observations")
    for obs,state,center in zip(observations,("initial","confirm","pointer"),([42,42,42],[245,220,65],[42,42,42])):
        need(type(obs)is dict and obs.get("state")==state and R.hexhash(obs.get("actual_frame_sha256")) and
             obs.get("actual_pixels")==[[24,56,96],[216,40,60],[35,170,90],center],"actual captured bands/input response missing")
    return {"enabled":True,"probe_sha256":probe["probe_sha256"],"candidate_sha256":probe["candidate_sha256"]}

def prepare(a):
    C["exact_version"]()
    w=C["checked"](a.witness,a.witness_sha,65536)
    need(w.get("format")==C["SEVEN_FORMAT"],"not exact seven-SA original witness")
    clean=C["record_file"](a.clean)
    need(C["identity"](clean)==w["clean"],"original clean witness differs")
    m=R.load_manifest(C["record_file"](a.sealed_manifest),a.sealed_manifest_sha,C["VERSION"])
    need(m["clean_sha256"]==w["clean"]["sha256"] and m["clean_bytes"]==w["clean"]["bytes"],"original clean manifest differs")
    plan=C["checked"](a.plan,a.plan_sha,4*1024**2)
    need(type(plan)is dict and set(plan)=={"format","scope","base_source","base_clean","source_archive","base_components","expanded_groups","qt_widget_probe"} and
         plan["format"]==FORMAT and plan["scope"]==SCOPE and plan["base_source"]==w["source"] and plan["base_clean"]==w["clean"],"plan not exact original base")
    ar=plan["source_archive"]
    need(type(ar)is dict and set(ar)=={"path","bytes","sha256","commit"} and
         isinstance(ar["commit"],str) and re.fullmatch(r"[0-9a-f]{40}",ar["commit"]) and R.integer(ar["bytes"],1,256<<20),"missing exact Git archive commit")
    archive=canonical_file(ar["path"],ar["sha256"],ar["bytes"])
    base_rows=plan["base_components"];groups=plan["expanded_groups"]
    need(type(base_rows)is dict and set(base_rows)==set(SA["COMPONENTS"]) and type(groups)is dict and set(groups)==X["GROUPS"],"incomplete component groups")
    out=B["fresh_dir"](a.out);out.mkdir(mode=0o700)
    base_out=out/"base-components";base_out.mkdir(mode=0o700)
    expanded_out=out/"expanded-components";expanded_out.mkdir(mode=0o700)
    R.tool_version(a.unsquashfs,"unsquashfs");R.image_info(clean)
    need(shutil.disk_usage(out).free>=2*m["clean_pseudo_limit"]+768*1024**2,"insufficient private staging space")
    with tempfile.TemporaryDirectory(prefix=".manifest-prepare-",dir=out) as work:
        pseudo=Path(work)/"original-clean.pf"
        R.export_pseudo(a.unsquashfs,clean,pseudo,m["clean_pseudo_limit"])
        old=R.Pseudo(pseudo);R.check_root(old,C["VERSION"])
        base={};expanded={};group_meta={}
        with tarfile.open(archive,"r:") as tar:
            for rel,kind in SA["COMPONENTS"].items():
                row=base_rows[rel]
                fields={"kind","source_commit","sha256","bytes","mode"}
                need(type(row)is dict and row.get("kind")==kind and set(row)==fields|({"source_rel"} if kind=="script" else {"path","receipt","receipt_sha256"}) and
                     isinstance(row["source_commit"],str) and re.fullmatch(r"[0-9a-f]{40}",row["source_commit"]),"invalid exact base plan row "+rel)
                before=X["row_info"](old,rel)
                need(before and before["kind"]=="file" and before["mode"]==row["mode"] and before["sha256"]!=row["sha256"],"base old inode differs or unchanged "+rel)
                q=base_out/rel;q.parent.mkdir(parents=True,exist_ok=True)
                if kind=="script":
                    need(row["source_commit"]==ar["commit"],"script not from exact declared Git archive commit")
                    raw=archive_bytes(tar,row["source_rel"],row["sha256"],row["bytes"],row["mode"])
                    with q.open("xb") as f:f.write(raw)
                    q.chmod(row["mode"])
                else:
                    canonical_file(row["receipt"],row["receipt_sha256"])
                    p=canonical_file(row["path"],row["sha256"],row["bytes"])
                    with p.open("rb") as f,q.open("xb") as g:need(R.hash_stream(f,row["bytes"],g)==row["sha256"] and not f.read(1),"base linked ELF changed while staging")
                    q.chmod(row["mode"])
                need(X["file_info"](q)=={"kind":"file","sha256":row["sha256"],"bytes":row["bytes"],"mode":row["mode"]},"base staged bytes differ")
                base[rel]={"kind":kind,"source_commit":row["source_commit"],"before_sha256":before["sha256"],"after_sha256":row["sha256"],"bytes":row["bytes"],"mode":row["mode"]}
            for group,g in groups.items():
                need(type(g)is dict and set(g)=={"root","receipt","receipt_sha256","source_commits","files"} and type(g["files"])is dict,"invalid planned expanded group")
                canonical_file(g["receipt"],g["receipt_sha256"])
                gr=Path(g["root"])
                need(gr.is_absolute() and gr.is_dir() and gr.resolve(strict=True)==gr,"unsafe positive group root")
                group_meta[group]={"receipt_sha256":g["receipt_sha256"],"source_commits":g["source_commits"]}
                for rel,planned in g["files"].items():
                    X["safe_name"](rel);need(rel not in expanded and X["authorized"](group,rel) and type(planned)is dict and set(planned)<= {"after","source_rel"} and "after" in planned,"duplicate or unauthorized planned path")
                    row=planned["after"];X["valid_info"](rel,row)
                    if rel in X["SCRIPT_REQUIRED"] or rel.startswith("usr/libexec/banana/") and rel not in X["ELF_REQUIRED"]:
                        need("source_rel" in planned and row["kind"]=="file","missing exact script Git source export")
                    if "source_rel" in planned:
                        need(row["kind"]=="file","Git source link not permitted")
                        archive_bytes(tar,planned["source_rel"],row["sha256"],row["bytes"],row["mode"])
                    p=gr/rel;stage_file(expanded_out,rel,p,row)
                    before=X["row_info"](old,rel)
                    need(before!=row,"unchanged file must not enter positive overlay "+rel)
                    expanded[rel]={"group":group,"before":before,"after":row}
        bm={"format":SA["COMPONENT_FORMAT"],"scope":SA["TEST_SCOPE"],"base_source":w["source"],"base_clean":w["clean"],"components":base}
        bsha=write_json(out/"base-component-manifest.json",bm)
        dirs=sorted({d for path in expanded for d in R.parent_paths(path) if d!="/" and d not in old.entries})
        state=widget_probe(plan,base,expanded,group_meta,dirs)
        em={"format":X["FORMAT"],"scope":X["SCOPE"],"base_source":w["source"],"base_clean":w["clean"],
            "base_components_sha256":bsha,"groups":group_meta,"components":expanded,"directories":dirs,"qt_widget":state}
        esha=write_json(out/"expanded-component-manifest.json",em)
        SA["load_components"](w,bm,base_out)
        _,expanded_bytes=X["load"](w,bsha,em,expanded_out)
        need(R.digest(archive)==ar["sha256"] and C["identity"](clean)==w["clean"],"original build or source archive changed during preparation")
        write_json(out/"MANIFEST-PREPARATION-ONLY.json",{"format":FORMAT,"scope":SCOPE,"plan_sha256":a.plan_sha,
                   "witness_sha256":a.witness_sha,"sealed_manifest_sha256":a.sealed_manifest_sha,"original_clean":w["clean"],
                   "source_archive":ar,"base_components_sha256":bsha,"expanded_components_sha256":esha,
                   "base_file_count":len(base),"expanded_file_count":len(expanded),"expanded_payload_bytes":expanded_bytes,
                   "expanded_directory_count":len(dirs),"qt_widget":state,"review_approved":False,"physical_runtime_qualified":False})
    print("Exact component manifests staged and validated; independent review required before any root/image composition.")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("witness","clean","sealed-manifest","plan","out","unsquashfs"):p.add_argument("--"+n,type=Path,required=True)
    for n in ("witness-sha","sealed-manifest-sha","plan-sha"):p.add_argument("--"+n,required=True)
    try:prepare(p.parse_args())
    except (OSError,ValueError,TypeError,KeyError,tarfile.TarError,subprocess.SubprocessError) as e:sys.exit("Manifest preparation refused: "+str(e))
