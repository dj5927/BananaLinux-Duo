import hashlib,os,sys,tempfile,subprocess
from pathlib import Path
w=Path(sys.argv[1]);q=sys.argv[2]
with tempfile.TemporaryDirectory(dir=w/'tmp') as t:
 root=Path(t);src=root/'roms/pc98/fixture.hdi';src.parent.mkdir(parents=True)
 data=b'fixture-original'*1024;src.write_bytes(data);save=root/'saves';save.mkdir()
 uid=hashlib.sha256(os.fsencode(src)).hexdigest()
 dest=save/'pc98/kyuhachi'/uid/'disk.hdi'
 def run(code,source=src,root=save,identity=uid,actual=src):
  res=subprocess.run([q,'-cpu','cortex-a72',str(w/'test-kh-lite-disk-arm'),str(source),str(root),identity,str(actual)],capture_output=True,text=True)
  assert res.returncode==code,(res.returncode,res.stderr)
 def unchanged():assert src.read_bytes()==data
 run(0);assert dest.read_bytes()==data
 assert (dest.parent/'.rom-path').read_text()==str(src)
 dest.write_bytes(b'persisted user disk');run(0);assert dest.read_bytes()==b'persisted user disk';unchanged()
 run(69,actual=src.with_name('other.hdi'));run(69,identity='not-a-hash')
 assert dest.read_bytes()==b'persisted user disk'
 receipt=dest.parent/'.rom-path';receipt.write_text('/other.hdi')
 run(69);assert dest.read_bytes()==b'persisted user disk'
 receipt.unlink();run(69);assert dest.read_bytes()==b'persisted user disk'
 receipt.write_text(str(src));dest.unlink();os.link(src,dest);run(69);unchanged();dest.unlink()
 dest.symlink_to(src);run(69);unchanged();dest.unlink()
 other=root/'outside';other.mkdir();fake=root/'link';fake.symlink_to(other,target_is_directory=True)
 run(69,root=fake);assert not list(other.iterdir())
 # No Kairo path or state tree touched by native disk helper.
 assert not (save/'pc98/kairo98').exists() and not (root/'states').exists()
 print('PASS actual ARM native Kyuhachi direct disk: independent safe copy, persists edits, refuses swaps/unproven receipt/alias/symlinks')
