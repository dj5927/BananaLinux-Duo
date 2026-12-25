# SPDX-License-Identifier: MIT
"""Read-only postcompile Qt/Mesa runtime path and provider projection proposal.

No files are copied or admitted by this tool. An independent composer must
review exact bytes, preserve original metadata and verify the final root.
"""
import argparse
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess

spec = importlib.util.spec_from_file_location("qt_audit", Path(__file__).with_name("audit-target.py"))
A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)


def need(ok, msg):
    if not ok: raise ValueError(msg)


def file_info(root, rel):
    path = PurePosixPath(rel)
    need(path.parts and not path.is_absolute() and ".." not in path.parts, "unsafe runtime relative path")
    # Never even stat a leaf through a prior host symlinked ancestor.
    for i in range(1, len(path.parts)):
        ancestor = root.joinpath(*path.parts[:i])
        try: st = ancestor.lstat()
        except FileNotFoundError: return None
        need(stat.S_ISDIR(st.st_mode), "runtime ancestor not an ordinary directory")
    f = root / rel
    try: s = f.lstat()
    except FileNotFoundError: return None
    mode = stat.S_IMODE(s.st_mode)
    if stat.S_ISLNK(s.st_mode):
        return {"kind": "symlink", "target": os.readlink(f), "mode": format(mode, "04o")}
    need(f.resolve(strict=True) == f and f.is_relative_to(root), "host link escape")
    if stat.S_ISDIR(s.st_mode): return {"kind": "directory", "mode": format(mode, "04o")}
    need(stat.S_ISREG(s.st_mode) and not mode & 0o7000, "unexpected special or privileged runtime inode")
    return {"kind": "regular", "bytes": s.st_size, "mode": format(mode, "04o"), "sha256": A.file_digest(f)}


def target_tree(root, dirname):
    f = root / dirname
    info = file_info(root, dirname)
    if info is None: return set()
    need(info["kind"] == "directory", "runtime directory not ordinary")
    result = set()
    for base, dirs, files in os.walk(f, followlinks=False):
        for name in dirs + files:
            p = Path(base) / name
            if p.is_symlink() or p.is_file():
                result.add(p.relative_to(root).as_posix())
            elif not p.is_dir():
                raise ValueError("special runtime path")
    return result


def record_regular(root, rel, selected, queue):
    # Follow only in-target links; include every selected link and actual leaf.
    f = root / rel
    resolved = A.resolve(root, rel)
    need(resolved.is_file(), "runtime link does not reach regular file: " + rel)
    selected.add(rel)
    selected.add(resolved.relative_to(root).as_posix())
    # Include intermediate link chain when a relative alias points to another
    # link. Parent root aliases such as lib -> usr/lib are already guarded by
    # the independent original/root metadata and are not silently replaced.
    p = f
    seen = set()
    while p.is_symlink() and p.relative_to(root).as_posix() not in seen:
        alias = p.relative_to(root).as_posix()
        seen.add(alias)
        dest = PurePosixPath(os.readlink(p))
        if dest.is_absolute(): target = str(dest).lstrip("/")
        else: target = os.path.normpath(str(PurePosixPath(alias).parent / dest))
        need(not target.startswith("../") and not target.startswith("/"), "escaping runtime link")
        if (root / target).is_symlink():
            selected.add(target); p = root / target
        else: break
    with resolved.open("rb") as f:
        if f.read(4) == b"\x7fELF": queue.add(resolved)


def elf_info(f):
    # Record all RPATH/RUNPATH values verbatim for independent finalization
    # review; the actual final-root audit still strictly rejects any RPATH.
    with f.open("rb") as stream: h = stream.read(20)
    need(h[:6] == b"\x7fELF\x02\x01" and int.from_bytes(h[18:20], "little") == 183 and
         int.from_bytes(h[16:18], "little") == 3, "runtime library not AArch64 shared ELF: " + f.name)
    d = subprocess.check_output(["readelf", "-W", "-d", f], text=True, timeout=20)
    return {"needed": re.findall(r"\(NEEDED\).*?\[([^\]]+)\]", d),
            "soname": re.findall(r"\(SONAME\).*?\[([^\]]+)\]", d),
            "rpaths": re.findall(r"\((?:RPATH|RUNPATH)\).*?\[([^\]]+)\]", d)}


def inventory(target, prior):
    target, prior = target.resolve(strict=True), prior.resolve(strict=True)
    need(target.is_dir() and prior.is_dir() and target != prior and target != Path("/") and prior != Path("/"),
         "different actual private target directories required")
    chosen, pending = set(), set()
    required = {}
    for m in A.MODULES:
        name = "libQt6" + m + ".so.6"
        f = A.provider(target, name)
        need(f.name == name + ".12.1", "wrong exact Qt runtime ABI version")
        required[f] = name
        pending.add(f)
    excluded_platforms = {}
    plugins, qpa = A.discover_plugins(target, excluded_platforms=excluded_platforms)
    pending.update(plugins)
    # Mesa dynamic loader plugins, Vulkan ICD/configs, Qt QPA/plugins and
    # data loaded via runtime paths rather than DT_NEEDED are explicit.
    for dirname in ("usr/lib/dri", "usr/lib/gbm", "usr/lib/qt6/plugins", "usr/plugins",
                    "usr/share/vulkan/icd.d", "usr/share/glvnd/egl_vendor.d",
                    "usr/share/X11/xkb", "usr/share/fontconfig", "etc/fonts"):
        for rel in sorted(target_tree(target, dirname)):
            if rel in excluded_platforms: continue
            if any(x in Path(rel).parts for x in ("include", "cmake", "pkgconfig")): continue
            if dirname in ("usr/lib/dri", "usr/lib/gbm", "usr/lib/qt6/plugins", "usr/plugins"):
                if not rel.endswith(".so"): continue
            record_regular(target, rel, chosen, pending)
    # Include only the named graphics providers and Qt libraries; ordinary
    # dependency SONAMEs are subsequently collected recursively.
    graphics = re.compile(r"^(lib(?:EGL|GLESv2|gbm|gallium[-\w.]*|vulkan[-_\w.]*|Qt6\w+|wayland[-_\w.]*))\.so(?:\.[\w.]+)?$")
    for folder in A.LIBDIRS:
        d = target / folder
        if d.is_symlink() or not d.is_dir(): continue
        for p in d.iterdir():
            if graphics.fullmatch(p.name):
                record_regular(target, p.relative_to(target).as_posix(), chosen, pending)
    checked = {}
    while pending:
        f = pending.pop()
        if f in checked: continue
        rel = f.relative_to(target).as_posix()
        chosen.add(rel)
        item = elf_info(f)
        if f in required: need(item["soname"] == [required[f]], "wrong Qt SONAME")
        checked[f] = item
        names = set(item["soname"])
        # Add existing real target SONAME and version aliases only if they
        # resolve to the observed same ELF. Never resolve host libraries.
        for name in names:
            for folder in A.LIBDIRS:
                d = target / folder
                if d.is_symlink() or not d.is_dir(): continue
                for p in d.glob(name.split(".so")[0] + ".so*"):
                    if p.is_symlink():
                        try: resolved = A.resolve(target, p.relative_to(target).as_posix())
                        except FileNotFoundError: continue
                        if resolved == f:
                            record_regular(target, p.relative_to(target).as_posix(), chosen, pending)
        for dep in item["needed"]:
            pending.add(A.provider(target, dep))
    qpa_info = checked[qpa]
    need(not set(excluded_platforms) & chosen and
         not {v["resolved"] for v in excluded_platforms.values()} & chosen,
         "unselected QPA reached private runtime closure")
    need("libQt6WaylandClient.so.6" in qpa_info["needed"] and "libQt6Gui.so.6" in qpa_info["needed"],
         "Qt Wayland plugin not linked to actual client")
    for rel in ("usr/share/X11/xkb/rules/evdev", "usr/share/X11/xkb/symbols/us"):
        need(A.resolve(target, rel).is_file(), "required actual XKB data missing")
    paths = {}
    dirs = set()
    toolchain = re.compile(r"^(?:ld-linux[^/]*|lib(?:c|m|dl|rt|pthread|resolv|anl|gcc_s|stdc\+\+|gomp|atomic|nss_[\w]+)\.so(?:\..*)?)$")
    for rel in sorted(chosen):
        f = target / rel
        info = file_info(target, rel)
        need(info and info["kind"] in ("regular", "symlink"), "runtime path not a leaf")
        # Paths in development payload are never selected.
        need(not any(x in PurePosixPath(rel).parts for x in ("include", "cmake", "pkgconfig")) and not rel.endswith((".a", ".la", ".prl")), "development file not runtime")
        old = file_info(prior, rel)
        protected = rel.startswith(("lib/","lib64/")) or bool(toolchain.fullmatch(PurePosixPath(rel).name))
        change="add" if old is None else "same" if old == info else "replace-review"
        if protected:
            # Named package builds are not root-finalized; raw toolchain
            # providers can differ from stripped old bytes. Do not propose
            # replacement of the base loader/libc/compiler runtime. Record
            # exact dependency evidence for independent ABI/final-root audit.
            change="missing-protected-provider-review" if old is None else "preserve-provider-review"
        paths[rel] = {"actual": info, "prior": old, "change": change, "protected_base_provider": protected}
        dirs.update(str(d) for d in PurePosixPath(rel).parents if str(d) != ".")
    directories = {}
    for rel in sorted(dirs):
        now, old = file_info(target, rel), file_info(prior, rel)
        need(now is not None and now["kind"] == "directory", "projection parent changed into non-directory")
        need(old is None or old["kind"] == "directory", "projection would traverse prior symlink/non-directory")
        directories[rel] = {"actual": now, "prior": old, "change": "add" if old is None else "same" if old == now else "preserve-original-review"}
    return {"scope": "actual postcompile Qt/Mesa runtime paths, independent projection review required",
            "files": paths, "directories": directories,
            "excluded_qpa_platforms": excluded_platforms,
            "elf": {f.relative_to(target).as_posix(): checked[f] for f in sorted(checked)},
            "regular_bytes": sum(v["actual"]["bytes"] for v in paths.values() if v["actual"]["kind"] == "regular"),
            "regular_count": sum(v["actual"]["kind"] == "regular" for v in paths.values()),
            "symlink_count": sum(v["actual"]["kind"] == "symlink" for v in paths.values()),
            "wayland_plugin": qpa.relative_to(target).as_posix(), "physical_qualified": False,
            "projection_approved": False, "distribution_approved": False}


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--build", type=Path, required=True)
    a.add_argument("--prior-target", type=Path, required=True)
    a.add_argument("--reviewed-legal-sha256", required=True)
    a.add_argument("--output", type=Path, required=True)
    try:
        x = a.parse_args()
        need((x.build / "runtime-compile.exit").read_text().strip() == "0" and
             A.file_digest(x.build / "runtime-legal-audit.json") == x.reviewed_legal_sha256,
             "actual completed exact reviewed package build required")
        result = inventory(x.build / "target", x.prior_target)
        result["source_plan_sha256"] = A.file_digest(x.build / "runtime-source-plan.json")
        result["legal_sha256"] = x.reviewed_legal_sha256
        result["compile_log_sha256"] = A.file_digest(x.build / "runtime-compile.log")
        with x.output.open("x") as f: f.write(json.dumps(result, sort_keys=True, separators=(",", ":")) + "\n")
        print(json.dumps({k: result[k] for k in ("regular_count", "symlink_count", "regular_bytes", "wayland_plugin")}, sort_keys=True))
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as e:
        a.exit(1, "Qt runtime inventory refused: " + str(e) + "\n")
