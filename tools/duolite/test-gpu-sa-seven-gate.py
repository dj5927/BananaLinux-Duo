#!/usr/bin/env python3
"""Host metadata fixtures only; no package download, build, execution or hardware."""
import hashlib,json,runpy,unittest,tempfile
from pathlib import Path
G=runpy.run_path(str(Path(__file__).with_name('gpu-sa-seven-gate.py')))
class Scope(unittest.TestCase):
    def test_config_scope(self):
        with tempfile.TemporaryDirectory() as d:
            w=Path(d);(w/'out').mkdir();p=w/'out/.config';good='\n'.join(k+'=y' for k in G['FLAGS'])+'\n';p.write_text(good)
            self.assertEqual(G['config_check'](w),p)
            for bad in ('BR2_PACKAGE_LIBRETRO_PPSSPP202','BR2_PACKAGE_BANANA_NATIVE3DS','BR2_PACKAGE_LINUX_FIRMWARE','BR2_BANANA_DUOLITE_BANANADS_PACKAGE_ONLY','BR2_PACKAGE_SUPERDRASTIC','BR2_PACKAGE_FFMPEG_NONFREE'):
                p.write_text(good+bad+'=y\n');self.assertRaises(ValueError,G['config_check'],w)
            p.write_text(good.replace('BR2_PACKAGE_BANANA_GBADS_PRIVATE_CANDIDATE_INSTALL=y\n',''));self.assertRaises(ValueError,G['config_check'],w)
    def test_archive_exact(self):
        data={f'p{i}':{'dl_dir':f'p{i}','downloads':[{'source':'source.tar','sha256':hashlib.sha256(str(i).encode()).hexdigest()}]} for i in range(G['ARCHIVES'])}
        self.assertEqual(len(G['archives'](data)),G['ARCHIVES'])
        data['extra']={'dl_dir':'bad','downloads':[{'source':'../bad','sha256':'0'*64}]};self.assertRaises(ValueError,G['archives'],data)
    def test_compilation_no_lock(self):
        with tempfile.TemporaryDirectory() as d:
            w=Path(d);(w/'source').mkdir();G['M']['verify_source']=lambda w:{'workflow_sha256':{}}
            self.assertRaises((OSError,ValueError),G['admission'],w)
if __name__=='__main__':unittest.main()
