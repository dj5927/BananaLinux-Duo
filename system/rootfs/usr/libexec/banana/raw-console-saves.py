#!/usr/bin/python3
"""Opt-in, per-console raw saves only; not a migration or a state converter."""
import argparse
import errno
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile

# These pairs were checked for the libretro SAVE_RAM/RTC interface in both frontends.
# Alternate cores and archive members have no established portable file identity.
CORE_ROMS = {
    "nes": ("banananes", {".nes"}),
    "snes": ("snes9x", {".sfc", ".smc"}),
    "megadrive": ("picodrive", {".md", ".gen"}),
}
# Lite package/source audit: pin raw-compatible engines and single-engine
# groups. NGP uses its own .flash file through GET_SAVE_DIRECTORY, not SRAM.
# Genesis Plus GX and PicoDrive have not proven byte-compatible native cards.
LITE_CORE_ROMS = {
    "nes": ({"banananes", "fceumm"}, {".nes"}),
    "snes": ({"snes9x"}, {".sfc", ".smc"}),
    "megadrive": ({"picodrive", "genesis_plus_gx"}, {".md", ".gen"}),
    "gb": ({"gambatte"}, {".gb"}),
    "gbc": ({"gambatte"}, {".gbc", ".gb"}),
    "pcengine": ({"mednafen_pce_fast"}, {".pce"}),
    "wonderswan": ({"mednafen_wswan"}, {".ws", ".pc2"}),
    "wonderswancolor": ({"mednafen_wswan"}, {".wsc"}),
    "ngp": ({"mednafen_ngp"}, {".ngp"}),
    "ngpc": ({"mednafen_ngp"}, {".ngc", ".ngpc", ".npc"}),
}
SAVE_EXT = {".srm", ".rtc"}


SM7750_BOARDS = {"retroid-duo", "retroid-duo-lite-plus", "duo", "duolite-plus"}
def board_name():
    try:
        return Path("/etc/banana/board").read_text().strip()
    except OSError:
        return ""


def lite_board():
    # Preserve the existing Lite policy exactly. SM7750 may share the same
    # save compatibility rules only with an independently verified model,
    # owner session, actual data mount and current game runtime admission.
    model = board_name()
    if model == "duolite":
        return True
    if model not in {"retroid-duo", "retroid-duo-lite-plus"}:
        return False
    try:
        import importlib.util
        helper = "/usr/libexec/banana/sm7750/sm7750-storage-session.py"
        spec = importlib.util.spec_from_file_location("sm7750_storage_session", helper)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module.storage_admitted()
    except (OSError, ValueError, ImportError, AttributeError):
        return False


def core_name(core_path):
    prefix = "/usr/lib/libretro/"
    if not core_path.startswith(prefix) or not core_path.endswith("_libretro.so"):
        return ""
    name = core_path[len(prefix):-len("_libretro.so")]
    return name if re.fullmatch(r"[a-z0-9_]+",name) else ""


def namespace(system, core_path):
    # Keep the existing PicoDrive receipt/path; give the unproven alternate
    # its own location and receipt. Never relabel one core's save as another's.
    if lite_board() and system == "megadrive" and core_name(core_path) == "genesis_plus_gx":
        return "megadrive/genesis_plus_gx"
    return system


def known_groups():
    return (set(CORE_ROMS) | set(LITE_CORE_ROMS) | {"megadrive/genesis_plus_gx"}) if lite_board() else set(CORE_ROMS)

PATH_KEY = b"savefile_directory"
SAVE_KEYS = {PATH_KEY, b"sort_savefiles_enable", b"sort_savefiles_by_content_enable",
             b"savefiles_in_content_dir", b"savefile_use_sram"}
SETTING = re.compile(rb"^\s*([a-z_]+)\s*=\s*(.*?)\s*$")
MAX_SMALL = 2 * 1024 * 1024
MAX_ROM = 16 * 1024 * 1024


class Unsafe(OSError):
    """A relevant path cannot safely be used by either target frontend."""


def mode(path):
    try:
        return path.lstat().st_mode
    except FileNotFoundError:
        return 0


def ensure_path(path, kind, absent=False):
    # A reachable symlink anywhere in the path is not consent to use its target.
    for p in reversed(path.parents):
        if not stat.S_ISDIR(mode(p)):
            raise Unsafe(f"unsafe directory: {p}")
    m = mode(path)
    if not m and absent:
        return False
    if not kind(m):
        raise Unsafe(f"unsafe file type: {path}")
    return True


def read_small(p):
    if not ensure_path(p, stat.S_ISREG, absent=True):
        return b""
    with os.fdopen(os.open(p, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
            raise Unsafe(f"not a regular file: {p}")
        b = f.read(MAX_SMALL + 1)
    if len(b) > MAX_SMALL:
        raise Unsafe(f"unexpected file size: {p}")
    return b


def lines(text):
    for line in text.splitlines():
        match = SETTING.fullmatch(line)
        if match:
            yield match[1], match[2].removeprefix(b'"').removesuffix(b'"')


def cfg_allows(data, cfg, config_roots, template=Path("/etc/banana/retroarch.cfg")):
    if mode(cfg.parent):
        ensure_path(cfg.parent, stat.S_ISDIR)
    raw = read_small(cfg if mode(cfg) else template)
    selected = [v for k, v in lines(raw) if k == PATH_KEY]
    if selected != [os.fsencode(data / "saves")]:
        return False
    if re.search(rb"(?m)^\s*#include\b", raw):
        return False
    for k, v in lines(raw):
        if k in SAVE_KEYS - {PATH_KEY} and (k == b"savefile_use_sram" or v != b"false"):
            return False
        if k == b"config_directory" and v not in (b"default", os.fsencode(data / "retroarch/config")):
            return False
    todo = [Path(p) for p in config_roots if p]
    todo.append(data / "retroarch/config")
    count = 0
    while todo:
        p = todo.pop()
        # /run profiles only and the known card config subtree.
        if not mode(p):
            continue
        if stat.S_ISDIR(mode(p)):
            ensure_path(p, stat.S_ISDIR)
            for q in p.iterdir():
                count += 1
                if count > 4096:
                    return False
                if q.suffix == ".cfg" or stat.S_ISDIR(mode(q)) or stat.S_ISLNK(mode(q)):
                    todo.append(q)
        else:
            raw = read_small(p)
            if re.search(rb"(?m)^\s*#include\b", raw) or any(k in SAVE_KEYS for k, _ in lines(raw)):
                return False
    return True


def paired(data):
    p = data / "banana/romsync.json"
    if not mode(p):
        return False
    try:
        raw = json.loads(read_small(p))
        # Reserve grouping for profiles not managed by a remote sync. Romhost
        # can transfer nested names but not this selector's local ROM receipts;
        # RomM's download path is still flat (except for NDS).
        return not isinstance(raw, dict) or bool(raw.get("server") and raw.get("token"))
    except (OSError, ValueError):
        return True


def mkdir_safe(p):
    ensure_path(p, stat.S_ISDIR, absent=True)
    try:
        p.mkdir(mode=0o700)
    except FileExistsError:
        pass
    ensure_path(p, stat.S_ISDIR)


def verify_rom(data, run, system, rom):
    roots = [data / "roms"]
    marker = run / "sd2/roms"
    if mode(marker.parent) and mode(marker):
        other = Path(os.fsdecode(read_small(marker).strip()))
        if other != data / "roms":
            # The actual sd2 announcer can only name this filesystem mount.
            if other != run.parent / "sd2/roms":
                return None
            if not ensure_path(other, stat.S_ISDIR, absent=True):
                return None
            roots.append(other)
    in_system = False
    candidates = []
    inspected = 0
    for root in roots:
        if not ensure_path(root, stat.S_ISDIR, absent=True):
            continue
        folder = root / system
        if not ensure_path(folder, stat.S_ISDIR, absent=True):
            continue
        if rom.is_relative_to(folder):
            in_system = True
        todo = [folder]
        while todo:
            p = todo.pop()
            for q in p.iterdir():
                inspected += 1
                if inspected > 65536:
                    return None
                m = mode(q)
                if stat.S_ISLNK(m):
                    # Could conceal another same-named game, or a different ROM.
                    return None
                if stat.S_ISDIR(m):
                    todo.append(q)
                elif q.stem.casefold() == rom.stem.casefold():
                    if lite_board() and system in LITE_CORE_ROMS and q.suffix.casefold() not in (
                            LITE_CORE_ROMS[system][1] | {".zip",".7z",".bin",".smd"}):
                        continue
                    candidates.append(q)
                    if len(candidates) > 1:
                        return None
    if not in_system or candidates != [rom] or not ensure_path(rom, stat.S_ISREG):
        return None
    h = hashlib.sha256()
    with os.fdopen(os.open(rom, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as f:
        a = os.fstat(f.fileno())
        if not stat.S_ISREG(a.st_mode) or not 1 <= a.st_size <= MAX_ROM:
            return None
        length = 0
        for b in iter(lambda: f.read(256 * 1024), b""):
            length += len(b)
            if length > MAX_ROM:
                return None
            h.update(b)
        z = os.fstat(f.fileno())
    if length != a.st_size or (z.st_size, z.st_mtime_ns) != (a.st_size, a.st_mtime_ns):
        return None
    return h.hexdigest()


def matching_raw(folder, stem):
    for p in folder.iterdir():
        if p.stem.casefold() != stem or p.suffix.casefold() not in (
                SAVE_EXT | ({".flash"} if lite_board() else set())):
            continue
        ensure_path(p, stat.S_ISREG)
        yield p


def any_raw(folder, stem):
    # Exhaust the scan, including if a regular save appears before a symlink.
    files=list(matching_raw(folder, stem))
    if lite_board() and len({f.suffix.casefold() for f in files})!=len(files):
        raise Unsafe("duplicate raw save names/case aliases")
    return bool(files)


def supported(system, core_path, rom):
    if lite_board():
        allowed = LITE_CORE_ROMS.get(system)
        if not allowed:
            return False
        cores, exts = allowed
    else:
        allowed = CORE_ROMS.get(system)
        if not allowed:
            return False
        core, exts = allowed
        cores = {core}
    return (core_name(core_path) in cores and rom.suffix.lower() in exts
            and rom.is_absolute() and ".." not in rom.parts)


def opted_in(data):
    settings = read_small(data / "banana/settings.conf")
    choices = [v for k, v in lines(settings) if k == b"console_raw_saves"]
    # Fresh Lite default is the scoped route. Respect any explicit prior
    # opt-out; already-owned scoped progress remains accessible as before.
    return choices == [b"on"] or (lite_board() and not choices)


def receipt_path(data, system, stem):
    key = hashlib.sha256(f"{system}:{stem.casefold()}".encode("utf-8", "surrogateescape")).hexdigest()
    return data / "banana/raw-console-saves" / f"{key}.json"


def has_owned_raw(data, system, stem):
    p = receipt_path(data, system, stem)
    if not mode(p):
        return False
    ensure_path(p, stat.S_ISREG)
    group = data / "saves" / system
    return ensure_path(group, stat.S_ISDIR, absent=True) and any_raw(group, stem.casefold())


def policy(data, system, core_path, rom, cfg, template):
    group = namespace(system, core_path)
    if not supported(system, core_path, rom):
        if lite_board() and group != system:
            raise Unsafe("alternate Mega Drive core needs a verified standalone ROM for separate native saves")
        if lite_board() and system in LITE_CORE_ROMS and has_owned_raw(data, group, rom.stem):
            raise Unsafe("a scoped save already exists; this core/archive format is not qualified")
        return ""
    owned = has_owned_raw(data, group, rom.stem)
    if paired(data):
        if owned or group != system:
            raise Unsafe("a scoped or incompatible core save needs an unpaired card until Home sync is compatible")
        return ""
    if not opted_in(data) and not owned:
        if group != system:
            raise Unsafe("this alternate core requires separate native saves; scoped saves are disabled")
        return ""
    # Turning the experiment off stops new reservations, not access to a
    # pre-existing, exactly owned save. select() proves its ROM and path again.
    if cfg_allows(data, cfg, (), template):
        return "candidate"
    if owned or group != system:
        raise Unsafe("a scoped/incompatible core save needs the original save-directory settings before launching")
    return "override"


def select(data, run, system, core_path, rom, cfg, overrides, template=Path("/etc/banana/retroarch.cfg")):
    stem = rom.stem
    if not stem or stem.startswith(".") or any(ord(c) < 32 or ord(c) == 127 for c in rom.name):
        return None
    if policy(data, system, core_path, rom, cfg, template) != "candidate":
        return None
    group = namespace(system, core_path)
    owned = has_owned_raw(data, group, stem)
    try:
        override_safe = cfg_allows(data, cfg, overrides, template)
    except OSError:
        override_safe = False
    if not override_safe:
        if owned or group != system:
            raise Unsafe("a scoped/incompatible core save cannot use this game/core override")
        return None
    saves = data / "saves"
    ensure_path(saves, stat.S_ISDIR)
    folded = stem.casefold()
    if any_raw(saves, folded):
        if owned or (lite_board() and group != system):
            raise Unsafe("both flat and scoped/core-specific raw saves; neither was opened automatically")
        if lite_board():
            # Preserve the already-used legacy route only when the currently
            # visible title is unambiguous. Do not guess between another
            # system's same-named old flat file and this ROM.
            identities=[]
            count=0
            for folder in (data/"roms").iterdir():
                if not stat.S_ISDIR(mode(folder)):
                    if stat.S_ISLNK(mode(folder)):
                        raise Unsafe("unverified ROM folder for legacy flat save")
                    continue
                for root,dirs,files in os.walk(folder,followlinks=False):
                    for sub in dirs:
                        ensure_path(Path(root)/sub,stat.S_ISDIR)
                    for name in files:
                        count+=1
                        if count>65536:raise Unsafe("ROM tree too large to disambiguate flat save")
                        f=Path(root)/name
                        if f.stem.casefold()==folded and f.suffix.casefold() not in (".png",".jpg",".jpeg",".xml",".txt",".nfo"):
                            ensure_path(f,stat.S_ISREG);identities.append(f)
            if identities != [rom]:
                raise Unsafe("legacy flat save has ambiguous ROM identity; neither file was moved")
        return None
    # Old core directories, including renamed core labels, are never guessed.
    # Do not mistake another supported console's namespaced save as a flat/core one.
    for legacy in saves.iterdir():
        protected = ({x.split("/")[0] for x in known_groups()} | {"gba", "nds"})
        if lite_board():
            protected |= {"psx","psp","dreamcast","pcenginecd","pc98","n64","c64","msx","dos",
                          "saturn","fbneo","pico-8","cdata","easyrpg","mkxp","scummvm","3ds"}
        if legacy.name.casefold() in protected:
            continue
        m = mode(legacy)
        if stat.S_ISDIR(m) and any_raw(legacy, folded):
            raise Unsafe("existing core-folder raw save; use legacy layout without regrouping")
        if stat.S_ISLNK(m):
            return None
    try:
        digest = verify_rom(data, run, system, rom)
    except (Unsafe, OSError):
        digest = None
    if not digest:
        if owned or group != system or lite_board():
            raise Unsafe("a scoped/incompatible core save cannot be opened; this ROM path is no longer unambiguous")
        return None
    grouped = saves / group
    if group != system:
        mkdir_safe(grouped.parent)
    existing = ensure_path(grouped, stat.S_ISDIR, absent=True)
    current = any_raw(grouped, folded) if existing else False
    meta = data / "banana/raw-console-saves"
    mkdir_safe(meta)
    receipt = receipt_path(data, group, stem)
    target = json.dumps({"stem": stem, "sha256": digest}, sort_keys=True).encode("ascii") + b"\n"
    if mode(receipt):
        if read_small(receipt) != target:
            if owned or group != system or lite_board():
                raise Unsafe("a scoped save belongs to different ROM bytes; it was not opened")
            return None
    elif current:
        if owned or group != system or lite_board():
            raise Unsafe("existing save ownership became unavailable; nothing was opened")
        return None                                # existing without proof, never adopted
    else:
        if not opted_in(data) or paired(data):
            return None
        try:
            fd = os.open(receipt, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        except FileExistsError:
            if read_small(receipt) != target:
                return None
        else:
            with os.fdopen(fd, "wb") as f:
                f.write(target)
                f.flush()
                os.fsync(f.fileno())
            sync_directory(meta)
    mkdir_safe(grouped)
    any_raw(grouped, folded)                        # recheck after opening the folder
    return grouped


def sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        try:
            os.fsync(fd)
        except OSError as err:
            if err.errno not in {errno.EINVAL, errno.ENOTSUP}:
                raise
            os.sync()   # some card filesystems do not implement directory fsync
    finally:
        os.close(fd)


def atomic(path, data):
    m = mode(path)
    if m and not stat.S_ISREG(m):
        raise Unsafe(f"unsafe config: {path}")
    fd, t = tempfile.mkstemp(prefix=".banana-console-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            if m and stat.S_IMODE(os.fstat(f.fileno()).st_mode) != stat.S_IMODE(m):
                os.fchmod(f.fileno(), stat.S_IMODE(m))
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(t, path)
        sync_directory(path.parent)
    finally:
        Path(t).unlink(missing_ok=True)


def guard(data, cfg, folder=None):
    marker = cfg.parent / ".banana-console-save-dir.keep"
    flat = os.fsencode(data / "saves")
    allowed = {os.fsencode(data / "saves" / s) for s in known_groups()}
    if folder:
        dest = os.fsencode(folder)
        if dest not in allowed or mode(marker):
            raise Unsafe("unexpected pending save-directory guard")
        found = [l for l in read_small(cfg).splitlines(keepends=True)
                 if list(lines(l)) and list(lines(l))[0][0] == PATH_KEY]
        if len(found) != 1 or list(lines(found[0])) != [(PATH_KEY, flat)]:
            raise Unsafe("save config changed before launch")
        record = {"dir": os.fsdecode(dest), "line_hex": found[0].hex()}
        atomic(marker, json.dumps(record).encode("ascii") + b"\n")
        return
    if not mode(marker):
        return
    try:
        record = json.loads(read_small(marker))
        scoped = os.fsencode(record["dir"])
        replacement = bytes.fromhex(record["line_hex"])
        if scoped not in allowed or list(lines(replacement)) != [(PATH_KEY, flat)] \
                or replacement.splitlines(keepends=True) != [replacement]:
            raise ValueError
    except (ValueError, KeyError, TypeError) as exc:
        raise Unsafe("invalid save-directory guard") from exc
    original = read_small(cfg)
    kept = []
    at = None
    for line in original.splitlines(keepends=True):
        if list(lines(line)) == [(PATH_KEY, scoped)]:
            if at is None:
                at = len(kept)
        else:
            kept.append(line)
    if at is not None:
        # If a user set another explicit path since then, preserve it. Existing
        # global options and all savestate keys remain byte-for-byte.
        if not any(k == PATH_KEY for k, _ in lines(b"".join(kept))):
            if at < len(kept) and not replacement.endswith(b"\n"):
                replacement += b"\n"
            kept.insert(at, replacement)
        atomic(cfg, b"".join(kept))
    marker.unlink()
    sync_directory(marker.parent)


def gba_guard(data, rom, core):
    if not lite_board():
        return
    if core_name(core) not in ("gpsp","mgba"):
        raise Unsafe("this GBA core has no qualified shared raw-save format")
    if not rom.stem or ".." in rom.parts or not rom.is_relative_to(data/"roms/gba"):
        raise Unsafe("GBA title is outside the canonical shelf; no automatic save import")
    ensure_path(rom, stat.S_ISREG)
    folder=data/"roms/gba"
    seen=0;matches=[]
    for directory,dirs,files in os.walk(folder,followlinks=False):
        for item in dirs:ensure_path(Path(directory)/item,stat.S_ISDIR)
        for item in files:
            seen+=1
            if seen>65536:raise Unsafe("GBA ROM list too large to verify title names")
            p=Path(directory)/item
            if p.stem.casefold()==rom.stem.casefold() and p.suffix.casefold() in (".gba",".zip",".7z"):
                ensure_path(p,stat.S_ISREG);matches.append(p)
    if matches != [rom]:
        raise Unsafe("ambiguous GBA ROM basename; no shared file was selected")
    root=data/"saves"
    ensure_path(root,stat.S_ISDIR)
    group=root/"gba"
    mkdir_safe(group)
    same=[p for p in matching_raw(group,rom.stem.casefold()) if p.suffix.casefold()==".srm"]
    canonical=group/(rom.stem+".srm")
    for p in same:
        if p!=canonical or p.stat().st_size not in (512,8192,32768,65536,131072):
            raise Unsafe("GBA canonical file has an ambiguous name or unsupported raw size")
    if not same:
        for folder in (root, *(root/x for x in ("gpSP","mGBA","VBA Next","VBA-M","Meteor"))):
            if mode(folder) and ensure_path(folder,stat.S_ISDIR) and any_raw(folder,rom.stem.casefold()):
                raise Unsafe("legacy GBA save exists; confirm ROM ownership before importing, never copy by name")


def state_scope(data,system,core,frontend,overrides=()):
    if not lite_board() or not core_name(core) or not re.fullmatch(r"[a-z0-9_-]+",system):
        return None
    if frontend not in ("retroarch","bananafront") or system=="psx":
        return None # exact PS1 helper owns its existing emulator-specific path
    p=data/"states"
    mkdir_safe(p)
    for name in (system,core_name(core),frontend):
        p=p/name;mkdir_safe(p)
    expected = {b"savestate_directory":os.fsencode(p),b"sort_savestates_enable":b"false",
                b"sort_savestates_by_content_enable":b"false",b"savestates_in_content_dir":b"false",
                b"block_sram_overwrite":b"true"}
    seen=0
    for candidate in overrides:
        if not candidate:continue
        pending=[Path(candidate)]
        while pending:
            f=pending.pop()
            if not mode(f):continue
            if stat.S_ISDIR(mode(f)):
                ensure_path(f,stat.S_ISDIR)
                pending.extend(f.iterdir())
                continue
            seen+=1
            if seen>4096:raise Unsafe("state override set too large")
            ensure_path(f,stat.S_ISREG)
            if f.suffix!=".cfg":continue
            for k,v in lines(read_small(f)):
                if k in expected and v!=expected[k]:
                    raise Unsafe("state directory override conflicts with this emulator's private state path")
    return p


def main():
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=("policy", "select", "select-guard", "guard", "recover", "gba", "states"))
    p.add_argument("--data", type=Path, default=Path("/data"))
    p.add_argument("--run", type=Path, default=Path("/run/banana"))
    p.add_argument("--template", type=Path, default=Path("/etc/banana/retroarch.cfg"))
    p.add_argument("--system", default="")
    p.add_argument("--core", default="")
    p.add_argument("--rom", type=Path, default=Path("."))
    p.add_argument("--override", action="append", default=[])
    p.add_argument("--folder", type=Path)
    p.add_argument("--frontend",default="")
    args = p.parse_args()
    d = args.data
    cfg = d / "retroarch/retroarch.cfg"
    try:
        if board_name() in SM7750_BOARDS and (d != Path("/data") or not lite_board()):
            raise ValueError("SM7750 model/data/game session not admitted; no legacy save fallback")
        if args.action == "policy":
            # Read the untouched config before the legacy sort normalizer.
            print(policy(d, args.system, args.core, args.rom, cfg, args.template))
        elif args.action in ("select", "select-guard"):
            combined = args.action == "select-guard"
            if combined and board_name() != "duolite":
                raise Unsafe("combined save setup requires Duo Lite")
            selected = select(d, args.run, args.system, args.core, args.rom, cfg, args.override, args.template)
            if selected:
                # Publish the path only after the existing recovery journal is durable.
                if combined:
                    guard(d, cfg, selected)
                print(selected)
        elif args.action == "gba":
            gba_guard(d,args.rom,args.core)
        elif args.action == "states":
            folder=state_scope(d,args.system,args.core,args.frontend,args.override)
            if folder:print(folder)
        else:
            if args.action == "guard" and not args.folder:
                p.error("guard needs --folder")
            guard(d, cfg, args.folder if args.action == "guard" else None)
    except (OSError, ValueError) as err:
        print(f"BananaOS: raw save path not safe: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
