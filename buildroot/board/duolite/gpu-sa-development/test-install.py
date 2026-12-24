#!/usr/bin/env python3
"""Synthetic source/target layout fixtures only; no emulator, ROM or runtime."""
import os, pathlib, runpy, struct, tempfile, unittest
HERE=pathlib.Path(__file__).resolve().parent
m=runpy.run_path(str(HERE/'install.py'));s=runpy.run_path(str(HERE/'storage-plan.py'))
def elf(kind=3,machine=183,body=b''):
    h=bytearray(64);h[:6]=b'\x7fELF\x02\x01';struct.pack_into('<HH',h,16,kind,machine)
    return bytes(h)+body
class Test(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.p=pathlib.Path(self.t.name)
        self.build=self.p/'build';self.target=self.p/'target';self.stage=self.p/'stage'
        for p in (self.build,self.target,self.stage):p.mkdir()
        (self.build/'buildroot-build').mkdir()
        (self.build/'LICENSE.TXT').write_text('fixture')
    def tearDown(self):self.t.cleanup()
    def engine(self,guard=True,kind=3,machine=183):
        q=self.build/'buildroot-build/PPSSPPSDL'
        q.write_bytes(elf(kind,machine,m['ENGINES']['ppsspp-sa202'][1] if guard else b'wrong'))
        m['engine']('ppsspp-sa202',str(self.build),str(self.target),['LICENSE.TXT'])
        return self.target/m['PREFIX']/'ppsspp-sa202/PPSSPPSDL'
    def test_inert_actual_bytes(self):
        p=self.engine();self.assertEqual(p.stat().st_mode&0o777,0o644);self.assertFalse(os.access(p,os.X_OK))
        self.assertEqual(p.read_bytes(),(self.build/'buildroot-build/PPSSPPSDL').read_bytes())
        self.assertEqual((self.target/m['MARK']).read_bytes(),m['MARK_BYTES'])
        self.assertFalse((self.target/'usr/bin/PPSSPPSDL').exists())
        self.engine() # exact idempotence
    def test_wrong_guard_and_abi(self):
        for kw in ({'guard':False},{'machine':62},{'kind':1}):self.assertRaises(ValueError,self.engine,**kw)
    def test_no_overwrite_or_symlink(self):
        p=self.engine();p.write_bytes(b'other');self.assertRaises(ValueError,self.engine)
        p.unlink();p.symlink_to('/etc/passwd');self.assertRaises(ValueError,self.engine)
    def test_duplicate_engine(self):
        self.engine();q=self.build/'buildroot-build/sub';q.mkdir()
        (q/'PPSSPPSDL').write_bytes(elf(body=m['ENGINES']['ppsspp-sa202'][1]))
        self.assertRaises(ValueError,self.engine)
    def test_sdl_version_chain(self):
        (self.stage/'usr/lib').mkdir(parents=True)
        p=self.stage/'usr/lib/libSDL3.so.0.3.4.10';p.write_bytes(elf())
        q=p.parent/'libSDL3.so.0';q.symlink_to('/usr/lib/'+p.name)
        (self.build/'LICENSE.txt').write_text('fixture')
        m['shared']('libSDL3.so.0',str(self.stage),str(self.build),str(self.target))
        dst=self.target/'usr/lib/libSDL3.so.0'
        self.assertEqual(os.readlink(dst),p.name);self.assertEqual(dst.resolve().read_bytes(),p.read_bytes())
        self.assertFalse((self.target/'usr/lib/libSDL3.so').exists())
    def test_stage_escape_and_cycle(self):
        (self.stage/'usr/lib').mkdir(parents=True)
        q=self.stage/'usr/lib/libSDL3.so.0';q.symlink_to('../../../etc/passwd')
        self.assertRaises(ValueError,m['staged_path'],self.stage,'usr/lib/libSDL3.so.0')
        q.unlink();q.symlink_to(q.name)
        self.assertRaises(ValueError,m['staged_path'],self.stage,'usr/lib/libSDL3.so.0')
    def test_storage_no_mutation(self):
        self.engine();data=self.p/'data';data.mkdir()
        before=list(data.rglob('*'))
        req=s['plan'](data,'duolite',self.target/m['MARK'])
        self.assertEqual(req['paths']['psp_raw_savedata'],'saves/psp/SAVEDATA')
        self.assertEqual(req['paths']['ps2_raw_memcards'],'saves/ps2/memcards')
        self.assertFalse(req['runtime_admitted']);self.assertEqual(list(data.rglob('*')),before)
        old=data/s['PSP_LEGACY'][0];old.mkdir(parents=True);(old/'fixture').mkdir()
        req=s['plan'](data,'duolite',self.target/m['MARK'])
        self.assertIn(s['PSP_LEGACY'][0],req['psp_legacy_requires_review'])
        self.assertRaises(ValueError,s['plan'],data,'duo',self.target/m['MARK'])
        (data/'saves').symlink_to(self.p/'wrong')
        self.assertRaises(ValueError,s['plan'],data,'duolite',self.target/m['MARK'])
if __name__=='__main__':unittest.main()
