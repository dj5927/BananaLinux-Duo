#!/usr/bin/env python3
"""Synthetic static verifier checks, not a firmware or ELF qualification."""
import json,runpy,tempfile,unittest
from pathlib import Path
m=runpy.run_path(str(Path(__file__).with_name('gpu-sa-integrated-sealed.py')))
class Test(unittest.TestCase):
    def test_parse(self):
        text='Class: ELF64\nMachine: AArch64\nType: DYN\n[Requesting program interpreter: /lib/ld-linux-aarch64.so.1]\n(NEEDED) [libSDL3.so.0]\n'
        self.assertEqual(m['parse'](text),['libSDL3.so.0'])
        for t in (text+'(RPATH) [/out/build/lib]',text+'(RUNPATH) [$ORIGIN]',text.replace('AArch64','x86-64'),text.replace('libSDL3.so.0','../bad.so'),text.replace('/lib/ld-linux-aarch64.so.1','/lib64/other')):
            self.assertRaises(ValueError,m['parse'],t)
    def test_rpath_denial_reports_relative_elf_and_tags(self):
        text='Class: ELF64\nMachine: AArch64\nType: DYN\n[Requesting program interpreter: /lib/ld-linux-aarch64.so.1]\n(NEEDED) [libfixture.so.0]\n'
        path='usr/lib/banana/gpu-sa-development/ppsspp-sa202/PPSSPPSDL'
        self.assertEqual(m['parse'](text,False,path),['libfixture.so.0'])
        cases=[(False,path,'(RPATH) [/out/build/lib]',['RPATH']),
               (True,'usr/lib/libfixture.so.0','(RUNPATH) [$ORIGIN]',['RUNPATH']),
               (True,'usr/lib/libfixture.so.0','(RPATH) [/tmp]\n(RUNPATH) [$ORIGIN]',['RPATH','RUNPATH'])]
        for shared,relative,tags,expected in cases:
            with self.assertRaisesRegex(ValueError,'sealed ELF contains RPATH/RUNPATH') as exc:m['parse'](text+tags,shared,relative)
            details=json.loads(str(exc.exception).split('sealed ELF contains RPATH/RUNPATH ',1)[1])
            self.assertEqual(details['path'],relative);self.assertEqual(details['tags'],expected);self.assertEqual(details['entries'],tags.splitlines())
        # The result still rejects even empty or nonstandard-valued tag.
        self.assertRaises(ValueError,m['parse'],text+'(RUNPATH) []',False,path)
    def test_root_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            r=Path(d);(r/'usr/lib').mkdir(parents=True)
            (r/'usr/lib/libfixture.so.1').write_bytes(b'fixture')
            (r/'lib').symlink_to('/usr/lib')
            aliases=[]
            self.assertEqual(m['staged_path'](r,'lib/libfixture.so.1',aliases),r/'usr/lib/libfixture.so.1')
            self.assertEqual(aliases,[('lib','/usr/lib')])
            (r/'usr/lib/bad').symlink_to('../../../outside')
            self.assertRaises(ValueError,m['staged_path'],r,'lib/bad')
    def test_refuse_unreviewed(self):
        with tempfile.TemporaryDirectory() as d:
            r=Path(d);(r/'source').mkdir()
            self.assertRaises(ValueError,m['reviewed'],r)
    def test_turnip_exact_cpu_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/'usr/share/vulkan/icd.d';p.mkdir(parents=True)
            correct=p/'freedreno_icd.cortex-a73.json';correct.write_text('{}')
            self.assertEqual(m['select_turnip_icd'](root),correct)
            wrong=p/'freedreno_icd.cortex-a53.json';correct.rename(wrong)
            self.assertRaises(ValueError,m['select_turnip_icd'],root)
            wrong.rename(correct);(p/'freedreno_icd.json').write_text('{}')
            self.assertRaises(ValueError,m['select_turnip_icd'],root)
if __name__=='__main__':unittest.main()
