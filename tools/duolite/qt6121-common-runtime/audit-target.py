# SPDX-License-Identifier: MIT
"""Read-only exact Qt6 shared runtime and recursive target ELF audit.

A passing audit is static presence/closure, never a live app, rights or display
qualification. Run after target finalization on each independent target root.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess


VERSION = "6.12.1"
MODULES = ("Core", "Gui", "Widgets", "Network", "Concurrent", "DBus", "OpenGL",
           "WaylandClient", "Multimedia", "ShaderTools")
PLUGINS = ("usr/lib/qt6/plugins", "usr/plugins")
LIBDIRS = ("usr/lib", "lib", "usr/lib64", "lib64")
NO_BUILD_TOOLS = {"moc", "rcc", "uic", "lrelease", "lupdate", "qmake", "qmake6", "qsb", "qtwaylandscanner"}
TOKEN = re.compile(r"[A-Za-z0-9_.+~-]+\Z")


def need(ok, message):
    if not ok:
        raise ValueError(message)


def resolve(root, rel):
    """Follow target-relative and target-absolute links without following host links."""
    p = PurePosixPath(rel)
    need(not p.is_absolute() and p.parts and ".." not in p.parts, "invalid target path")
    left, stack, links = list(p.parts), [], 0
    while left:
        part = left.pop(0)
        if part in ("", "."):
            continue
        if part == "..":
            need(stack, "target symlink escaped root")
            stack.pop()
            continue
        node = root.joinpath(*stack, part)
        st = node.lstat()
        if stat.S_ISLNK(st.st_mode):
            links += 1
            need(links <= 40, "target symlink loop")
            path = PurePosixPath(os.readlink(node))
            seg = list(path.parts)
            if path.is_absolute():
                stack = []
                seg = seg[1:]
            left = seg + left
        else:
            stack.append(part)
    result = root.joinpath(*stack)
    need(result.resolve(strict=True) == result and result.is_relative_to(root), "target link escaped root")
    return result


def elf(path, *, readelf="readelf"):
    with path.open("rb") as f:
        h = f.read(20)
    need(len(h) == 20 and h[:6] == b"\x7fELF\x02\x01" and int.from_bytes(h[16:18], "little") == 3 and
         int.from_bytes(h[18:20], "little") == 183, "not AArch64 shared ELF: " + path.name)
    text = subprocess.check_output([readelf, "-W", "-d", path], text=True, stderr=subprocess.STDOUT, timeout=20)
    needed = re.findall(r"\(NEEDED\).*?\[([^\]]+)\]", text)
    names = re.findall(r"\(SONAME\).*?\[([^\]]+)\]", text)
    paths = re.findall(r"\((?:RPATH|RUNPATH)\).*?\[([^\]]+)\]", text)
    need(len(names) <= 1 and len(needed) == len(set(needed)) and all(TOKEN.fullmatch(n) for n in needed + names),
         "unsafe/ambiguous dynamic entry: " + path.name)
    need(not paths, "finalized target ELF contains RPATH/RUNPATH: " + path.name)
    return needed, names[0] if names else None


def provider(root, name):
    need(TOKEN.fullmatch(name), "unsafe NEEDED library name")
    found = set()
    for d in LIBDIRS:
        try:
            p = resolve(root, d + "/" + name)
        except FileNotFoundError:
            continue
        need(p.is_file() and not p.is_symlink(), "NEEDED target not an ordinary file")
        found.add(p)
    need(len(found) == 1, "missing or ambiguous target dependency: " + name)
    return found.pop()


def file_digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def discover_plugins(root, *, excluded_platforms=None):
    qa_names = {"libqwayland.so", "libqwayland-generic.so"}
    candidates = set()
    plugin_files = set()
    for rel in PLUGINS:
        try:
            folder = resolve(root, rel)
        except FileNotFoundError:
            continue
        need(folder.is_dir(), "plugin root not a directory")
        for base, dirs, files in os.walk(folder, followlinks=False):
            for name in dirs:
                need(not (Path(base) / name).is_symlink(), "unexpected symlinked plugin directory")
            for name in files:
                if not name.endswith(".so"):
                    continue
                original = Path(base) / name
                p = resolve(root, original.relative_to(root).as_posix())
                need(p.is_file(), "plugin not an ordinary ELF")
                if original.parent.name == "platforms" and name not in qa_names:
                    # Raw named builds can contain additional Qt QPA plugins
                    # (e.g. VNC or VK_KHR_display). They are not part of the
                    # fixed private Wayland projection. A final-root audit
                    # never accepts additional platform plugin leaves.
                    need(excluded_platforms is not None, "unexpected non-Wayland QPA in final target")
                    need(name not in {"libqxcb.so", "libqeglfs.so", "libqlinuxfb.so"},
                         "forbidden direct graphical backend in raw graph")
                    item = {"resolved": p.relative_to(root).as_posix(), "bytes": p.stat().st_size,
                            "sha256": file_digest(p), "reason": "private-fixed-wayland-only"}
                    if original.is_symlink(): item["symlink_target"] = os.readlink(original)
                    excluded_platforms[original.relative_to(root).as_posix()] = item
                    continue
                plugin_files.add(p)
                if original.parent.name == "platforms" and name in qa_names:
                    candidates.add(p)
    need(len(candidates) == 1, "missing or ambiguous Wayland platform plugin")
    if excluded_platforms is not None:
        need(not {root / v["resolved"] for v in excluded_platforms.values()} & plugin_files,
             "non-Wayland platform aliases an admitted plugin")
    return plugin_files, candidates.pop()


def audit(root, *, inspect=elf, check_xkb=True):
    root = root.absolute()
    need(root.is_dir() and not root.is_symlink() and root.resolve(strict=True) == root and root != Path("/"),
         "target must be a dedicated ordinary root directory")
    for d in ("usr/bin", "usr/lib/qt6/libexec", "usr/libexec", "usr/lib/qt6/bin"):
        for name in NO_BUILD_TOOLS:
            need(not os.path.lexists(root / d / name), "SDK tool in final target: " + name)
    need(not (root / "usr/include/qt6").exists() and not (root / "usr/lib/cmake/Qt6").exists(),
         "SDK development files in final target")
    required = {}
    for module in MODULES:
        name = "libQt6" + module + ".so.6"
        p = provider(root, name)
        need(p.name == name + ".12.1", "wrong exact Qt version filename: " + name)
        required[p] = name
    plugins, qpa = discover_plugins(root)
    queue = list(required) + sorted(plugins)
    checked = {}
    qpa_needed = None
    while queue:
        p = queue.pop()
        if p in checked:
            continue
        deps, soname = inspect(p)
        if p in required:
            need(soname == required[p], "wrong Qt library SONAME: " + p.name)
        if p == qpa:
            qpa_needed = deps
        checked[p] = {"bytes": p.stat().st_size, "sha256": file_digest(p), "needed": sorted(deps), "soname": soname}
        for name in deps:
            dep = provider(root, name)
            if dep not in checked:
                queue.append(dep)
    need(qpa_needed and "libQt6WaylandClient.so.6" in qpa_needed and "libQt6Gui.so.6" in qpa_needed,
         "actual Wayland platform plugin lacks expected Qt client dependencies")
    if check_xkb:
        for rel in ("usr/share/X11/xkb/rules/evdev", "usr/share/X11/xkb/symbols/us"):
            need(resolve(root, rel).is_file(), "missing target XKB runtime file")
    return {"scope": "static finalized target Qt6 ELF closure only", "version_filename": VERSION,
            "root_library_count": len(required), "wayland_plugin": qpa.relative_to(root).as_posix(),
            "files": {p.relative_to(root).as_posix(): checked[p] for p in sorted(checked)},
            "static_closure_passed": True, "physical_tested": False, "runtime_admitted": False,
            "distribution_approved": False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    a = p.parse_args()
    try:
        print(json.dumps(audit(a.root), sort_keys=True))
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        p.exit(1, f"Qt target audit refused: {e}\n")


if __name__ == "__main__":
    main()
