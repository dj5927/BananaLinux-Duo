#!/usr/bin/env python3
"""Offline fixture tests; supplied ARM .so and notices are test inputs only."""
import argparse
import importlib.util
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile

REPO = Path(__file__).resolve().parents[2]
BOARD = REPO / "buildroot/board/duolite"
COMMON = REPO / "system/rootfs/etc/banana/systems.conf"


def load(name):
    spec = importlib.util.spec_from_file_location(name, BOARD / (name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def rejects(call, contains):
    try:
        call()
    except ValueError as e:
        assert contains in str(e), str(e)
    else:
        raise AssertionError("matched forbidden candidate: " + contains)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--fixture-root", type=Path, required=True,
                   help="Read-only directory of previously verified ARM core and notice fixtures")
    options = p.parse_args()
    q = load("qualify-systems")
    verifier = load("verify-portable-core-stage")
    disk = verifier.helper("verify-duolite-ab")
    with tempfile.TemporaryDirectory(prefix="portable-test-") as d:
        work = Path(d)
        stage = work / "target"
        shutil.copytree(options.fixture_root, stage)
        source = COMMON.read_text()
        render, hidden = q.render(source, stage)
        assert not set(q.PORTABLE_SHELVES) & set(hidden)
        for core in verifier.ACTIVE:
            assert q.arm64_elf(stage, f"{q.COREDIR}/{core}_libretro.so")
        common = re.search(r"(?ms)^\[pcengine\].*?(?=^\[)", render).group()
        assert " iso" not in common
        assert "ext = cue ccd chd toc m3u iso\n" in render
        for key in ("nds", "psp", "fbneo", "easyrpg", "mkxp"):
            assert key in hidden

        # Confined marker; absence/wrong contents must not assert ISO.
        mark = stage / q.PCE_ISO
        saved = mark.read_bytes()
        mark.write_bytes(saved + b"incorrect")
        assert "ext = cue ccd chd toc m3u iso\n" not in q.render(source, stage)[0]
        mark.write_bytes(saved)

        # Bad header, valid-looking truncated header, wrong dynamic architecture,
        # in-tree symlink, missing and altered notice, wrong stock launcher.
        core = stage / q.portable_files("mednafen_wswan")[0]
        original = core.read_bytes()
        amended = bytearray(original)
        struct.pack_into("<H", amended, 18, 62)
        for data in (b"not-elf", original[:64], bytes(amended)):
            core.write_bytes(data)
            bad, hidden = q.render(source, stage)
            assert {"wonderswan", "wonderswancolor"} <= set(hidden)
            assert "[pcengine]" in bad and "[ngp]" in bad and "[psx]" in bad
        core.write_bytes(original)
        swap = stage / "other-core"
        swap.write_bytes(original)
        core.unlink()
        core.symlink_to(swap)
        assert {"wonderswan", "wonderswancolor"} <= set(q.render(source, stage)[1])
        core.unlink(); core.write_bytes(original); swap.unlink()
        note = stage / next(iter(q.portable_files("mednafen_wswan")[1]))
        text = note.read_bytes()
        note.unlink()
        assert "wonderswan" in q.render(source, stage)[1]
        note.write_bytes(text + b"corrupt")
        assert "wonderswan" in q.render(source, stage)[1]
        note.write_bytes(text)
        false_route = source.replace("run-retroarch mednafen_wswan %ROM%", "run-retroarch gpsp %ROM%")
        assert {"wonderswan", "wonderswancolor"} <= set(q.render(false_route, stage)[1])

        reg = stage / "etc/banana/systems.conf"
        reg.write_text(render)
        plain = work / "fixture.squashfs"
        subprocess.run(["mksquashfs", str(stage), str(plain), "-noappend", "-comp", "lz4", "-processors", "1",
                        "-quiet", "-no-progress"], check=True, stdout=subprocess.DEVNULL)
        report = verifier.verify(stage, COMMON, plain)
        assert report["slot_bytes"] == 1 << 30 and report["headroom_bytes"] >= verifier.MIN_RESERVE
        assert len(report["artifacts"]) == 2 + 4 + sum(len(x["notices"]) for x in q.PORTABLE.values())
        # A different, still valid ELF cannot stand in for the exact packed input.
        core.write_bytes(original + b"fixture-size-changed")
        assert q.portable_core_ok(stage, "mednafen_wswan")
        rejects(lambda: verifier.verify(stage, COMMON, plain), "packed receipt differs")
        core.write_bytes(original)
        # Even a BIOS not referenced by the manifest must be rejected in the packed file.
        bios = stage / "etc/banana/syscard3.pce"
        bios.write_bytes(b"this fixture name is forbidden")
        with_bios = work / "fixture-bios.squashfs"
        subprocess.run(["mksquashfs", str(stage), str(with_bios), "-noappend", "-comp", "lz4", "-processors", "1",
                        "-quiet", "-no-progress"], check=True, stdout=subprocess.DEVNULL)
        rejects(lambda: verifier.verify(stage, COMMON, with_bios), "commercial BIOS")
        # Size boundary tests are sparse, not real 1 GiB image files.
        sparse = work / "cap.squashfs"
        with plain.open("rb") as source_file:
            header = source_file.read(96)
        sparse.write_bytes(header)
        limit = (1 << 30) - verifier.MIN_RESERVE
        with sparse.open("r+b") as f:
            f.truncate(limit)
        assert verifier.capacity(sparse, disk)["headroom_bytes"] == verifier.MIN_RESERVE
        with sparse.open("r+b") as f:
            f.truncate(limit + 1)
        rejects(lambda: verifier.capacity(sparse, disk), "16 MiB reserve")
        with sparse.open("r+b") as f:
            f.truncate((1 << 30) + 1)
        rejects(lambda: verifier.capacity(sparse, disk), "1 GiB slot")
    print("PASS real AArch64 core ELF admission, notices, scoped shelves, PCE-CD, actual packed byte equality, BIOS denial and 1 GiB headroom")


if __name__ == "__main__":
    main()
