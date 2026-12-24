#!/usr/bin/env python3
"""Use the real banana-ui choices builder against a Lite image capability fixture."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
UI = Path(sys.argv[1]).resolve()
COMMON = ROOT / "system/rootfs/etc/banana/systems.conf"

with tempfile.TemporaryDirectory(prefix="lite-emulator-ui-") as tmp:
    t = Path(tmp)
    for d in ("roms", "data", "cores"):
        (t / d).mkdir()
    for name in ("gambatte", "gpsp", "mgba", "fceumm", "banananes", "snes9x", "picodrive", "genesis_plus_gx"):
        (t / "cores" / (name + "_libretro.so")).touch()
    stock = t / "qualified.conf"
    text = COMMON.read_text()
    groups = text.split("\n[")
    keep = {"gba", "gb", "gbc", "nes", "snes", "megadrive", "ports"}
    stock.write_text("\n".join("[" + s for s in groups[1:] if s.partition("]")[0] in keep))
    for board in ("duolite", "rgds", "rgds-plus"):
        out = subprocess.run([str(UI), "--assets", str(ROOT / "ui/assets/rnds"),
            "--splash", str(ROOT / "ui/assets/splash"), "--banana", str(ROOT / "ui/assets/banana"),
            "--systems", str(COMMON), "--roms", str(t / "roms"), "--data", str(t / "data"),
            "--headless", str(t) + "/", "--size", "640x480", "--script", "duolite-emulator-choices-check"],
            env={**os.environ, "BANANA_BOARD": board, "BANANA_QUALIFIED_SYSTEMS": str(stock),
                 "BANANA_RA_CORE_DIRS": str(t / "cores")}, check=True, text=True, capture_output=True)
        assert "PASS " in out.stderr, out.stderr
        print(out.stderr.strip().splitlines()[-1])
