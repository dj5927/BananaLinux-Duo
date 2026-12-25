#!/usr/bin/env python3
"""Read-only synthetic profile delta tests; no SD image or real owner key."""
import copy,runpy,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/"assemble-private-ota-owner-sd.py"))
T=runpy.run_path(str(HERE/"test-finalize-private-ota-root.py"))
R=M["R"]

class TestProfileDelta(unittest.TestCase):
    def setUp(self):
        self.t=T["TestFinalizer"]()
        self.addCleanup(self.t.doCleanups)
        self.t.setUp()
        self.receipt=T["F"].final(self.t.args)
        self.info={"release":T["VERSION"],"profile":self.receipt["profile"],
                   "stage1_receipt_sha256":self.receipt["source_receipt_sha256"],
                   "owner_firmware_policy_sha256":self.receipt["owner_firmware_receipt_sha256"]}
        before=self.t.dir/"before.pf";after=self.t.dir/"after.pf"
        R.export_pseudo("/usr/bin/unsquashfs",self.t.root,before,1024**2)
        R.export_pseudo("/usr/bin/unsquashfs",self.t.args.out/"rootfs.private-local-ota.squashfs",after,1024**2)
        self.before,self.after=R.Pseudo(before),R.Pseudo(after)
    def run_check(self,info=None,receipt=None):
        work=self.t.dir/"fp-check";work.mkdir()
        return M["profile_delta"](self.before,self.after,info or self.info,receipt or self.receipt,work)
    def test_actual_synthetic_profile_delta(self):
        result=self.run_check()
        self.assertEqual(result["after_inodes"],result["before_inodes"]+3)
        self.assertTrue(result["only_exact_three_public_profile_additions"])
        self.assertFalse(result["private_signing_key_included"])
    def test_wrong_profile_review_refused(self):
        changed=copy.deepcopy(self.info);changed["profile"]["etc/banana/private-ota-enabled"]["mode"]="0644"
        with self.assertRaises(ValueError):self.run_check(info=changed)
    def test_wrong_old_count_refused(self):
        changed=copy.deepcopy(self.receipt);changed["all_original_entries_verified"]-=1
        with self.assertRaises(ValueError):self.run_check(receipt=changed)
    def test_unrelated_original_metadata_change_refused(self):
        path="usr/share/sentinel";row=self.after.entries[path]
        self.after.entries[path]=row[:2]+(0o644,)+row[3:]
        with self.assertRaises(ValueError):self.run_check()
    def test_wrong_key_source_refused(self):
        changed=copy.deepcopy(self.info);changed["stage1_receipt_sha256"]="0"*64
        with self.assertRaises(ValueError):self.run_check(info=changed)

if __name__=="__main__":unittest.main()
