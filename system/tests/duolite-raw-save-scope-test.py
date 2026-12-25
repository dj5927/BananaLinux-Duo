#!/usr/bin/env python3
"""Exact selector fixture, no real ROM, emulator state or device."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
import subprocess
from unittest.mock import patch

LIB=Path(__file__).resolve().parents[1]/"rootfs/usr/libexec/banana"
spec=importlib.util.spec_from_file_location("raw",LIB/"raw-console-saves.py")
raw=importlib.util.module_from_spec(spec);spec.loader.exec_module(raw)

class Lite(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup)
        self.d=Path(self.t.name)/"data";self.run=self.d.parent/"run/banana"
        for p in ("saves","states","roms","banana","retroarch"):(self.d/p).mkdir(parents=True)
        self.run.mkdir(parents=True)
        self.cfg=self.d/"retroarch/retroarch.cfg"
        self.cfg.write_text(f'savefile_directory = "{self.d}/saves"\nsort_savefiles_enable = "false"\n')
        (self.d/"banana/settings.conf").write_text("language = ko\n")
        self.addCleanup(patch.stopall);patch.object(raw,"lite_board",return_value=True).start()
    def rom(self,s,n):
        p=self.d/"roms"/s/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b"fixture ROM "+s.encode());return p
    def select(self,s,c,p):
        return raw.select(self.d,self.run,s,"/usr/lib/libretro/"+c+"_libretro.so",p,self.cfg,[])
    def test_combined_guard_and_recovery(self):
        import io
        rom=self.rom("nes","한글 test.nes")
        initial=self.cfg.read_bytes()
        args=["raw","select-guard","--system","nes","--rom",str(rom),
              "--core","/usr/lib/libretro/banananes_libretro.so",
              "--data",str(self.d),"--run",str(self.run)]
        marker=self.cfg.parent/".banana-console-save-dir.keep"
        def execute(board):
            with patch.object(raw,"board_name",return_value=board), patch("sys.argv",args), \
                    patch("sys.stdout",new_callable=io.StringIO) as out, patch("sys.stderr",new_callable=io.StringIO):
                return raw.main(),out.getvalue()
        self.assertEqual(execute("rgds"),(1,""))
        self.assertFalse(marker.exists())
        folder=self.d/"saves/nes"
        self.assertEqual(execute("duolite"),(0,str(folder)+"\n"))
        journal=marker.read_bytes()
        self.assertEqual(execute("duolite"),(1,""))
        self.assertEqual(marker.read_bytes(),journal)
        self.cfg.write_bytes(initial.replace(str(self.d/"saves").encode(),str(folder).encode()))
        raw.guard(self.d,self.cfg)
        self.assertEqual(self.cfg.read_bytes(),initial)
        self.assertFalse(marker.exists())
        with patch.object(raw,"select",return_value=None), patch.object(raw,"guard") as guard:
            self.assertEqual(execute("duolite"),(0,""))
            guard.assert_not_called()

    def test_default_nes_cross_core_and_no_state_mixing(self):
        rom=self.rom("nes","same.nes")
        f=self.select("nes","banananes",rom)/"same.srm";f.write_bytes(b"old")
        g=self.select("nes","fceumm",rom)/"same.srm"
        self.assertEqual(f,g);self.assertEqual(g.read_bytes(),b"old")
        g.write_bytes(b"new");self.assertEqual(self.select("nes","banananes",rom).joinpath("same.srm").read_bytes(),b"new")
        dirs=[raw.state_scope(self.d,"nes","/usr/lib/libretro/"+c+"_libretro.so",f) for c,f in
            (("banananes","bananafront"),("banananes","retroarch"),("fceumm","retroarch"))]
        self.assertEqual(len(set(dirs)),3)
        for i,d in enumerate(dirs):(d/"same.state").write_bytes(bytes([i]))
        self.assertEqual([(d/"same.state").read_bytes() for d in dirs],[b"\0",b"\1",b"\2"])
    def test_all_verified_current_cartridge_groups_and_ngp_flash(self):
        for system,core,ext in (("gb","gambatte",".gb"),("gbc","gambatte",".gbc"),("snes","snes9x",".sfc"),
                                ("pcengine","mednafen_pce_fast",".pce"),("wonderswan","mednafen_wswan",".ws"),
                                ("wonderswancolor","mednafen_wswan",".wsc"),("ngp","mednafen_ngp",".ngp"),
                                ("ngpc","mednafen_ngp",".ngc")):
            with self.subTest(system=system):
                rom=self.rom(system,"same"+ext)
                group=self.select(system,core,rom)
                self.assertEqual(group,self.d/"saves"/system)
                f=group/("same.flash" if system in ("ngp","ngpc") else "same.srm")
                f.write_bytes(system.encode())
                self.assertEqual(self.select(system,core,rom).joinpath(f.name).read_bytes(),system.encode())
    def test_megadrive_not_assumed_compatible(self):
        rom=self.rom("megadrive","same.md")
        pico=self.select("megadrive","picodrive",rom);(pico/"same.srm").write_bytes(b"pico")
        genesis=self.select("megadrive","genesis_plus_gx",rom);(genesis/"same.srm").write_bytes(b"genesis")
        self.assertEqual(genesis,pico/"genesis_plus_gx")
        self.assertEqual((self.select("megadrive","picodrive",rom)/"same.srm").read_bytes(),b"pico")
        self.assertEqual((self.select("megadrive","genesis_plus_gx",rom)/"same.srm").read_bytes(),b"genesis")
        old=self.d/"saves/same.srm";old.write_bytes(b"ambiguous flat")
        with self.assertRaises(raw.Unsafe):self.select("megadrive","genesis_plus_gx",rom)
        self.assertEqual(old.read_bytes(),b"ambiguous flat")
    def test_gba_never_guess_legacy_or_replace_canonical(self):
        g=self.rom("gba","g.gba")
        old=self.d/"saves/g.srm";old.write_bytes(b"legacy")
        with self.assertRaisesRegex(raw.Unsafe,"legacy GBA"):raw.gba_guard(self.d,g,"/usr/lib/libretro/gpsp_libretro.so")
        self.assertEqual(old.read_bytes(),b"legacy")
        canonical=self.d/"saves/gba/g.srm"
        canonical.write_bytes(bytes(131072));raw.gba_guard(self.d,g,"/usr/lib/libretro/gpsp_libretro.so")
        self.assertEqual(canonical.read_bytes(),bytes(131072))
        canonical.write_bytes(b"bad")
        with self.assertRaises(raw.Unsafe):raw.gba_guard(self.d,g,"/usr/lib/libretro/gpsp_libretro.so")
        self.assertEqual(canonical.read_bytes(),b"bad")
    def test_existing_flat_same_name_different_system_is_not_opened(self):
        rom=self.rom("nes","same.nes")
        other=self.rom("snes","same.sfc")
        flat=self.d/"saves/same.srm";flat.write_bytes(b"unknown legacy")
        with self.assertRaisesRegex(raw.Unsafe,"ambiguous ROM identity"):
            self.select("nes","banananes",rom)
        self.assertEqual(flat.read_bytes(),b"unknown legacy")
        other.unlink()
        self.assertIsNone(self.select("nes","banananes",rom))
        self.assertEqual(flat.read_bytes(),b"unknown legacy")

    def test_gba_unverified_core_refused(self):
        g=self.rom("gba","g.gba")
        with self.assertRaisesRegex(raw.Unsafe,"no qualified"):
            raw.gba_guard(self.d,g,"/usr/lib/libretro/other_libretro.so")

    def test_owned_save_not_claimed_by_archive_or_replaced_rom(self):
        rom=self.rom("nes","same.nes")
        f=self.select("nes","fceumm",rom)/"same.srm";f.write_bytes(b"progress")
        archive=self.rom("nes","same.zip")
        with self.assertRaisesRegex(raw.Unsafe,"not qualified"):self.select("nes","fceumm",archive)
        archive.unlink();rom.write_bytes(b"different")
        with self.assertRaisesRegex(raw.Unsafe,"different ROM bytes"):self.select("nes","banananes",rom)
        self.assertEqual(f.read_bytes(),b"progress")
    def test_destroying_legacy_migrator_not_called_on_lite(self):
        old=self.d/"saves/Some Core";old.mkdir()
        (old/"g.srm").write_bytes(b"legacy");flat=self.d/"saves/g.srm";flat.write_bytes(b"existing")
        marker=self.d.parent/"board";marker.write_text("duolite\n")
        launch=(LIB/"saves-flat").read_text().replace("/etc/banana/board",str(marker))
        r=subprocess.run(["sh","-c",launch],env={"BANANA_DATA":str(self.d),"BANANA_RUN":str(self.run),"PATH":"/usr/bin:/bin"})
        self.assertEqual(r.returncode,0);self.assertEqual(flat.read_bytes(),b"existing")
        self.assertEqual((old/"g.srm").read_bytes(),b"legacy")
        self.assertFalse((self.run/"saves-flat").exists())

if __name__=="__main__":unittest.main()
