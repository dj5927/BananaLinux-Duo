#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
import importlib.util
from pathlib import Path
import tempfile

LIB=Path(__file__).resolve().parents[1]/"rootfs/usr/libexec/banana/flycast2021-lite-storage.py"
spec=importlib.util.spec_from_file_location("storage",LIB)
s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)
with tempfile.TemporaryDirectory() as t:
    root=Path(t)
    for path in ("roms/dreamcast","bios/dc","retroarch/config/Flycast","saves"):
        (root/path).mkdir(parents=True)
    rom=root/"roms/dreamcast/한글 게임.chd";rom.touch()
    (root/"retroarch/retroarch.cfg").write_text('system_directory = "'+str(root/"bios")+'"\n')
    def blocked():
        try:s.qualify(root,rom)
        except (ValueError,OSError):return
        raise AssertionError("unsafe candidate accepted")
    old=root/"bios/dc/vmu_save_A1.bin";old.write_bytes(b"A"*131072)
    blocked();assert old.read_bytes()==b"A"*131072
    assert not (root/"saves/dreamcast/flycast2021").exists();old.unlink()
    duplicate=root/"roms/dreamcast/한글 게임.cdi";duplicate.touch();blocked();duplicate.unlink()
    c=root/"retroarch/config/Flycast/Flycast.cfg";c.write_text('savefile_directory = "/wrong"');blocked();c.unlink()
    profile=s.qualify(root,rom);assert profile==root/"saves/dreamcast/flycast2021"
    card=profile/"vmu_save_A1.bin";card.write_bytes(b"B"*131072)
    assert s.qualify(root,rom)==profile and card.read_bytes()==b"B"*131072
    card.write_bytes(b"bad");blocked();card.unlink()
    f=profile/"dc_nvmem.bin";f.symlink_to(rom);blocked();f.unlink()
    assert s.qualify(root,rom)==profile
print("PASS private Dreamcast storage: legacy preservation, duplicate names, override guard, valid/corrupt/linked VMUs")
