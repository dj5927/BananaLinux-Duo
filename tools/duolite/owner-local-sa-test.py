#!/usr/bin/env python3
"""Explicit test-only overlay for three source-built native engines on private Lite SD.

Never edit public source/seal, enable OTA, alter unreviewed executable bytes or
emit an actual runtime-qualification receipt. Intended only after verified
owner firmware reconstruction and separate exact private review.
"""
import hashlib,runpy,re,subprocess,tempfile,stat
from pathlib import Path
HERE=Path(__file__).resolve().parent
B=runpy.run_path(str(HERE/"build-owner-test-sd.py"))
R=B["R"];need=R.require
MARK="etc/banana/duolite-owner-sa-test"
MARK_BYTES=b"duolite-owner-sa-test-v1\nbananads\neasyrpg\n"
KYU_MARK="etc/banana/duolite-kyuhachi-owner-test"
KYU_BYTES=b"duolite-kyuhachi-owner-test-v1\n"
REGISTRY="etc/banana/systems.conf";WITHHELD="etc/banana/systems.withheld"
GPU_MARK="etc/banana/duolite-gpu-sa-dev-inert"
GPU_BYTES=b"duolite-gpu-sa-development-no-runtime-v1\n"
TEST_FORMAT="duolite-owner-local-sa-test-review-v2"
TEST_SCOPE="owner-local expendable SD physical test only; no runtime qualification, OTA or redistribution"
ENGINES=("bananads","easyrpg","kyuhachi")
COMPONENT_FORMAT="duolite-private-sa-component-delta-v2.1"
COMPONENTS={
    "usr/bin/banana-ui":"elf",
    "usr/bin/retroarch":"elf",
    "usr/libexec/banana/duolite-launch-hardware":"script",
    "usr/libexec/banana/run-nds":"script",
    "usr/libexec/banana/run-bananads":"script",
    "usr/libexec/banana/run-rpg":"script",
    "usr/libexec/banana/run-rpg-duolite":"script",
    "usr/libexec/banana/ra-settings.py":"script",
    "usr/libexec/banana/kairo98-lite-storage.py":"script",
    "usr/libexec/banana/run-kyuhachi":"script",
    "usr/libexec/banana/standalone_storage.py":"script",
}

TEST_ROWS=(
    "[nds]\nname = Nintendo DS (BananaDS TEST)\nmaker = Nintendo\n"
    "ext = nds zip 7z\nrun = /usr/libexec/banana/run-nds %ROM%\n"
    "perf = superdrastic\nalways = yes\n\n"
    "[easyrpg]\nname = EasyRPG (TEST)\nmaker = RPG Maker 2000/2003\n"
    "ext = zip easyrpg\nrun = /usr/libexec/banana/run-rpg-duolite easyrpg %ROM%\n"
    "perf = balanced\naliases = easyrpg, rpg2000, rpg2003\nalways = yes\n"
).encode()
def digest(data):return hashlib.sha256(data).hexdigest()
def expected_review(w,seven_review_sha,component_sha=None):
    need(R.hexhash(seven_review_sha) and (component_sha is None or R.hexhash(component_sha)),"owner seven-SA/component review not bound")
    return {"format":TEST_FORMAT,"scope":TEST_SCOPE,"source":w["source"],
            "clean":w["clean"],"integrated_lock_sha256":w["integrated_lock_sha256"],
            "sealed_receipt_sha256":w["sealed_receipt_sha256"],
            "seven_owner_review_sha256":seven_review_sha,"component_manifest_sha256":component_sha,"engines":list(ENGINES),
            "owner_physical_test_approved":True,"physical_runtime_qualified":False,
            "ota_enabled":False,"public_distribution_approved":False}
def verify_review(w,seven_review_sha,approved,component_sha=None):
    expected=expected_review(w,seven_review_sha,component_sha)
    need(type(approved) is dict and approved==expected and
         all(approved[k] is v for k,v in expected.items() if type(v) is bool),
         "exact independent owner SA test review required")
def abi(path):
    # No execution of candidate ELF, only exact static ABI metadata.
    h=subprocess.check_output(["/usr/bin/readelf","-hW","-lW","-dW",str(path)],text=True,timeout=30)
    need(re.search(r"Class:\s+ELF64",h) and re.search(r"Machine:\s+AArch64",h) and
         re.search(r"Type:\s+(?:EXEC|DYN)",h) and not re.search(r"\((?:RPATH|RUNPATH)\)",h) and
         re.findall(r"Requesting program interpreter:\s*([^\]]+)\]",h)==["/lib/ld-linux-aarch64.so.1"],
         "component is not exact native RPATH-free AArch64 ELF")
    needed=sorted(re.findall(r"\(NEEDED\).*?\[(.*?)\]",h))
    need(bool(needed) and all(re.fullmatch(r"[A-Za-z0-9_.+~-]+",n) for n in needed),"unsafe component provider name")
    return needed
def load_components(w,manifest,payload):
    need(type(manifest)is dict and set(manifest)=={"format","scope","base_source","base_clean","components"} and
        manifest["format"]==COMPONENT_FORMAT and manifest["scope"]==TEST_SCOPE and
        manifest["base_source"]==w["source"] and manifest["base_clean"]==w["clean"] and
        type(manifest["components"])is dict and set(manifest["components"])==set(COMPONENTS),
        "component manifest is not exact private delta")
    payload=Path(payload)
    need(payload.is_absolute() and payload.is_dir() and payload.resolve(strict=True)==payload,"noncanonical private component root")
    local={}
    for path,kind in COMPONENTS.items():
        row=manifest["components"][path]
        need(type(row)is dict and set(row)=={"kind","source_commit","before_sha256","after_sha256","bytes","mode"} and
            row["kind"]==kind and isinstance(row["source_commit"],str) and re.fullmatch("[0-9a-f]{40}",row["source_commit"]) and
            R.hexhash(row["before_sha256"]) and R.hexhash(row["after_sha256"]) and row["before_sha256"]!=row["after_sha256"] and
            R.integer(row["bytes"],1,(128<<20) if kind=="elf" else (256<<10)) and
            type(row["mode"])is int and row["mode"] in (0o644,0o755) and (kind!="elf" or row["mode"]==0o755),
            "invalid exact component row "+path)
        f=R.regular(payload/path)
        need(f.is_relative_to(payload) and f.stat().st_size==row["bytes"] and R.digest(f)==row["after_sha256"],"component bytes mismatch "+path)
        raw=f.read_bytes()
        if kind=="script":need(raw.startswith(b"#!") and b"\0" not in raw,"not source text launcher "+path)
        local[path]={"row":row,"data":raw,"abi":abi(f) if kind=="elf" else None}
    # No extra component payloads, symlinks or hidden files.
    observed=set()
    for p in payload.rglob("*"):
        need(not p.is_symlink() and p.resolve(strict=True)==p,"unexpected component symlink")
        if p.is_file():observed.add(p.relative_to(payload).as_posix())
        else:need(p.is_dir(),"nonfile component")
    need(observed==set(COMPONENTS),"unexpected component file")
    return local
def replace_registry(registry,withheld):
    text=registry.decode("utf-8")
    groups=[x.lower() for x in re.findall(r"(?m)^\[([^]\r\n]+)\]$",text)]
    need(len(groups)==len(set(groups)) and not {"nds","easyrpg"}&set(groups),"unexpected stock native shelf")
    pc98=re.search(r"(?m)^\[pc98\]$\n(.*?)(?=^\[|\Z)",text,re.S)
    need(pc98 is not None and "run = /usr/libexec/banana/run-retroarch kairo98 %ROM%\n" in pc98.group(1),
         "missing exact existing Kairo98 core route")
    hidden=withheld.decode("ascii").splitlines()
    need(len(hidden)==len(set(hidden)) and {"nds","easyrpg"}<=set(hidden),"missing exact withheld routes")
    # Do not touch any existing shelf, route, settings, alias or order. Only
    # append explicit test-only stock IDs and remove those two denied names.
    prefix=registry if registry.endswith(b"\n\n") else registry+(b"\n" if registry.endswith(b"\n") else b"\n\n")
    return prefix+TEST_ROWS,("".join(x+"\n" for x in hidden if x not in ("nds","easyrpg"))).encode()
def checked_read(pf,name,exact=None):
    rec=pf.entries.get(name,("",))
    need(rec[0]=="R" and rec[2:5]==(0o644,0,0) and rec[7]==0,"incorrect immutable file "+name)
    raw=pf.read(name,128*1024)
    if exact is not None:need(raw==exact,"incorrect immutable bytes "+name)
    return raw
def executable(pf,name):
    rec=pf.entries.get(name,("",))
    need(rec[0]=="R" and rec[2]&0o111 and rec[3:5]==(0,0) and rec[5]>0,"missing exact installed executable "+name)
def transform(old,changed,version,components=None):
    R.check_root(old,version)
    checked_read(old,B["OLD"],B["OLD_CONTENT"])
    checked_read(old,GPU_MARK,GPU_BYTES)
    need(B["UPDATE_POLICY"] in old.read("usr/libexec/banana/update-duolite-rgds",128*1024),"missing owner-local updater guard")
    need(not {MARK,KYU_MARK,B["NEW"],"etc/banana/duolite-easyrpg-owner-qualified","etc/banana/duolite-easyrpg-package-qualified.json","etc/banana/kyuhachi-owner-qualified"}&set(old.entries),"unexpected prior private/qualified marker")
    for f,expected in (
      ("usr/share/banana/duolite/bananads-native-pilot",b"bananads-native-dual-lease:pilot-v1\n"),
      ("usr/share/banana/duolite/easyrpg-pilot",b"duolite-easyrpg-stock-sdl-v1\n"),
      ("usr/lib/banana/kyuhachix/runtime-0.8.1-duolite/trial-ready",b"kyuhachi-duolite-stock-sdl-package-v2\n")):
        checked_read(old,f,expected)
    component_changes={}
    if components is not None:
        need(set(components)==set(COMPONENTS),"incomplete private component set")
        for path,component in components.items():
            row=component["row"];rec=old.entries.get(path,("",))
            need(rec[0]=="R" and rec[2:5]==(row["mode"],0,0) and rec[7]==0 and
                 old.file_hash(path)==row["before_sha256"] and digest(component["data"])==row["after_sha256"],
                 "component does not match exact sealed before/after bytes "+path)
            if row["kind"]=="elf":
                # Compare actual original sealed ELF, not a claimed ABI
                # manifest. Temp file never executable and deleted afterward.
                with tempfile.NamedTemporaryFile(dir=changed.parent) as tmp:
                    old.file_hash(path,tmp);tmp.flush()
                    need(abi(Path(tmp.name))==component["abi"],"component changed direct ABI "+path)
            component_changes[path]=(path,component["data"])
    for f in ("usr/bin/bananafront","usr/bin/bananads",
      "usr/lib/banana/duolite-easyrpg/easyrpg/easyrpg-player",
      "usr/lib/banana/kyuhachix/runtime-0.8.1-duolite/kyuhachi-x",
      "usr/libexec/banana/run-kyuhachi",
      "usr/libexec/banana/run-nds","usr/libexec/banana/run-bananads",
      "usr/libexec/banana/run-rpg","usr/libexec/banana/run-rpg-duolite"):
        executable(old,f)
    checked_read(old,"usr/libexec/banana/standalone_storage.py")
    # Refuse an older build lacking the exact new private gate. The sealed
    # verifier already binds target bytes/licences/providers, and reconstructed
    # input differs from it only by independently approved firmware.
    def after(path):
        return component_changes[path][1] if path in component_changes else old.read(path,128*1024)
    need(b"duolite-easyrpg-owner-test-v1" in after("usr/libexec/banana/run-rpg-duolite") and
         b"duolite-easyrpg-owner-test-v1" in after("usr/libexec/banana/run-rpg") and
         b"duolite-bananads-owner-test-v1" in after("usr/libexec/banana/run-nds") and
         b"duolite-bananads-owner-test-v1" in after("usr/libexec/banana/run-bananads") and
         b"duolite-kyuhachi-owner-test-v1" in after("usr/libexec/banana/run-kyuhachi") and
         b"kyuhachi-owner-test" in after("usr/libexec/banana/standalone_storage.py"),
         "staged native owner-test launchers do not support test mode")
    registry,hidden=replace_registry(checked_read(old,REGISTRY),checked_read(old,WITHHELD))
    changes={B["OLD"]:(B["NEW"],B["NEW_CONTENT"]),REGISTRY:(REGISTRY,registry),WITHHELD:(WITHHELD,hidden)}
    need(not set(changes)&set(component_changes),"component overlaps review marker/registry")
    changes.update(component_changes)
    touched=set(changes)|{B["NEW"],MARK,KYU_MARK}
    need(not any(name in touched for name,_ in old.attrs) and not any(r[0]=="L" and r[1] in touched for r in old.entries.values()),"unexpected marker/registry alias")
    # Recompute regular offsets in descending source order without altering
    # metadata, aliases, device nodes, xattrs or any other byte.
    order=sorted((r[6],name) for name,r in old.entries.items() if r[0]=="R")
    offsets={};off=0
    for _,name in order:
        row=old.entries[name];data=changes.get(name,(name,None))[1]
        size=row[5] if data is None else len(data)
        offsets[name]=(off,size);off+=size
    stamp=old.entries[B["OLD"]][1]
    with changed.open("xb") as out:
        for line in old.lines:
            name,record=R.split_path(line[:-1].decode("utf-8"))
            if record.startswith("R "):
                row=old.entries[name];offset,size=offsets[name]
                if name in changes:dest=changes[name][0]
                else:dest=name
                # Keep the original escaped path unless renamed (fixed ASCII marker).
                tail=record.split(" ");tail[5]=str(size);tail[6]=str(offset)
                if name==dest:
                    escaped=line[:len(line)-len(record.encode("utf-8"))-1]
                else:escaped=(dest+" ").encode()
                out.write(escaped+" ".join(tail).encode()+b"\n")
            else:out.write(line)
        out.write(f"{MARK} R {stamp} 644 0 0 {len(MARK_BYTES)} {off} 0\n".encode())
        out.write(f"{KYU_MARK} R {stamp} 644 0 0 {len(KYU_BYTES)} {off+len(MARK_BYTES)} 0\n".encode())
        out.write(R.MARKER)
        for _,name in order:
            if name in changes:out.write(changes[name][1])
            else:old.file_hash(name,out)
        out.write(MARK_BYTES);out.write(KYU_BYTES)
    expected=old.semantics()
    for name,(dest,data) in changes.items():
        row=expected.pop(name)
        expected[dest]=row[:5]+(len(data),0,digest(data))
    expected[MARK]=("R",stamp,0o644,0,0,len(MARK_BYTES),0,digest(MARK_BYTES))
    expected[KYU_MARK]=("R",stamp,0o644,0,0,len(KYU_BYTES),0,digest(KYU_BYTES))
    candidate=R.Pseudo(changed)
    need(candidate.semantics()==expected and candidate.attrs==old.attrs,"unexpected test overlay modification")
    return expected
def switch(reconstructed,output,work,limit,root_limit,unsquash,mksquash,version,components=None):
    stamp,block,flags=R.image_info(reconstructed)
    R.export_pseudo(unsquash,reconstructed,work/"reconstructed.pf",limit)
    old=R.Pseudo(work/"reconstructed.pf")
    changed=work/"test-sa.pf";expected=transform(old,changed,version,components)
    (work/"empty").mkdir();root=old.entries["/"]
    R.run([mksquash,work/"empty",output,"-pf",changed,"-noappend","-exit-on-error","-no-progress",
           "-comp","lz4","-b",str(block),"-processors","1","-mem","128M","-mkfs-time",str(stamp),
           "-root-time",str(root[1]),"-root-mode",format(root[2],"o"),"-root-uid",str(root[3]),"-root-gid",str(root[4])],root_limit)
    need(R.image_info(output)==(stamp,block,flags),"test image profile mismatch")
    R.export_pseudo(unsquash,output,work/"marker-result.pf",limit)
    actual=R.Pseudo(work/"marker-result.pf");R.check_root(actual,version)
    need(actual.semantics()==expected and actual.attrs==old.attrs and actual.read(MARK)==MARK_BYTES and actual.read(KYU_MARK)==KYU_BYTES and
         actual.read(B["NEW"])==B["NEW_CONTENT"] and B["OLD"] not in actual.entries and actual.read(GPU_MARK)==GPU_BYTES,
         "packed test root changed unapproved bytes")
    return expected
