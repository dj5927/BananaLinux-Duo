#!/usr/bin/env python3
"""Synthetic private-seven composition metadata only; no image or approval."""
import copy,json,runpy,tempfile,unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
M=runpy.run_path(str(ROOT/'tools/duolite/compose-current-owner-sd.py'))
R,V,B=M['R'],M['V'],M['B']
H=lambda c:c*64

class Review(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup)
        self.path=Path(self.t.name)/'synthetic-review.json'
        self.m={'version':M['VERSION'],'family':R.FAMILY,'clean_sha256':H('a'),'clean_bytes':123}
        self.w={'format':M['SEVEN_FORMAT'],'version':M['VERSION'],'family':R.FAMILY,'manifest_sha256':H('b'),
                'owner_policy_sha256':H('c'),'clean':{'sha256':H('a'),'bytes':123},
                'source':{'repository':'dj5927/BananaLinux-Duo','commit':'d'*40,'tree':'e'*40,'source_inventory_sha256':H('f')},
                'integrated_lock_sha256':H('1'),'sealed_receipt_sha256':H('2'),'kernel_config_sha256':H('3'),
                'boot_assets':{V.KERNEL:{'bytes':1234,'sha256':H('4')},V.DTB:{'bytes':5678,'sha256':H('5')}},
                'kernel_release':B['KERNEL_RELEASE'],'kernel_extra_firmware_empty':True,'excluded_firmware_paths':17,
                'private_owner_local_only':True,'physical_boot_verified':False,'ota_enabled':False,'public_distribution_approved':False,
                'modules':{'kernel_release':B['KERNEL_RELEASE'],'module_count':1,'entry_count':3,'sha256':H('6')},'gpu_dev_inert':True}
        self.r=M['expected_seven_review'](self.w)
        self.path.write_text(json.dumps(self.r));self.sha=R.digest(self.path);self.w['seven_owner_review_sha256']=self.sha
    def validate(self,w=None,r=None,s=None):
        return M['validate'](self.w if w is None else w,self.m,H('b'),H('c'),r,s)
    def test_exact_review_and_lane(self):
        self.validate(r=M['checked'](self.path,self.sha),s=self.sha)
        with self.assertRaises(ValueError):self.validate()
        with self.assertRaises(ValueError):M['checked'](self.path,H('9'))
        with self.assertRaises(ValueError):self.validate(r=self.r,s=H('9'))
        five={k:v for k,v in self.w.items() if k not in ('seven_owner_review_sha256','gpu_dev_inert')};five['format']=M['FORMAT']
        self.validate(w=five)
        with self.assertRaises(ValueError):self.validate(w=five,r=self.r,s=self.sha)
        altered=copy.deepcopy(self.w);altered['format']=M['FORMAT']
        with self.assertRaises(ValueError):self.validate(w=altered)
    def test_review_binding_and_denied_flags(self):
        for path,value in (
                (('source','commit'),'0'*40),(('source','tree'),'0'*40),(('source','source_inventory_sha256'),H('0')),
                (('integrated_lock_sha256',),H('0')),(('sealed_receipt_sha256',),H('0')),(('owner_policy_sha256',),H('0')),
                (('clean','sha256'),H('0')),(('clean','bytes'),124),(('boot_assets',V.DTB,'sha256'),H('0')),
                (('kernel_config_sha256',),H('0')),(('private_owner_sd_approved',),False),(('private_owner_sd_approved',),1),
                (('gpu_runtime_admitted',),True),(('gpu_runtime_admitted',),0),(('ota_enabled',),True),
                (('public_distribution_approved',),True),(('physical_boot_verified',),True)):
            with self.subTest(path=path,value=value):
                review=copy.deepcopy(self.r);d=review
                for k in path[:-1]:d=d[k]
                d[path[-1]]=value
                # Even a new candidate SHA cannot authorize altered fields.
                path2=Path(self.t.name)/'altered.json';path2.write_text(json.dumps(review));sha=R.digest(path2)
                w=copy.deepcopy(self.w);w['seven_owner_review_sha256']=sha
                with self.assertRaises(ValueError):self.validate(w=w,r=M['checked'](path2,sha),s=sha)
        w=copy.deepcopy(self.w);w['gpu_dev_inert']=False
        with self.assertRaises(ValueError):self.validate(w=w,r=self.r,s=self.sha)
    def test_sealed_result_is_inert_and_exact(self):
        seal={'scope':M['SEVEN_SCOPE'],'rootfs_sha256':H('a'),'engines':{k:{'execution_admitted':False} for k in M['SEVEN_ENGINES']},
              'dynamic_turnip':{'icd_sha256':H('b'),'driver_sha256':H('c')},'notice_count':149}
        M['check_seven_seal'](seal)
        for key,value in (('scope',M['SEAL_SCOPE']),('notice_count',148),('rootfs_sha256','wrong'),('engines',{}),('dynamic_turnip',{})):
            changed=copy.deepcopy(seal);changed[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):M['check_seven_seal'](changed)
        for flag in (True,0,None):
            changed=copy.deepcopy(seal);changed['engines']['armsx2']['execution_admitted']=flag
            with self.assertRaises(ValueError):M['check_seven_seal'](changed)

if __name__=='__main__':unittest.main()
