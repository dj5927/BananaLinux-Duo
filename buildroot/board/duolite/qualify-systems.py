#!/usr/bin/env python3
"""Hide unqualified launch routes without modifying the RG DS registry or its aliases."""
import argparse
import hashlib
import json
import os
import re
import shlex
import struct
import subprocess
from pathlib import Path

# These routes are staged with .41, but match unavailable or explicitly
# unqualified source packages; a launcher script alone is not a runnable core.
# Allow later board-qualified standalones by adding their real dependency here.
STANDALONE_ELFS = {
    "activity": "usr/bin/banana-activity",
    "dodakvarter": "usr/bin/dodakvarter",
    "gameandwatch": "usr/bin/mame-gnw",
    "randomizer": "usr/bin/banana-randomizer",
    "rocknixdsstore": "usr/bin/rocknixds-store-ui",
}
CORE_WRAPPERS = {"pico-8": "fake08"}
SHARED_LAUNCHERS = {
    "ports": ("usr/bin/python3", "usr/libexec/banana/port-supervisor.py"),
}
VIRTUAL = {"files": "banana:files", "bshare": "banana:bshare"}
COREDIR = "usr/lib/libretro"
PORTABLE = json.loads(Path(__file__).with_name("portable-core-contract.json").read_text())["core_sources"]
PORTABLE_SHELVES = {shelf: core for core, rec in PORTABLE.items() for shelf in rec["shelves"]}
PCE_ISO = "usr/share/banana/duolite/pce-cd-iso"
PCE_ISO_MARK = b"mednafen_pce_fast:mode1-2048:v1\n"
REQUIRED_EXPORTS = {"retro_api_version", "retro_init", "retro_deinit", "retro_run",
                    "retro_load_game", "retro_unload_game", "retro_set_environment",
                    "retro_get_system_info", "retro_get_system_av_info"}
SYSTEM_LIBS = {"libc.so.6", "libstdc++.so.6", "libgcc_s.so.1", "libm.so.6",
               "libpthread.so.0", "libdl.so.2", "librt.so.1", "libz.so.1", "ld-linux-aarch64.so.1"}
LIBEXEC = "/usr/libexec/banana/"
SECTION = re.compile(r'^\s*\[([a-zA-Z0-9_.-]+)\]\s*$')
RUN = re.compile(r'^\s*run\s*=\s*(.+)$')

def get(root, name):
    try:
        f = (root / name).resolve(strict=True)
    except (OSError, RuntimeError):
        return None
    return f if f.is_relative_to(root) and f.is_file() else None

def arm64_elf(root, name):
    f = get(root, name)
    if f is None:
        return False
    with f.open("rb") as fp:
        head = fp.read(20)
    return len(head) == 20 and head[:6] == b"\x7fELF\x02\x01" and struct.unpack("<HH", head[16:20]) in ((2, 183), (3, 183))

def launcher(root, name):
    f = get(root, name)
    return f is not None and bool(f.stat().st_mode & 0o111)

def portable_files(core):
    notices = PORTABLE[core]["notices"]
    return (f"{COREDIR}/{core}_libretro.so", {
        f"usr/share/licenses/duolite-portable/{core}/{name}": row["sha256"]
        for name, row in notices.items()})

def portable_core_ok(root, core):
    binary, notices = portable_files(core)
    f = get(root, binary)
    if f != root / binary or not 4096 <= f.stat().st_size <= (32 << 20):
        return False
    with f.open("rb") as src:
        head = src.read(64)
    if (len(head) != 64 or head[:7] != b"\x7fELF\x02\x01\x01"
            or struct.unpack("<HH", head[16:20]) != (3, 183)):
        return False
    for rel, expected in notices.items():
        note = get(root, rel)
        if note != root / rel or not 0 < note.stat().st_size <= (1 << 20):
            return False
        if hashlib.sha256(note.read_bytes()).hexdigest() != expected:
            return False
    try:
        # Host binutils from the staged packaging runner, not the target core.
        validated = subprocess.run(["readelf", "-W", "-l", "-d", "--dyn-syms", f],
                                   capture_output=True, text=True, timeout=5,
                                   env=dict(os.environ, LC_ALL="C"), check=True)
    except (OSError, ValueError, subprocess.SubprocessError):
        return False
    if validated.stderr:
        return False
    elf = validated.stdout
    if (not re.search(r"(?m)^\s*DYNAMIC\s+", elf)
            or re.search(r"(?m)^\s*INTERP\s+", elf)
            or re.search(r"\((?:RPATH|RUNPATH)\)", elf)):
        return False
    used = set(re.findall(r"\(NEEDED\).*?\[([^\]]+)\]", elf))
    if not used or not used <= SYSTEM_LIBS:
        return False
    exports = set(re.findall(r"\bFUNC\s+(?:GLOBAL|WEAK)\s+DEFAULT\s+[1-9][0-9]*\s+(retro_[A-Za-z0-9_]+)", elf))
    return REQUIRED_EXPORTS <= exports

KAIRO_CORE = f"{COREDIR}/kairo98_libretro.so"
KAIRO_MARKER = "etc/banana/kairo98-qualified"
KAIRO_SIGNATURE = b"kairo98-lite-storage-guard-v1\n"
KAIRO_NOTICES = {
    "usr/share/licenses/kairo98/COPYING":"8177f97513213526df2cf6184d8ff986c675afb514d4e68a404010521b880643",
    "usr/share/licenses/kairo98/LICENSE.md":"0fa0b6d4ada49bebb20a8cae9984ab4aaee9116883aa599fac488a765c747352",
    "usr/share/licenses/kairo98/NP21W-LICENSE":"20d1137e92eb517d33e77ada329d4f0d00102fbd332e305067285a6685cda1f6",
    "usr/share/licenses/kairo98/YMFM-LICENSE":"2d2e9213c170a9866c616fa85b6da993a6724e10befc61f468ed9bfb84c4691c",
    "usr/share/licenses/kairo98/SPLEEN-LICENSE":"f33fe8679d5b2abecc4f1313ce6c6bfa58262964de5f7bca146596a7318047af",
    "usr/share/licenses/kairo98/SHINONOME-LICENSE":"86fbc28a39b01c4c0368e60b5234508353e860aeb10786057bf8ceb9b280afda",
    "usr/share/licenses/kairo98/upstream-notices.md":"5559a876c5f3c6e30360ba80527b09d151f0791307a78c8a29b5052c33e8e398",
    "usr/share/banana/kairo98/FONT.BMP":"b8c4855b0e5552ab320f56b243ea18afe955e2212dd70602bcd0b34f7cf60ea6",
}
KAIRO_EXT = "hdi nhd fdi d88 88d d98 98d nfd fdd dcp dcu hdm xdf"

def kairo_payload_ok(root):
    # Artifact QEMU synthetic disk/frame/no-state tests are additionally
    # mandatory in CI. This stage check is not physical owner proof.
    f=get(root,KAIRO_CORE)
    if f!=root/KAIRO_CORE or not 4096<=f.stat().st_size<=16<<20:return False
    raw=f.read_bytes()
    if (raw[:7]!=b"\x7fELF\x02\x01\x01" or struct.unpack("<HH",raw[16:20])!=(3,183)
            or not all(x in raw for x in (b"Kairo98\0",b"1.6.3-banana\0",b".rom-path\0"))):return False
    for path,sha in KAIRO_NOTICES.items():
        n=get(root,path)
        if n!=root/path or not 0<n.stat().st_size<=1<<20 or hashlib.sha256(n.read_bytes()).hexdigest()!=sha:return False
    try:
        r=subprocess.run(["readelf","-W","-l","-d","--dyn-syms",f],capture_output=True,text=True,timeout=10,
                         check=True,env=dict(os.environ,LC_ALL="C"))
    except (OSError,ValueError,subprocess.SubprocessError):return False
    elf=r.stdout
    if r.stderr or not re.search(r"(?m)^\s*DYNAMIC\s+",elf) or re.search(r"(?m)^\s*INTERP\s+|\((?:RPATH|RUNPATH)\)",elf):return False
    exports=set(re.findall(r"\bFUNC\s+(?:GLOBAL|WEAK)\s+DEFAULT\s+[1-9][0-9]*\s+(retro_[A-Za-z0-9_]+)",elf))
    libs=set(re.findall(r"\(NEEDED\).*?\[([^\]]+)\]",elf))
    return (REQUIRED_EXPORTS|{"retro_get_memory_data","retro_get_memory_size","retro_serialize_size","retro_serialize","retro_unserialize"})<=exports and bool(libs) and libs<=SYSTEM_LIBS and all(any(arm64_elf(root,f"{d}/{lib}") for d in ("usr/lib","lib")) for lib in libs)

def kairo_admitted(root):
    marker=get(root,KAIRO_MARKER)
    return marker==root/KAIRO_MARKER and marker.read_bytes()==KAIRO_SIGNATURE and kairo_payload_ok(root)

def stage_kairo(root,enabled):
    path=root/KAIRO_MARKER
    if path.is_symlink() or path.parent.resolve(strict=True)!=path.parent:raise ValueError("unsafe Kairo marker")
    path.unlink(missing_ok=True)
    if enabled:
        if not kairo_payload_ok(root):raise ValueError("Kairo private candidate payload not qualified")
        path.write_bytes(KAIRO_SIGNATURE)

FBNEO_CORE = f"{COREDIR}/fbneo_libretro.so"
FBNEO_OWNER = "etc/banana/duolite-fbneo-dual-qualified"
FBNEO_RECEIPT = "etc/banana/duolite-fbneo-core-qualified.json"
FBNEO_SOURCE = "156ce7fea73a10b0baa808007e221856c7d36fc5"
FBNEO_ARCHIVE = "f880bbe78e3836a8df4997fadbe68ccbb7f8dfd25bb5d8c88b2e75e5aae11603"
FBNEO_NOTICES = {
    "usr/share/licenses/fbneo/license.txt": "96fca694dfe45cd8cc5cb68ab2c6e10efa1ec3d6d1660205a8be30d5dbce81ab",
    "usr/share/licenses/fbneo/LICENSE.md": "70411cebf1c000ba6fe9e27a62e96691c8b6cc84665dffe6d85edb4a5a07a917",
    "usr/share/licenses/fbneo/ymfm_LICENSE.txt": "2d2e9213c170a9866c616fa85b6da993a6724e10befc61f468ed9bfb84c4691c",
    "usr/share/banana/fbneo/hiscore.dat": "deca028a77b42b6014b0d0ca2fa21eeb17f9122edb8fa800ebad230552771bae",
}

def fbneo_core_ok(root):
    """Package binary is not a release or hardware qualification.
    No build target emits these mutually required private receipts today."""
    def exact_file(rel, limit):
        f = get(root, rel)
        return f if f == root / rel and 0 < f.stat().st_size <= limit else None
    def sha(f):
        with f.open("rb") as src:
            return hashlib.file_digest(src,"sha256").hexdigest()
    try:
        owner = exact_file(FBNEO_OWNER,128)
        receipt = exact_file(FBNEO_RECEIPT,4096)
        core = exact_file(FBNEO_CORE,128 << 20)
        if not owner or not receipt or not core or owner.read_bytes() != b"duolite-fbneo-dual-owner-v2\n":
            return False
        r = json.loads(receipt.read_text())
        if (not isinstance(r,dict) or r != {
            "schema": 1, "profile": "duolite", "source": FBNEO_SOURCE,
            "archive_sha256": FBNEO_ARCHIVE, "core_sha256": sha(core),
            "abi": "libretro-api1-init-deinit", "purpose": "private-noncommercial",
            "owner": "duolite-fbneo-dual-owner-v2"} or type(r["schema"]) is not int):
            return False
        for rel, expected in FBNEO_NOTICES.items():
            note = exact_file(rel,8 << 20)
            if note is None or sha(note) != expected:
                return False
        with core.open("rb") as f:
            head=f.read(64)
        if len(head)!=64 or head[:7]!=b"\x7fELF\x02\x01\x01" or struct.unpack("<HH",head[16:20])!=(3,183):
            return False
        result=subprocess.run(["readelf","-W","-l","-d","--dyn-syms",core],
                              capture_output=True,text=True,timeout=10,
                              env=dict(os.environ,LC_ALL="C"),check=True)
        elf=result.stdout
        libs=set(re.findall(r"\(NEEDED\).*?\[([^\]]+)\]",elf))
        exports=set(re.findall(r"\bFUNC\s+(?:GLOBAL|WEAK)\s+DEFAULT\s+[1-9][0-9]*\s+(retro_[A-Za-z0-9_]+)",elf))
        return bool(not result.stderr and libs and libs <= SYSTEM_LIBS | {"libmvec.so.1"} and
                    re.search(r"(?m)^\s*DYNAMIC\s+",elf) and not re.search(r"(?m)^\s*INTERP\s+",elf) and
                    not re.search(r"\((?:RPATH|RUNPATH)\)",elf) and REQUIRED_EXPORTS <= exports)
    except (OSError,ValueError,TypeError,subprocess.SubprocessError):
        return False

EASYRPG_OWNER = "etc/banana/duolite-easyrpg-owner-qualified"
EASYRPG_RECEIPT = "etc/banana/duolite-easyrpg-package-qualified.json"
EASYRPG_PACKAGE = "usr/share/banana/duolite/easyrpg-pilot"
EASYRPG_PLAYER = "usr/lib/banana/duolite-easyrpg/easyrpg/easyrpg-player"
EASYRPG_SDL = "usr/lib/libSDL2-2.0.so.0"
EASYRPG_LICENSES = {
    "usr/share/licenses/duolite-easyrpg/PLAYER-COPYING":"8ceb4b9ee5adedde47b31e975c1d90c73ad27b6b165a1dcd80c7c545eb65b903",
    "usr/share/licenses/duolite-easyrpg/LIBLCF-COPYING":"10d830cdd25ac5fb1b8d941483e1ec2058ecd2a5c089c9c18985133e8065f355",
}
EASYRPG_SOURCES = {
    "player":"409a0bff37f0049f93286ee2019d851301eb7506",
    "player_archive":"376a4130786c89af7a4deef52260686aec78af353c5b97c98850fdb937b4ff3b",
    "liblcf":"016847fb32496c167eba6b2494e7f7867c87b339",
    "liblcf_archive":"4b4a29594e6f9763eeb098283ef6568f715558170f3ed3f2d0e64c13f7071551",
}

def easyrpg_qualified(root):
    # This physical owner receipt is never written by the package build.
    # Do not infer playability from an ELF or a stock/copied launcher.
    def exact(name, limit):
        p=get(root,name)
        return p if p==root/name and 0<p.stat().st_size<=limit else None
    def sha(p):
        with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
    try:
        owner=exact(EASYRPG_OWNER,128)
        mark=exact(EASYRPG_PACKAGE,128)
        receipt=exact(EASYRPG_RECEIPT,4096)
        if (not owner or owner.read_bytes()!=b"duolite-easyrpg-owner-v1\n" or
                not mark or mark.read_bytes()!=b"duolite-easyrpg-stock-sdl-v1\n" or not receipt):
            return False
        binary=exact(EASYRPG_PLAYER,64<<20)
        sdl=get(root,EASYRPG_SDL)
        if not binary or not sdl or not launcher(root,EASYRPG_PLAYER) or not arm64_elf(root,EASYRPG_PLAYER) or not arm64_elf(root,EASYRPG_SDL):
            return False
        wanted={**EASYRPG_SOURCES,"owner":"duolite-easyrpg-owner-v1","player_sha256":sha(binary),"sdl_sha256":sha(sdl)}
        if json.loads(receipt.read_text())!=wanted:return False
        for rel,want in EASYRPG_LICENSES.items():
            p=exact(rel,1<<20)
            if not p or sha(p)!=want:return False
        result=subprocess.run(["readelf","-W","-l","-d",binary],capture_output=True,text=True,
            timeout=5,env=dict(os.environ,LC_ALL="C"),check=True)
        if result.stderr or not re.search(r"\(NEEDED\).*?\[libSDL2-2.0.so.0\]",result.stdout):
            return False
        if "[Requesting program interpreter: /lib/ld-linux-aarch64.so.1]" not in result.stdout:
            return False
        if re.search(r"\((?:RPATH|RUNPATH)\)",result.stdout):return False
        for lib in re.findall(r"\(NEEDED\).*?\[([^\]]+)\]",result.stdout):
            if not re.fullmatch(r"[A-Za-z0-9_.+-]+",lib) or not any(arm64_elf(root,f"{d}/{lib}") for d in ("usr/lib","lib")):
                return False
        return True
    except (OSError,ValueError,TypeError,subprocess.SubprocessError):
        return False

def render(text, root, easyrpg_enabled=False):
    checked = {}

    def portable_ok(core):
        if core not in checked:
            checked[core] = portable_core_ok(root, core)
        return checked[core]
    def route(key, lines):
        rows = [m.group(1) for line in lines if (m := RUN.match(line))]
        if len(rows) != 1:
            raise ValueError(f"{key}: expected one launch command")
        argv = shlex.split(rows[0])
        if len(argv) == 1 and VIRTUAL.get(key) == argv[0]:
            return key == "files" or arm64_elf(root, "usr/bin/banana-bshare")
        if not argv or "/" in argv[0][len(LIBEXEC):] or not argv[0].startswith(LIBEXEC) or not launcher(root, argv[0][1:]):
            return False
        def executable_elf(name):
            return launcher(root, name) and arm64_elf(root, name)
        def core_ok(core):
            return bool(re.fullmatch(r"[a-zA-Z0-9_]+", core)) and arm64_elf(root, f"{COREDIR}/{core}_libretro.so")
        if key == "fbneo" or argv[:2] == [LIBEXEC + "run-retroarch", "fbneo"]:
            return (key == "fbneo" and argv == [LIBEXEC + "run-retroarch", "fbneo", "%ROM%"]
                    and fbneo_core_ok(root) and executable_elf("usr/bin/retroarch")
                    and executable_elf("usr/bin/bananafront"))
        if key == "dreamcast" or argv[:2] == [LIBEXEC + "run-retroarch", "flycast2021"]:
            # ARM ABI/package proof is not a physical GLES/owner receipt.
            # Reject even if stale card or shared registry points to the core.
            return False
        if key == "saturn" or argv[0] == LIBEXEC + "run-saturn":
            # No full native SA package, private SDL/Adreno owner or
            # physical framebuffer/audio receipt yet. Never expose fallback.
            return False
        if key == "psp" or argv[:2] == [LIBEXEC + "run-retroarch", "ppsspp"]:
            # A core ELF is not enough: v2.0.2 needs approved source assets,
            # PSP savedata/state isolation and physical top-lease/handoff proof.
            # Remain withheld even if a package-only build adds its ELF or a
            # stale/common registry changes to the explicit RA command.
            return False
        # The .41 PC-98 default is NP2Kai, not Kairo98. Do not expose it
        # accidentally when a generic libretro batch happens to include it.
        # The future board-qualified Kairo/Kyuhachi receipt must explicitly
        # establish game/pointer/lease ownership before enabling this system.
        if key == "pc98":
            return (argv == [LIBEXEC+"run-retroarch","np2kai","%ROM%"] and kairo_admitted(root)
                    and executable_elf("usr/bin/retroarch"))
        if key == "easyrpg":
            return (easyrpg_enabled and argv == [LIBEXEC+"run-rpg","easyrpg","%ROM%"]
                    and launcher(root,LIBEXEC[1:]+"run-rpg-duolite")
                    and executable_elf("usr/bin/bananafront") and easyrpg_qualified(root))
        if key in PORTABLE_SHELVES:
            core = PORTABLE_SHELVES[key]
            expected = ([LIBEXEC + "run-ps1", "%ROM%"] if key == "psx" else
                        [LIBEXEC + "run-retroarch", core, "%ROM%"])
            return argv == expected and portable_ok(core) and executable_elf("usr/bin/retroarch")
        if argv[0] == LIBEXEC + "run-retroarch":
            return len(argv) == 3 and argv[2] == "%ROM%" and core_ok(argv[1]) and executable_elf("usr/bin/retroarch")
        if key == "retroarch":
            return executable_elf("usr/bin/retroarch")
        if key in CORE_WRAPPERS:
            return core_ok(CORE_WRAPPERS[key]) and executable_elf("usr/bin/retroarch")
        if key in STANDALONE_ELFS:
            return executable_elf(STANDALONE_ELFS[key])
        if key == "storeapps":
            return argv == [LIBEXEC + "run-store-app", "%ROM%"] and any(
                executable_elf(f"{d}/bash") for d in ("bin", "usr/bin"))
        if key in SHARED_LAUNCHERS:
            return all(launcher(root, f) for f in SHARED_LAUNCHERS[key])
        # NDS, native 3DS, EasyEMU/RPG, Saturn, ScummVM etc. are opt-in
        # after package, controller and display qualification on this board.
        return False

    sections = {}
    prelude = []
    current = prelude
    for line in text.splitlines(keepends=True):
        if m := SECTION.fullmatch(line):
            key = m.group(1).lower()
            if key in sections:
                raise ValueError(f"duplicate {key}")
            sections[key] = current = [line]
        else:
            current.append(line)
    admitted = {}
    for key, lines in sections.items():
        if not route(key, lines):
            continue
        if key == "easyrpg":
            lines=["run = "+LIBEXEC+"run-rpg-duolite easyrpg %ROM%\n" if RUN.match(line) else line for line in lines]
        if key == "pc98":
            lines=["run = "+LIBEXEC+"run-retroarch kairo98 %ROM%\n" if RUN.match(line) else
                   "ext = "+KAIRO_EXT+"\n" if line.startswith("ext = ") else line for line in lines]
        if key == "pcenginecd":
            marker = get(root, PCE_ISO)
            if marker == root / PCE_ISO and marker.stat().st_size == len(PCE_ISO_MARK) and marker.read_bytes() == PCE_ISO_MARK:
                lines = [line.rstrip("\n") + " iso\n" if line == "ext = cue ccd chd toc m3u\n" else line for line in lines]
        admitted[key] = lines
    return ("".join(prelude + [line for group in admitted.values() for line in group]),
            tuple(k for k in sections if k not in admitted))

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--common", type=Path, required=True)
    p.add_argument("--target", type=Path, required=True)
    p.add_argument("--build-config",type=Path)
    ns = p.parse_args()
    root = ns.target.resolve(strict=True)
    if root == Path("/") or not root.is_dir() or ns.target != root:
        raise SystemExit("expected a canonical Buildroot staging directory")
    easyrpg_enabled=ns.build_config is not None and "BR2_PACKAGE_DUO_EASYRPG_PLAYER=y" in ns.build_config.read_text().splitlines()
    kairo_enabled=ns.build_config is not None and "BR2_PACKAGE_LIBRETRO_KAIRO98=y" in ns.build_config.read_text().splitlines()
    stage_kairo(root,kairo_enabled)
    data, hidden = render(ns.common.read_text(), root,easyrpg_enabled=easyrpg_enabled)
    destination = root / "etc/banana/systems.conf"
    if destination.is_symlink() or not destination.parent.resolve(strict=True).is_relative_to(root):
        raise SystemExit("unsafe staged systems.conf path")
    withheld = destination.with_suffix(".withheld")
    if withheld.is_symlink():
        raise SystemExit("unsafe staged systems.withheld path")
    destination.write_text(data)
    # names only; the shared merger uses this image-owned list to distinguish
    # an intentionally unqualified stock route from a genuinely custom ID.
    withheld.write_text("".join(f"{k}\n" for k in hidden))
    print("Duo Lite registry: hidden unqualified routes:", ", ".join(hidden))

if __name__ == "__main__":
    main()
