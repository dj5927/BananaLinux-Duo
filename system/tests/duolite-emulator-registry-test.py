#!/usr/bin/env python3
"""Verify the real qualifier/merge entrypoints with a throwaway image and card."""
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

REPO = Path(__file__).resolve().parents[2]
BOARD = REPO / "buildroot/board/duolite"
MERGE = REPO / "system/rootfs/usr/libexec/banana/systems-merge"
COMMON = REPO / "system/rootfs/etc/banana/systems.conf"


def elf(machine):
    return b"\x7fELF\x02\x01" + bytes(10) + struct.pack("<HH", 3, machine)


with tempfile.TemporaryDirectory(prefix="lite-emulator-registry-") as tmp:
    work = Path(tmp)
    root = work / "target"
    image = root / "etc/banana/systems.conf"
    withheld = image.with_suffix(".withheld")

    def put(path, content, mode):
        file = root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(content)
        file.chmod(mode)

    def qualify(common=COMMON):
        subprocess.run([sys.executable, "-B", str(BOARD / "qualify-systems.py"),
                       "--common", str(common), "--target", str(root)], check=True, capture_output=True)
        return image.read_text()

    def merge(profile=withheld):
        out = work / "merged"
        subprocess.run(["sh", str(MERGE), str(image), str(card), str(out),
                        str(image.with_suffix(".history")), str(profile)], check=True, capture_output=True)
        return out.read_text()

    put("etc/banana/systems.conf", b"", 0o644)
    for prog in ("run-store-app", "run-retroarch", "run-nintendo-3ds", "run-nds", "run-rpg", "peel-3ds"):
        put("usr/libexec/banana/" + prog, b"#!/bin/sh\n", 0o755)
    put("usr/bin/retroarch", elf(183), 0o755)
    put("usr/lib/libretro/gpsp_libretro.so", elf(183), 0o644)
    put("bin/bash", elf(62), 0o755)
    installed = qualify()
    assert "[gba]" in installed and "[storeapps]" not in installed
    put("bin/bash", elf(183), 0o644)
    assert "[storeapps]" not in qualify()
    put("bin/bash", elf(183), 0o755)
    installed = qualify()
    assert "[storeapps]" in installed and "storeapps" not in withheld.read_text().splitlines()
    assert not any(f"[{key}]" in installed for key in ("n3ds", "nds", "psp", "dreamcast", "easyrpg", "mkxp"))
    assert {"n3ds", "nds", "psp", "dreamcast", "easyrpg", "mkxp"}.issubset(withheld.read_text().splitlines())
    # Even a shaped v2.0.2 ARM core and compat table cannot qualify the PSP runtime.
    put("usr/lib/libretro/ppsspp_libretro.so", elf(183), 0o644)
    put("usr/share/banana/ppsspp-2.0.2/compat.ini", b"[fixture]\n", 0o644)
    assert "[psp]" not in qualify()
    candidate_registry = work / "ppsspp.conf"
    candidate_registry.write_text(COMMON.read_text().replace("run-easyemu psp %ROM%", "run-retroarch ppsspp %ROM%"))
    assert "[psp]" not in qualify(candidate_registry)
    installed = qualify()
    assert "[gba]" in installed
    # Including either PC-98 payload alone is not physical ownership proof.
    put("usr/lib/libretro/np2kai_libretro.so", elf(183), 0o644)
    put("usr/lib/libretro/kairo98_libretro.so", elf(183), 0o644)
    assert "[pc98]" not in qualify()
    assert "pc98" in withheld.read_text().splitlines()
    card = work / "card.conf"
    original = ("[n3ds]\nfolder = My 3DS\n[nds]\nfolder = nds2\n[gba]\nfolder = My GBA\n"
                "[psp]\nrun = /usr/libexec/banana/run-retroarch ppsspp %ROM%\n"
                "[pc98]\nfolder = old PC98\n"
                "[my-port]\nname = My Port\nrun = /data/my-tool %ROM%\n")
    card.write_text(original)
    data = merge()
    assert "[n3ds]" not in data and "[nds]" not in data and "[pc98]" not in data and "[psp]" not in data
    assert "[storeapps]" in data and "[my-port]" in data and "folder = My GBA" in data
    legacy = merge(work / "no-withheld")
    assert "[n3ds]" in legacy and "[nds]" in legacy and "[my-port]" in legacy
    assert card.read_text() == original
    print("PASS Lite stage: ARM64 Bash path, no wrapper-only emulator, old card cannot revive withheld systems, custom routes preserved")
