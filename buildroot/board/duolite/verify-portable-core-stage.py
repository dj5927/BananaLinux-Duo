#!/usr/bin/env python3
"""Offline proof for an already built optional Lite target and SquashFS; no writes."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
MIN_RESERVE = 16 << 20
USER_ONLY_ASSET = re.compile(r"(?:syscard[123]?[^/]*\.pce|scph[0-9]+\.bin|psxonpsp660\.bin)$", re.IGNORECASE)
ACTIVE = ("gpsp", "mgba", "gambatte", "fceumm", "banananes", "snes9x", "picodrive", "genesis_plus_gx")


def helper(name):
    spec = importlib.util.spec_from_file_location(name, HERE / (name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def require(condition, message):
    if not condition:
        raise ValueError(message)


def capacity(payload, disk):
    with disk.local(payload) as f:
        packed = os.fstat(f.fileno()).st_size
        used = disk.root_used(f, 0, "portable candidate")
        per_slot = disk.PARTS[1][1] * disk.S
        require(per_slot == 1 << 30 and disk.PARTS[2][1] * disk.S == per_slot,
                "Lite root capacity changed")
        require(used <= packed <= per_slot - MIN_RESERVE,
                "compressed SquashFS exceeds the safe 1 GiB slot and 16 MiB reserve")
    return {"slot_bytes": per_slot, "squashfs_bytes": packed,
            "bytes_used_field": used, "headroom_bytes": per_slot - packed}


def exact_from_payload(payload, entry, expected_file):
    with expected_file.open("rb") as f:
        expected = f.read()
    with subprocess.Popen(["timeout", "12", "unsquashfs", "-cat", str(payload), entry],
                          stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL) as proc:
        try:
            data = proc.stdout.read(len(expected) + 1)
            require(data == expected and proc.wait(timeout=10) == 0, "packed receipt differs: " + entry)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
    return hashlib.sha256(expected).hexdigest()


def verify(root, common, packed):
    q = helper("qualify-systems")
    disk = helper("verify-duolite-ab")
    require(root.is_absolute() and root == root.resolve(strict=True) and root.is_dir() and
            root != Path("/") and root.parts[1:2] not in (("dev",), ("sys",), ("proc",)),
            "expected a dedicated canonical staging directory")
    stats = capacity(packed, disk)
    require((root / "etc/banana/board").read_text() == "duolite\n", "not a Lite staging tree")
    registry = "etc/banana/systems.conf"
    live_reg = q.get(root, registry)
    built_reg, withheld = q.render(common.read_text(), root)
    require(live_reg is not None and live_reg.read_text() == built_reg, "stale or custom packed stock registry")
    require(not set(q.PORTABLE_SHELVES) & set(withheld), "optional portable core shelf withheld")
    require(re.search(r"(?m)^ext = cue ccd chd toc m3u iso$", built_reg) is not None, "PCE-CD ISO evidence missing")
    files = {registry, q.PCE_ISO}
    if q.kairo_admitted(root):
        require("pc98" not in withheld,"Kairo stock shelf withheld")
        files.update({q.KAIRO_CORE,q.KAIRO_MARKER,*q.KAIRO_NOTICES})
    for core in ACTIVE:
        require(q.arm64_elf(root, f"{q.COREDIR}/{core}_libretro.so"), "existing core missing: " + core)
    for core in q.PORTABLE:
        binary, notes = q.portable_files(core)
        files.add(binary)
        files.update(notes)
    for line in subprocess.check_output(["unsquashfs", "-ls", str(packed)], text=True, timeout=30).splitlines():
        require(not USER_ONLY_ASSET.fullmatch(Path(line).name), "commercial BIOS must be user-supplied")
    return dict(stats, artifacts={entry: exact_from_payload(packed, entry, root / entry) for entry in sorted(files)})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--target", type=Path, required=True)
    p.add_argument("--common", type=Path, required=True)
    p.add_argument("--squashfs", type=Path, required=True)
    a = p.parse_args()
    try:
        print(json.dumps(verify(a.target, a.common, a.squashfs), indent=2, sort_keys=True))
    except (ValueError, OSError, subprocess.SubprocessError) as e:
        p.exit(1, f"Duo Lite portable staging refused: {e}\n")


if __name__ == "__main__":
    main()
