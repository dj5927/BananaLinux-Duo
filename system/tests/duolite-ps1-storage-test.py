#!/usr/bin/env python3
"""Fixture only: raw card read/write coexistence, core state isolation, no migration."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

HERE=Path(__file__).resolve().parents[1]/"rootfs/usr/libexec/banana"
spec=importlib.util.spec_from_file_location("storage",HERE/"ps1-lite-storage.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class PS1(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.d=Path(tmp.name)
        (self.d/"roms/psx").mkdir(parents=True)
        self.rom=self.d/"roms/psx/Test.cue";self.rom.write_bytes(b"fixture")
        (self.d/"saves").mkdir();(self.d/"states").mkdir()
    def guard(self,c="pcsx_rearmed"):
        return m.guards(self.d,c,self.rom)
    def test_interoperation_and_state_isolation(self):
        p=self.guard()
        card=Path(p["savefile_directory"])/"Test.srm"
        one=b"MC"+bytes(131070);card.write_bytes(one)
        s=self.guard("swanstation")
        assert Path(s["savefile_directory"])/"Test.srm"==card
        self.assertEqual(card.read_bytes(),one)
        two=b"MC"+bytes([19])*131070;card.write_bytes(two)
        self.assertEqual(Path(self.guard()["savefile_directory"],"Test.srm").read_bytes(),two)
        x=Path(p["savestate_directory"])/"Test.state";y=Path(s["savestate_directory"])/"Test.state"
        x.write_bytes(b"PCSX");y.write_bytes(b"SWAN")
        self.assertEqual((x.read_bytes(),y.read_bytes()),(b"PCSX",b"SWAN"))
        self.assertEqual(s["block_sram_overwrite"],"true")
    def test_legacy_no_guess_or_overwrite(self):
        old=self.d/"saves/Test.srm";old.write_bytes(b"MC"+bytes(131070))
        with self.assertRaisesRegex(ValueError,"Legacy PS1"):
            self.guard()
        self.assertEqual(old.stat().st_size,131072)
        self.assertFalse((self.d/"saves/psx/Test.srm").exists())
    def test_wrong_card_and_case(self):
        card=Path(self.guard()["savefile_directory"])/"Test.srm"
        card.write_bytes(b"wrong");before=card.read_bytes()
        with self.assertRaises(ValueError):self.guard("swanstation")
        self.assertEqual(card.read_bytes(),before)
        card.write_bytes(b"MC"+bytes(131070));card.rename(card.with_name("test.srm"))
        with self.assertRaises(ValueError):self.guard("swanstation")
    def test_duplicate_rom_in_other_subfolder(self):
        d=self.rom.parent/"other";d.mkdir();(d/"TEST.chd").write_bytes(b"fixture2")
        with self.assertRaisesRegex(ValueError,"Ambiguous"):self.guard()
    def test_user_option_no_forced_memory_type(self):
        d=self.d/"retroarch/config/SwanStation";d.mkdir(parents=True)
        f=d/"SwanStation.opt";f.write_text('swanstation_MemoryCards_Card1Type = "Shared"\n')
        with self.assertRaisesRegex(ValueError,"conflicting PS1"):self.guard("swanstation")
        self.assertIn("Shared",f.read_text())
    def test_custom_global_path_remains_unmodified(self):
        r=self.d/"retroarch";r.mkdir()
        cfg=r/"retroarch.cfg"
        cfg.write_text('savefile_directory = "/other/custom"\n')
        with self.assertRaisesRegex(ValueError,"custom global"):
            self.guard()
        self.assertEqual(cfg.read_text(),'savefile_directory = "/other/custom"\n')
        cfg.write_text('  savefile_directory = "'+str(self.d/"saves")+'"\n')
        with self.assertRaisesRegex(ValueError,"noncanonical"):
            self.guard()
    def test_swan_hardware_option_refused_without_override(self):
        d=self.d/"retroarch/config/SwanStation";d.mkdir(parents=True)
        f=d/"SwanStation.opt";f.write_text('swanstation_GPU_Renderer = "Vulkan"\n')
        with self.assertRaisesRegex(ValueError,"conflicting PS1"):self.guard("swanstation")
        self.assertIn("Vulkan",f.read_text())
        f.write_text('swanstation_GPU_Renderer = "Software"\n')
        self.guard("swanstation")
        self.guard("pcsx_rearmed")
    def test_korean_identity_keeps_exact_filename(self):
        self.rom.unlink()
        self.rom=self.d/"roms/psx/한글 게임 [CD 1].cue"
        self.rom.write_bytes(b"fixture")
        p=self.guard(); card=Path(p["savefile_directory"])/(self.rom.stem+".srm")
        data=b"MC"+bytes([7])*131070; card.write_bytes(data)
        self.assertEqual(Path(self.guard("swanstation")["savefile_directory"])/card.name,card)
        self.assertEqual(card.read_bytes(),data)
        # Distinct on-card Unicode forms are not collapsed or renamed by the launcher.
        import unicodedata
        other=self.rom.with_name(unicodedata.normalize("NFD",self.rom.name))
        other.write_bytes(b"second")
        self.guard("swanstation")
        self.assertEqual(card.read_bytes(),data)
        self.assertFalse(card.with_name(other.stem+".srm").exists())
    def test_symlink_refused(self):
        (self.d/"saves/psx").symlink_to(self.d/"states")
        with self.assertRaises(ValueError):self.guard()

if __name__=="__main__":unittest.main()
