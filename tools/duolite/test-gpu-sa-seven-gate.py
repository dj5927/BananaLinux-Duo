#!/usr/bin/env python3
"""Host metadata fixtures only; no package download, build, execution or hardware."""
import copy,hashlib,json,runpy,unittest,tempfile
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
    def manifest_fixture(self,w):
        (w/'source/buildroot').mkdir(parents=True)
        rows=[];expected=[]
        for pkg,(scheme,suffix,resolved) in G['LEGAL_MANIFEST_LOCAL_ORIGINS'].items():
            (w/resolved).mkdir(parents=True,exist_ok=True)
            row=[pkg,'version','license','notice','source.tar',scheme+str(w/suffix),'dependency']
            rows.append(row);canonical=row.copy();canonical[5]=scheme+str(G['LEGAL_MANIFEST_REFERENCE_WORK']/suffix);expected.append(canonical)
        remote=['remote','version','license','notice','remote.tar','https://example.com/source','dependency']
        rows.append(remote);expected.append(remote.copy())
        return rows,expected
    def test_manifest_exact_local_origins_only(self):
        with tempfile.TemporaryDirectory() as d:
            w=Path(d).resolve();rows,expected=self.manifest_fixture(w);original=copy.deepcopy(rows)
            normalized=G['legal_manifest_rows'](w,'manifest.csv',rows)
            self.assertEqual(normalized,expected);self.assertEqual(rows,original)
            self.assertEqual(G['legal_manifest_rows'](w,'host-manifest.csv',rows),original)
            changed=copy.deepcopy(rows);changed[0][2]='different license';changed[1][6]='different dependency'
            observed=G['legal_manifest_rows'](w,'manifest.csv',changed)
            self.assertEqual(observed[0][2],'different license');self.assertEqual(observed[1][6],'different dependency');self.assertNotEqual(observed,expected)
            # An unreviewed remote row is not origin-normalized and still
            # differs from the exact locked digest even if its text resembles
            # one of the five local origins.
            changed=copy.deepcopy(rows);changed[-1][5]=rows[0][5]
            self.assertEqual(G['legal_manifest_rows'](w,'manifest.csv',changed)[-1],changed[-1])
    def test_manifest_rejects_wrong_local_origin(self):
        with tempfile.TemporaryDirectory() as d:
            w=Path(d).resolve();rows,_=self.manifest_fixture(w)
            bad=[]
            for value in ('file:///foreign/armsx2-source-cache','file://'+str(w/'armsx2-source-cache/../armsx2-source-cache'),str(w/'armsx2-source-cache')):
                x=copy.deepcopy(rows);x[0][5]=value;bad.append(x)
            x=copy.deepcopy(rows);x[1][5]=x[2][5];bad.append(x)
            x=copy.deepcopy(rows);x[1][0]='unexpected-ui';bad.append(x)
            x=copy.deepcopy(rows);x.append(x[0].copy());bad.append(x)
            x=copy.deepcopy(rows);x[0].pop();bad.append(x)
            bad.append(copy.deepcopy(rows[1:]))
            for x in bad:self.assertRaises(ValueError,G['legal_manifest_rows'],w,'manifest.csv',x)
            self.assertRaises(ValueError,G['legal_manifest_rows'],w,'unknown.csv',rows)
            # The path must actually exist as the expected directory under this
            # workspace. A foreign symlink with an identical written origin
            # is denied even before the separately hashed source gate.
            p=w/'armsx2-source-cache';p.rmdir();p.symlink_to(w/'source/ui',target_is_directory=True)
            self.assertRaises(ValueError,G['legal_manifest_rows'],w,'manifest.csv',rows)
if __name__=='__main__':unittest.main()
