#!/usr/bin/env python3
"""RetroArch v1.22.2 compile-only Vulkan proof, no GPU/runtime claim."""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

FEATURES = ("VULKAN", "VULKAN_DISPLAY", "GLSLANG", "BUILTINGLSLANG",
            "SLANG", "SPIRV_CROSS", "OPENGLES", "OPENGLES3", "KMS")
# Pinned Makefile sets OBJDIR=obj-unix/release and prefixes RARCH_OBJ;
# checking these sources in their original source directories is incorrect.
OBJECT_DIR = "obj-unix/release"
OBJECTS = ("gfx/drivers/vulkan.o", "gfx/common/vulkan_common.o",
           "gfx/drivers_context/khr_display_ctx.o", "gfx/drivers_shader/shader_vulkan.o",
           "gfx/drivers_shader/glslang.o",
           "deps/glslang/glslang/glslang/MachineIndependent/ShaderLang.o",
           "deps/glslang/glslang/SPIRV/GlslangToSpv.o", "deps/SPIRV-Cross/spirv_cross.o")
# These are defined driver/Slang/compiler/reflection interfaces in the pinned
# sources. Read the unstripped linked ELF before Buildroot target stripping.
SYMBOLS = ("video_vulkan", "gfx_ctx_khr_display", "vulkan_filter_chain_init",
           "glslang_compile_shader", "glslang::GlslangToSpv",
           "spirv_cross::Compiler::get_shader_resources")

def need(ok, message):
    if not ok:
        raise ValueError(message)

def file(root, rel):
    p = root / rel
    need(p.is_file() and not p.is_symlink() and p.resolve(strict=True) == p
         and p.stat().st_size > 0, "missing/unsafe/empty artifact: " + rel)
    return p

def identity(root, rel):
    p = file(root, rel)
    with p.open("rb") as f:
        sha = hashlib.file_digest(f, "sha256").hexdigest()
    return {"path": rel, "bytes": p.stat().st_size, "sha256": sha}

def config(root):
    header = file(root, "config.h").read_text()
    make = file(root, "config.mk").read_text()
    for opt in FEATURES:
        need(re.search(r"^#define[ \t]+HAVE_" + opt + r"[ \t]+1[ \t]*$", header, re.M),
             "missing enabled feature in config.h: HAVE_" + opt)
        need(re.search(r"^HAVE_" + opt + r"[ \t]*=[ \t]*1[ \t]*$", make, re.M),
             "missing enabled feature in config.mk: HAVE_" + opt)
    return {"features": list(FEATURES),
            "config_header": identity(root, "config.h"), "config_make": identity(root, "config.mk")}

def tool_text(tool, *args):
    return subprocess.check_output([tool, *map(str, args)], text=True,
                                   env={**os.environ, "LC_ALL": "C"})

def elf(root, rel, readelf, kinds):
    p = file(root, rel)
    h = tool_text(readelf, "-h", p)
    need(re.search(r"^\s*Class:\s*ELF64\s*$", h, re.M)
         and re.search(r"^\s*Data:.*little endian", h, re.M)
         and re.search(r"^\s*Machine:\s*AArch64\s*$", h, re.M),
         "artifact is not little-endian AArch64 ELF64: " + rel)
    m = re.search(r"^\s*Type:\s*(\w+)", h, re.M)
    need(m is not None and m.group(1) in kinds, "unexpected ELF type: " + rel)
    result = identity(root, rel)
    result["elf_type"] = m.group(1)
    return result

def defined_symbols(nm_text):
    # GNU nm --defined-only -C emits address, type and exact demangled name.
    # Some required shader helpers are C++ overloads; no substring guesses.
    names = []
    for line in nm_text.splitlines():
        m = re.match(r"^[0-9a-fA-F]+\s+[A-Za-z]\s+(.+)$", line)
        if m:
            names.append(m.group(1))
    result = {}
    for name in SYMBOLS:
        matches = [s for s in names if s == name or s.startswith(name + "(")]
        need(matches, "missing linked defined Vulkan symbol: " + name)
        result[name] = matches[0]
    return result

def build(root, readelf, nm):
    info = config(root)
    info["objects"] = [elf(root, OBJECT_DIR + "/" + obj, readelf, {"REL"})
                       for obj in OBJECTS]
    info["retroarch"] = elf(root, "retroarch", readelf, {"EXEC", "DYN"})
    info["defined_symbols"] = defined_symbols(tool_text(nm, "--defined-only", "-C", root / "retroarch"))
    info["scope"] = "compiled ARM64 Vulkan/Slang objects and linked ELF only; no physical GPU, lease, or runtime admission"
    return info

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("config", "build"))
    p.add_argument("root", type=Path)
    p.add_argument("--readelf")
    p.add_argument("--nm")
    a = p.parse_args()
    root = a.root.resolve(strict=True)
    if a.mode == "config":
        result = config(root)
        print("RA_VULKAN_CONFIG " + json.dumps(result, sort_keys=True))
    else:
        need(a.readelf and a.nm, "explicit target readelf and nm required")
        result = build(root, a.readelf, a.nm)
        print("RA_VULKAN_BUILD " + json.dumps(result, sort_keys=True))

if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        sys.exit("RA Vulkan receipt FAILED: " + str(error))
