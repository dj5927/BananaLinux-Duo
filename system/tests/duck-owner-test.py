#!/usr/bin/env python3
"""Only disposable path/config fixtures: no game, card from user, BIOS or hardware."""
import importlib.machinery, importlib.util, os, tempfile, unittest
from pathlib import Path
root=Path(__file__).resolve().parents[2]
p=root/"buildroot/board/duolite/owner-test/run-duckstation-lite-test"
loader=importlib.machinery.SourceFileLoader("duck_owner_test",str(p))
spec=importlib.util.spec_from_loader(loader.name,loader)
m=importlib.util.module_from_spec(spec);loader.exec_module(m)
class Test(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.d=Path(self.tmp.name)
        self.s=self.d/"roms/psx";self.s.mkdir(parents=True)
        self.r=self.s/"Test.chd";self.r.write_bytes(b"synthetic")
        (self.d/"bios").mkdir()
        self.old=self.d/"saves/psx/Test.srm";self.old.parent.mkdir(parents=True)
        self.old.write_bytes(b"MC"+b"X"*(131072-2))
    def tearDown(self):self.tmp.cleanup()
    def test_isolation(self):
        base,ini=m.prepare(self.d,self.r)
        s=ini.read_text()
        self.assertIn("LoadDevicesFromSaveStates = false",s)
        self.assertIn("ApplyGameSettings = false",s)
        self.assertIn("Card1Path = card1.mcd",s)
        self.assertIn(str(base/"cards"),s);self.assertIn(str(base/"states"),s)
        self.assertNotIn(str(self.old),s)
        cards=list((base/"cards").iterdir());self.assertEqual(len(cards),1)
        card=cards[0]/"card1.mcd";self.assertFalse(card.exists())
        card.write_bytes(b"MC"+b"Y"*(131072-2));m.prepare(self.d,self.r)
        self.assertEqual(self.old.read_bytes(),b"MC"+b"X"*(131072-2))
    def test_ambiguous(self):
        (self.s/"test.PBP").write_bytes(b"synthetic")
        with self.assertRaises(ValueError):m.prepare(self.d,self.r)
    def test_bad_card(self):
        b,_=m.prepare(self.d,self.r)
        next((b/"cards").iterdir()).joinpath("card1.mcd").write_bytes(b"bad")
        with self.assertRaises(ValueError):m.prepare(self.d,self.r)
    def test_alias_card(self):
        b,_=m.prepare(self.d,self.r)
        os.link(self.old,next((b/"cards").iterdir()).joinpath("card1.mcd"))
        with self.assertRaises(ValueError):m.prepare(self.d,self.r)
    def test_bios_link(self):
        (self.d/"bios/escape").symlink_to(self.old)
        with self.assertRaises(ValueError):m.prepare(self.d,self.r)
    def test_safe_cue(self):
        self.r.unlink();c=self.s/"Test.cue";f=self.s/"track 1.bin"
        f.write_bytes(b"fixture");c.write_text('FILE "track 1.bin" BINARY\n  TRACK 01 MODE2/2352\n')
        self.assertEqual(m.admit(self.d,c),self.d/"bios")
    def test_cue_escape(self):
        self.r.unlink();c=self.s/"Test.cue"
        c.write_text('FILE "../outside.bin" BINARY\n')
        with self.assertRaises(ValueError):m.prepare(self.d,c)
    def test_cue_member_link(self):
        self.r.unlink();c=self.s/"Test.cue"
        (self.s/"track.bin").symlink_to(self.old);c.write_text('FILE "track.bin" BINARY\n')
        with self.assertRaises(ValueError):m.prepare(self.d,c)
    def test_guard_host(self):
        with self.assertRaises((OSError,ValueError)):m.gate()
if __name__=="__main__":unittest.main()
