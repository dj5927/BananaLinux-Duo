#!/usr/bin/env python3
# Generate/verify only the local public-source owner-clean Buildroot profile.
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import sys

ROOT = Path(__file__).resolve().parents[2]
SEED = Path("buildroot/configs/banana_duolite_public_seed_defconfig")
MANIFEST = Path("tools/duolite/public-source-omissions.json")
OWNER_GENERATOR = Path("tools/duolite/prepare-owner-clean-config.py")
SCHEMA = "duolite-public-source-omissions-v1"
CORES = frozenset({
    'BR2_PACKAGE_LIBRETRO_BANANANES',
    'BR2_PACKAGE_LIBRETRO_BEETLE_NGP',
    'BR2_PACKAGE_LIBRETRO_BEETLE_PCE_FAST',
    'BR2_PACKAGE_LIBRETRO_BEETLE_WSWAN',
    'BR2_PACKAGE_LIBRETRO_FCEUMM',
    'BR2_PACKAGE_LIBRETRO_GAMBATTE',
    'BR2_PACKAGE_LIBRETRO_GENESIS_PLUS_GX',
    'BR2_PACKAGE_LIBRETRO_GPSP',
    'BR2_PACKAGE_LIBRETRO_KAIRO98',
    'BR2_PACKAGE_LIBRETRO_MGBA',
    'BR2_PACKAGE_LIBRETRO_PCSX_REARMED',
    'BR2_PACKAGE_LIBRETRO_PICODRIVE',
    'BR2_PACKAGE_LIBRETRO_SNES9X',
    'BR2_PACKAGE_LIBRETRO_SWANSTATION',
})
WITHHELD = frozenset({
    "BR2_PACKAGE_BANANA_NANODS",
    "BR2_PACKAGE_LIBRETRO_FBNEO",
    "BR2_PACKAGE_LIBRETRO_CHEATS_NDS",
    "BR2_BANANA_DUOLITE_BANANADS_NATIVE_PILOT",
    "BR2_PACKAGE_DUO_EASYRPG_PLAYER",
    "BR2_PACKAGE_BANANA_GBADS",
    "BR2_PACKAGE_BANANA_DUCKSTATION",
    "BR2_PACKAGE_BANANA_NATIVE3DS",
})

def fail(message):
    raise ValueError(message)

def local(root, rel):
    path = root / rel
    if not path.is_file() or path.is_symlink() or path.resolve() != path:
        fail("missing or unsafe source input: " + str(rel))
    return path

def configured_cores(text):
    return frozenset(line[:-2] for line in text.splitlines()
                     if line.startswith("BR2_PACKAGE_LIBRETRO_") and line.endswith("=y"))

def verify_selected(text):
    wanted = configured_cores(text)
    if wanted != CORES:
        fail("unexpected libretro core selection (public local 14-candidate profile)")
    if any(k + "=y" in text.splitlines() for k in WITHHELD):
        fail("unqualified package selected")

def audit_export(root):
    root = root.absolute()
    if root.resolve() != root or not root.is_dir():
        fail("public source export must be a canonical directory")
    meta = json.loads(local(root, MANIFEST).read_text(encoding="utf-8"))
    if meta.get("schema") != SCHEMA or not isinstance(meta.get("omitted"), list):
        fail("unrecognized source omission manifest")
    seen = set()
    for item in meta["omitted"]:
        name = item.get("path")
        if not isinstance(name, str) or not name or name.startswith("/") or "\\" in name:
            fail("bad omission path")
        rel = PurePosixPath(name)
        if any(c in ("", ".", "..") for c in name.split("/")) or rel.as_posix() != name or name in seen:
            fail("bad or repeated omission path")
        seen.add(name)
        if os.path.lexists(root / rel):
            fail("private/unqualified source input must be omitted: " + name)
    # No reuse of the existing private workflow or feed, even if a new filename appears later.
    if os.path.lexists(root / ".github/workflows") or os.path.lexists(root / "ota"):
        fail("private release workflow/feed directory not allowed in initial public source export")
    repack = meta.get("reviewed_kairo98_repack")
    if not isinstance(repack, dict) or repack.get("path") != "system/kairo98/kairo98-banana-native-1.6.3-1.tar.gz" or repack.get("sha256") != "021ec5c90847c8cd5732bb048728b17f5043176932de7232d4e27da6d0050843":
        fail("unreviewed Kairo98 source repack record")
    if hashlib.sha256(local(root, Path(repack["path"])).read_bytes()).hexdigest() != repack["sha256"]:
        fail("unreviewed Kairo98 source repack bytes")
    seed = local(root, SEED).read_bytes()
    if hashlib.sha256(seed).hexdigest() != meta.get("public_seed_sha256"):
        fail("unreviewed public seed digest")
    text = seed.decode("utf-8")
    verify_selected(text)
    return text

def owner_generator(root):
    spec = importlib.util.spec_from_file_location("owner_clean_config", local(root, OWNER_GENERATOR))
    c = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(c)
    return c

FORCE_HASH = "BR2_DOWNLOAD_FORCE_CHECK_HASHES"
def strict_public_seed(seed, c):
    # Keep the reviewed input seed/hash unchanged. Override only the generated
    # public qualification profile, and require the resolved Kconfig to agree.
    lines = [line for line in seed.splitlines() if c.symbol(line) != FORCE_HASH]
    return "\n".join(lines + [FORCE_HASH + "=y"]) + "\n"

def generate(root, out):
    seed = audit_export(root)
    c = owner_generator(root)
    config = c.generate(out, strict_public_seed(seed, c))
    generated = config.read_text(encoding="utf-8")
    verify_selected(generated)
    if FORCE_HASH + "=y" not in generated.splitlines():
        fail("public force-source-hashes setting missing")
    if any(k + "=y" in generated.splitlines() for k in c.DISABLED):
        fail("firmware or factory image package selected")
    return config

def verify(root, config):
    seed = audit_export(root)
    c = owner_generator(root)
    cfg = config.absolute()
    mark = cfg.parent / c.SENTINEL
    if cfg.resolve() != cfg or not cfg.is_file() or cfg.is_symlink() or cfg.name != ".config":
        fail("expected actual local resolved .config")
    if mark.resolve() != mark or mark.is_symlink() or not mark.is_file() or mark.read_text(encoding="utf-8") != c.STAMP:
        fail("owner-clean build marker missing")
    actual = cfg.read_text(encoding="utf-8")
    verify_selected(actual)
    if FORCE_HASH + "=y" not in actual.splitlines():
        fail("public resolved force-source-hashes setting missing")
    c.verify(actual, strict_public_seed(seed, c))
    return True

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--out", type=Path)
    g.add_argument("--verify", type=Path)
    args = p.parse_args()
    try:
        if args.out:
            print(generate(ROOT, args.out))
        else:
            verify(ROOT, args.verify)
            print("Public local owner-clean profile: 14 candidate cores, no firmware/factory packages")
    except (OSError, ValueError) as e:
        sys.exit(str(e))
