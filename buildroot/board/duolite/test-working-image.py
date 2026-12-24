import os,sys,subprocess,tempfile
from pathlib import Path
w=Path(sys.argv[1]);q,sysroot=sys.argv[2:]
with tempfile.TemporaryDirectory(dir=w/'tmp') as t:
 p=Path(t);rom=p/'original.hdm'; data=b'original bytes'*1024; rom.write_bytes(data)
 save=p/'saves';save.mkdir()
 text='/data/roms/pc98/Original.hdm';h='1122334455667788'
 rel=Path('pc98/kairo98')/h; dest=save/rel/'disk.hdm'
 def run(expected,root=save,identity=text,hash=h):
  r=subprocess.run([q,'-cpu','cortex-a72','-L',sysroot,str(w/'test-lite-working-image-arm'),str(rom),str(root),identity,hash],capture_output=True,text=True)
  assert r.returncode==expected,(r.returncode,r.stderr)
 def unchanged():assert rom.read_bytes()==data
 # New file, exact path receipt, unchanged input, then persistent writable disk.
 run(0); assert dest.read_bytes()==data
 assert (dest.parent/'.rom-path').read_text()==text
 dest.write_bytes(b'user saved data');run(0);assert dest.read_bytes()==b'user saved data';unchanged()
 run(69,identity='/data/roms/pc98/Other.hdm');assert dest.read_bytes()==b'user saved data'
 # No receipt: existing file left untouched, not silently attributed.
 (dest.parent/'.rom-path').unlink();run(69);assert dest.read_bytes()==b'user saved data'
 (dest.parent/'.rom-path').write_text(text)
 dest.unlink();os.link(rom,dest);run(69);unchanged();dest.unlink()
 # Symlink work image, parent and root each rejected with no content writes.
 dest.symlink_to(rom);run(69);unchanged();dest.unlink()
 outside=p/'outside';outside.mkdir()
 z=p/'symlink-root';z.symlink_to(outside,target_is_directory=True);run(69,root=z);assert not list(outside.iterdir())
 y=p/'parent-link';y.mkdir();(y/'pc98').symlink_to(outside,target_is_directory=True);run(69,root=y);assert not list(outside.iterdir())
 # Receipt symlink rejected, not altered.
 (dest.parent/'.rom-path').unlink();(dest.parent/'.rom-path').symlink_to(rom);run(69);unchanged()
 print('PASS actual ARM working-image new/reattach/held-lock, mismatch/legacy/hardlink/symlink source safety fixtures')
