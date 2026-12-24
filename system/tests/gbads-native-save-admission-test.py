#!/usr/bin/env python3
import importlib.util
from pathlib import Path
import sys,tempfile
root=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location("guard",root/"buildroot/board/duolite/gbads-native-save-admission.py")
g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)/"data";shelf=d/"roms/gba";group=d/"saves/gba"
    shelf.mkdir(parents=True);group.mkdir(parents=True)
    rom=shelf/"Demo.gba";rom.write_bytes(b"synthetic identity")
    c=group/"Demo.srm"
    def refuses():
        try:g.check(d,rom,c);raise AssertionError("unexpected admission")
        except g.Refused:pass
    assert g.check(d,rom,c)==c and not c.exists()
    for n in g.RAW_SIZES:
        c.write_bytes(b"x"*n);assert g.check(d,rom,c)==c
    c.write_bytes(b"x");refuses();c.unlink()
    c.write_bytes(b"x"*131072);old=c.read_bytes()
    for p in (d/"saves/Demo.sav",shelf/"Demo.sav",group/"Demo.sav", group/"demo.srm"):
        p.write_bytes(b"legacy");refuses();assert p.read_bytes()==b"legacy" and c.read_bytes()==old;p.unlink()
    alias=shelf/"demo.zip";alias.touch();refuses();alias.unlink()
    sub=shelf/"sub";sub.mkdir();(sub/"Demo.gba").touch();refuses();(sub/"Demo.gba").unlink()
    bad=group/".gbads-recovery.meta";bad.touch();refuses();bad.unlink()
    c.unlink();c.symlink_to(rom);refuses();c.unlink()
    d2=d/"store";d2.symlink_to(shelf,target_is_directory=True);refuses();d2.unlink()
    try:g.check(d,rom,group/"other.srm");raise AssertionError("other save admitted")
    except g.Refused:pass
    group.rmdir() # no canonical folder on a fresh card
    assert g.check(d,rom,c,True)==c and group.is_dir() and (d/"states/gba/gbads/native").is_dir()
print("PASS native per-ROM canonical admission, allowed raw sizes, legacy/case/archive/symlink/recovery conflicts, private states")
