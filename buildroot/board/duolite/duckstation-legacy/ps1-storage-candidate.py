from pathlib import Path
import hashlib, os, tempfile, json, unittest
SIZE=131072
def sha(b): return hashlib.sha256(b).hexdigest()
def safe_card(path):
    if path.is_symlink() or not path.is_file(): raise ValueError("not a regular memory card")
    b=path.read_bytes()
    if len(b)!=SIZE or b[:2]!=b"MC": raise ValueError("not a raw 128 KiB PS1 card")
    return b
def snapshot(path):
    if not path.exists() and not path.is_symlink(): return None
    b=safe_card(path); s=path.stat()
    return (sha(b),s.st_size,s.st_mtime_ns,s.st_ino)
def stage(data, rom, session):
    data=Path(data).resolve(); rom=Path(rom); session=Path(session)
    shelf=data/"roms"/"psx"; full=rom.resolve()
    if rom.is_symlink() or not full.is_relative_to(shelf.resolve()) or not full.is_file(): raise ValueError("ROM outside PSX shelf")
    if full.suffix.lower() not in (".chd",".cue",".pbp",".m3u"): raise ValueError("unsupported ROM")
    stem=full.stem
    if not stem or any(c in stem for c in "\r\n/\\") or stem in (".",".."): raise ValueError("unsafe stem")
    matches=[p for p in shelf.rglob("*") if p.is_file() and p.suffix.lower() in (".chd",".cue",".pbp",".m3u") and p.stem.casefold()==stem.casefold()]
    if len(matches)!=1: raise ValueError("ambiguous shared-save basename")
    canonical=data/"saves"/"psx"/(stem+".srm")
    for p in (data/"saves"/(stem+".srm"),data/"saves"/"psx"/(stem+".mcd"),data/"saves"/"psx"/"duckstation"/(stem+".mcd"),data/"duckstation"/"memcards"/(stem+".mcd")):
        if p.exists() or p.is_symlink(): raise ValueError("legacy card conflict; manual review only")
    if any(p.is_symlink() for p in (data/"saves",data/"saves"/"psx",data/"states",data/"states"/"psx")): raise ValueError("storage parent symlink")
    orig=snapshot(canonical)
    session.mkdir(mode=0o700,parents=False,exist_ok=False)
    card=session/"card1.mcd"
    if orig:
        with card.open("xb") as f: f.write(safe_card(canonical))
        if sha(card.read_bytes())!=orig[0] or snapshot(canonical)!=orig: raise ValueError("canonical changed during staging")
    states=data/"states"/"psx"/"duckstation-legacy-bfa792d"
    if any(c in str(card)+str(states)+str(data) for c in "\r\n"): raise ValueError("unsafe config path")
    settings=f"""[Main]
SettingsVersion = 3
SaveStateOnExit = false
LoadDevicesFromSaveStates = false
ApplyGameSettings = false
PauseOnMenu = true
ConfirmPowerOff = false
[MemoryCards]
Card1Type = Shared
Card1Path = {card.resolve()}
Card2Type = None
Directory = {session.resolve()}
[Audio]
Backend = SDL
[GPU]
Renderer = OpenGL
ResolutionScale = 1
[BIOS]
SearchDirectory = {data / 'bios'}
[Folders]
SaveStates = {states}
"""
    (session/"settings.ini").write_text(settings,encoding="utf-8")
    return canonical,orig,card
def inspect_returned(canonical, orig, card):
    if snapshot(canonical)!=orig: raise ValueError("canonical changed; no merge")
    return sha(safe_card(card))
class Tests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory(); self.d=Path(self.t.name); self.s=self.d/"roms"/"psx";self.s.mkdir(parents=True)
        self.r=self.s/"Test.chd";self.r.write_bytes(b"fixture only")
        self.c=self.d/"saves"/"psx"/"Test.srm";self.c.parent.mkdir(parents=True)
        self.b=b"MC"+b"\0"*(SIZE-2); self.c.write_bytes(self.b)
        self.session=self.d/"session"
    def tearDown(self): self.t.cleanup()
    def test_copy_and_no_commit(self):
        c,o,w=stage(self.d,self.r,self.session); self.assertEqual(w.read_bytes(),self.b)
        w.write_bytes(self.b[:-1]+b"x")
        self.assertEqual(inspect_returned(c,o,w),sha(w.read_bytes()));self.assertEqual(c.read_bytes(),self.b)
        self.assertIn("duckstation-legacy-bfa792d",(self.session/"settings.ini").read_text())
    def test_invalid_size(self):
        self.c.write_bytes(b"MC");self.assertRaises(ValueError,stage,self.d,self.r,self.session)
    def test_invalid_header(self):
        self.c.write_bytes(b"\0"*SIZE);self.assertRaises(ValueError,stage,self.d,self.r,self.session)
    def test_duplicate(self):
        (self.s/"test.pbp").write_bytes(b"fixture");self.assertRaises(ValueError,stage,self.d,self.r,self.session)
    def test_legacy(self):
        (self.d/"saves"/"Test.srm").write_bytes(self.b);self.assertRaises(ValueError,stage,self.d,self.r,self.session)
    def test_changed(self):
        c,o,w=stage(self.d,self.r,self.session);c.write_bytes(self.b[:-1]+b"x");self.assertRaises(ValueError,inspect_returned,c,o,w)
    def test_new(self):
        self.c.unlink();c,o,w=stage(self.d,self.r,self.session);self.assertIsNone(o);self.assertFalse(w.exists());self.assertFalse(c.exists())
        w.write_bytes(self.b); self.assertEqual(inspect_returned(c,o,w),sha(self.b));self.assertFalse(c.exists())
if __name__=="__main__":unittest.main()
