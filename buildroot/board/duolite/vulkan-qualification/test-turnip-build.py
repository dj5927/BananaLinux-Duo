#!/usr/bin/env python3
"""Synthetic filesystem fixtures only; no actual compiled driver or marker verdict."""
import importlib.util,json,tempfile
from pathlib import Path
src=Path(__file__).with_name("verify-turnip-build.py")
spec=importlib.util.spec_from_file_location("receipt",src)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
with tempfile.TemporaryDirectory(prefix="turnip-metadata-fixture-") as td:
    root=Path(td);lib=root/"usr/lib";icd=root/"usr/share/vulkan/icd.d"
    lib.mkdir(parents=True);icd.mkdir(parents=True)
    # Minimal mock ELF bytes; cannot be loaded. This only exercises the parser.
    header=bytearray(64);header[:6]=b"\x7fELF\x02\x01";header[18:20]=(183).to_bytes(2,"little")
    (lib/"libvulkan.so.1.4.317").write_bytes(header)
    (lib/"libvulkan.so.1").symlink_to("libvulkan.so.1.4.317")
    (lib/"libvulkan_freedreno.so").write_bytes(header)
    p=icd/"freedreno_icd.aarch64.json"
    def write(path="/usr/lib/libvulkan_freedreno.so"):
        p.write_text(json.dumps({"ICD":{"library_path":path,"api_version":"1.3.0"}}))
    def deny(profile="duolite"):
        try:m.verify(root,profile=profile)
        except (ValueError,OSError):return
        raise AssertionError("unsafe test fixture accepted")
    write();assert m.verify(root)["icd"]["path"].endswith("freedreno_icd.aarch64.json")
    # Exercise the actual pinned Mesa/Buildroot filename as well as the
    # generic forms; a different board CPU must not pass by wildcard.
    p.rename(icd/"freedreno_icd.cortex-a73.json");p=icd/"freedreno_icd.cortex-a73.json"
    assert m.verify(root)["icd"]["path"].endswith(p.name)
    p.rename(icd/"freedreno_icd.cortex-a53.json");p=icd/"freedreno_icd.cortex-a53.json";deny()
    assert m.verify(root,profile="sm7750-common")["icd"]["path"].endswith(p.name)
    deny("unknown")
    for name in ("freedreno_icd.cortex-a73.json","freedreno_icd.aarch64.json","freedreno_icd.json","freedreno_icd.cortex-a55.json"):
        other=icd/name;p.rename(other);p=other;deny("sm7750-common")
    other=icd/"freedreno_icd.cortex-a53.json";p.rename(other);p=other
    extra=icd/"freedreno_icd.cortex-a73.json";extra.write_text("{}");deny("sm7750-common");extra.unlink()
    write("/usr/lib/libMali.so");deny("sm7750-common");write()
    (lib/"libvulkan_freedreno.so").write_bytes(b"not ELF");deny("sm7750-common");(lib/"libvulkan_freedreno.so").write_bytes(header)
    marker=root/"etc/banana/duolite-ra-vulkan-qualified";marker.parent.mkdir(parents=True);marker.touch();deny("sm7750-common");marker.unlink();marker.parent.rmdir();marker.parent.parent.rmdir()
    actual=icd/"actual.json";p.rename(actual);p.symlink_to(actual.name);deny("sm7750-common");p.unlink();actual.rename(p)
    p.rename(icd/"freedreno_icd.cortex-a73.json");p=icd/"freedreno_icd.cortex-a73.json"
    p.rename(icd/"freedreno_icd.json");p=icd/"freedreno_icd.json";assert m.verify(root)["icd"]["path"].endswith(p.name)
    p.rename(icd/"freedreno_icd.cortex-a73.json");p=icd/"freedreno_icd.cortex-a73.json"
    write("/usr/lib/libMali.so");deny();write()
    extra=icd/"freedreno_icd.json";extra.write_text("{}");deny();extra.unlink()
    (lib/"libvulkan_freedreno.so").write_bytes(b"not ELF");deny();(lib/"libvulkan_freedreno.so").write_bytes(header)
    marker=root/"etc/banana/duolite-ra-vulkan-qualified";marker.parent.mkdir(parents=True);marker.touch();deny();marker.unlink()
    (lib/"libvulkan.so.1").unlink();(lib/"libvulkan.so.1").symlink_to("/etc/passwd");deny()
print("PASS synthetic Turnip metadata parser: existing Lite names, strict SM Cortex-A53, cross-profile and malformed payload denials (no compiled/hardware claim)")
