#!/usr/bin/env python3
"""Synthetic private BF policy fixtures; never supply real approval or game data."""
import importlib.util,json,os,tempfile,unittest,hashlib
from pathlib import Path
from unittest.mock import patch
src=Path(__file__).resolve().parents[1]/'rootfs/usr/libexec/banana/bf-owner-test.py'
spec=importlib.util.spec_from_file_location('bf_owner_test',src);M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)

class Policy(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.uid=os.getuid();self.rootdata=self.root/'data';self.rootdata.mkdir()
        self.put('etc/banana/board',b'duolite\n');self.put('etc/banana/update-family',b'duolite-rgds-v1\n');self.put(M.OWNER,M.OWNER_BYTES)
        self.put('usr/bin/bananafront',b'fixture frontend',0o755)
        self.pins={}
        self.rows={}
        for k,(pin,archive,notices) in M.PINS.items():
            bytes_=('fixture '+k).encode();self.put('usr/lib/libretro/'+k+'_libretro.so',bytes_)
            fixture_notices={}
            for p in notices:
                n=('fixture '+p).encode();self.put(p,n);fixture_notices[p]=hashlib.sha256(n).hexdigest()
            self.pins[k]=(pin,archive,fixture_notices)
            self.rows[k]={'source_commit':pin,'archive_sha256':archive,'bytes':len(bytes_),'sha256':hashlib.sha256(bytes_).hexdigest()}
        self.enterContext(patch.object(M,'PINS',self.pins))
        self.enterContext(patch.object(M,'FBNEO_NOTICES',self.pins['fbneo'][2]))
        self.m=M.expected_marker(self.rows,{'bytes':len(b'fixture frontend'),'sha256':hashlib.sha256(b'fixture frontend').hexdigest()})
        self.write_marker()
    def put(self,path,data,mode=0o644):
        p=self.root/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data);p.chmod(mode);return p
    def write_marker(self):self.put(M.MARK,json.dumps(self.m).encode())
    def core(self,system):return '/usr/lib/libretro/'+M.SYSTEMS[system][0]+'_libretro.so'
    def marker(self,system):return M.verify_marker(self.root,system,self.core(system),self.uid)
    def test_manifest_identity_and_flag_denials(self):
        for s in M.SYSTEMS:self.assertEqual(self.marker(s),M.SYSTEMS[s][0])
        for flag in ('physical_runtime_qualified','ota_enabled','public_distribution_approved'):
            self.m[flag]=True;self.write_marker()
            with self.assertRaises(ValueError):self.marker('fbneo')
            self.m[flag]=False;self.write_marker()
        self.put('etc/banana/update-enabled',b'x')
        with self.assertRaises(ValueError):self.marker('pcengine')
        (self.root/'etc/banana/update-enabled').unlink()
        note=next(iter(self.pins['fbneo'][2]));(self.root/note).write_bytes(b'changed')
        with self.assertRaises(ValueError):self.marker('fbneo')
        self.marker('pcengine')
        (self.root/self.core('pcengine').lstrip('/')).write_bytes(b'tampered')
        with self.assertRaises(ValueError):self.marker('pcengine')
    def test_private_scope_never_uses_existing_rom_save_or_bios(self):
        oldsave=self.put('data/saves/same.srm',b'original user save')
        oldbios=self.put('data/bios/fbneo/hiscore.dat',b'user original hiscore')
        ios=self.put('usr/share/banana/duolite/pce-cd-iso',b'mednafen_pce_fast:mode1-2048:v1\n')
        for s,ext in [('pcengine','.pce'),('pcenginecd','.cue'),('fbneo','.zip')]:
            rom=self.put('data/roms/'+s+'/sub/same'+ext,b'fixture')
            save,states,bios=M.test_scope(self.rootdata,s,self.core(s),rom,False,self.root)
            self.assertFalse(save.exists());self.assertFalse(states.exists())
            self.assertEqual((save,states,bios),M.test_scope(self.rootdata,s,self.core(s),rom,True,self.root))
            (save/'save.srm').write_bytes(b'test-only save')
            self.assertEqual(oldsave.read_bytes(),b'original user save');self.assertEqual(oldbios.read_bytes(),b'user original hiscore')
            if bios:
                self.assertEqual((bios/'fbneo/hiscore.dat').read_bytes(),(self.root/'usr/share/banana/fbneo/hiscore.dat').read_bytes())
            else:self.assertIsNone(bios)
            another=self.put('data/roms/'+s+'/other/same'+ext,b'fixture')
            self.assertNotEqual(M.test_scope(self.rootdata,s,self.core(s),another,False,self.root)[0],save)
            (save/'escape').symlink_to(oldsave)
            with self.assertRaises(ValueError):M.test_scope(self.rootdata,s,self.core(s),rom,True,self.root)
            (save/'escape').unlink()
            os.link(oldsave,save/'hardlink')
            with self.assertRaises(ValueError):M.test_scope(self.rootdata,s,self.core(s),rom,True,self.root)
            (save/'hardlink').unlink()
        wrong=self.put('data/roms/pcenginecd/bad.zip',b'fixture')
        with self.assertRaises(ValueError):M.test_scope(self.rootdata,'pcenginecd',self.core('pcenginecd'),wrong,False,self.root)
        direct=self.put('data/roms/pcenginecd/disc.iso',b'fixture');ios.unlink()
        with self.assertRaises((OSError,ValueError)):M.test_scope(self.rootdata,'pcenginecd',self.core('pcenginecd'),direct,False,self.root)
        linked=self.root/'data/roms/pcenginecd/link.cue';linked.symlink_to(wrong)
        with self.assertRaises(OSError):M.test_scope(self.rootdata,'pcenginecd',self.core('pcenginecd'),linked,False,self.root)
        self.put('data/banana/romsync.json',b'{"server":"fixture","token":"fixture"}')
        with self.assertRaisesRegex(ValueError,'unpaired'):M.test_scope(self.rootdata,'pcenginecd',self.core('pcenginecd'),wrong,False,self.root)
if __name__=='__main__':unittest.main()
