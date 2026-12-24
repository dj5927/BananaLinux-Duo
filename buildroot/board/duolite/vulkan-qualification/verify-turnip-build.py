#!/usr/bin/env python3
"""Compile-time target loader/ICD identity only; no GPU, lease or runtime."""
import hashlib,json,sys
from pathlib import Path

def need(ok,msg):
    if not ok: raise ValueError(msg)

def select_icd(root, profile="duolite"):
    """One exact profile-specific Mesa manifest; never accept a CPU wildcard."""
    # The historical Lite caller retains its already-reviewed legacy names;
    # its only architecture-specific manifest is Cortex-A73. The pinned
    # SM7750 common defconfig instead resolves BR2_GCC_TARGET_CPU=cortex-a53.
    # Mesa 26.3.1 selects host_machine.cpu() (not cpu_family()) from the
    # Buildroot Meson cross file; per-architecture manifests default to true.
    accepted = {
        "duolite": ("freedreno_icd.aarch64.json", "freedreno_icd.json", "freedreno_icd.cortex-a73.json"),
        "sm7750-common": ("freedreno_icd.cortex-a53.json",),
    }
    need(profile in accepted,"unknown Turnip compile-target profile " + str(profile))
    root=root.resolve(strict=True)
    icddir=root/"usr/share/vulkan/icd.d"
    need(icddir.resolve(strict=True).is_relative_to(root),"escaping ICD dir")
    icds=list(icddir.glob("freedreno_icd*.json"))
    need(len(icds)==1 and not icds[0].is_symlink() and icds[0].is_file(),"missing/ambiguous generated Turnip ICD")
    p=icds[0]
    need(p.name in accepted[profile],"unexpected ICD filename "+p.name+" for "+profile)
    return p

def verify(root, profile="duolite"):
    root=root.resolve(strict=True)
    def target(rel):
        p=(root/rel).resolve(strict=True)
        need(p.is_relative_to(root) and p.is_file(),"missing/escaping target file "+rel)
        return p
    def elf(rel):
        p=target(rel)
        with p.open("rb") as f: head=f.read(64)
        need(head[:6]==b"\x7fELF\x02\x01" and len(head)==64 and int.from_bytes(head[18:20],"little")==183,
             "not little-endian AArch64 ELF "+rel)
        with p.open("rb") as f: h=hashlib.file_digest(f,"sha256").hexdigest()
        return {"path":rel,"bytes":p.stat().st_size,"sha256":h}
    p=select_icd(root,profile)
    raw=p.read_bytes(); need(len(raw)<4096,"oversized ICD")
    obj=json.loads(raw); info=obj.get("ICD",{})
    need(info.get("library_path") in ("/usr/lib/libvulkan_freedreno.so","libvulkan_freedreno.so"),
         "unexpected Turnip ICD library path")
    need(isinstance(info.get("api_version"),str),"missing declared ICD API")
    need(not (root/"etc/banana/duolite-ra-vulkan-qualified").exists() and not (root/"etc/banana/duolite-ra-vulkan-qualified").is_symlink(),"runtime admission marker must be absent")
    return {"scope":"compile-target files only, no physical GPU or display qualification",
            "loader":elf("usr/lib/libvulkan.so.1"),
            "turnip":elf("usr/lib/libvulkan_freedreno.so"),
            "icd":{"path":str(p.relative_to(root)),"sha256":hashlib.sha256(raw).hexdigest(),"api":info["api_version"]}}

if __name__=="__main__":
    if len(sys.argv)!=2: raise SystemExit("usage: verify-turnip-build.py TARGET_DIR")
    print("DUOLITE_TURNIP_BUILD "+json.dumps(verify(Path(sys.argv[1])),sort_keys=True))
