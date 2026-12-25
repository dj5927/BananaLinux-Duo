#!/usr/bin/env python3
"""Real local synthetic SquashFS fixture; ephemeral fixture key only."""
from argparse import Namespace
from importlib.util import module_from_spec,spec_from_file_location
import os
from pathlib import Path
import unittest

HERE=Path(__file__).resolve().parent
def load(name,file):
    s=spec_from_file_location(name,HERE/file);m=module_from_spec(s);s.loader.exec_module(m);return m
M=load("maintenance","derive-private-ota-maintenance.py")
T=load("finalizer_fixture","test-finalize-private-ota-root.py")
p=M.p


class TestMaintenance(unittest.TestCase):
    def setUp(self):
        self.f=T.TestFinalizer("test_actual_composition_readback")
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        t=self.f.tree
        for rel,(old,_) in M.VERSION_FILES.items():
            path=t/rel;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(old);path.chmod(0o644)
        (t/"etc/os-release").symlink_to("../usr/lib/os-release")
        (t/"etc/banana/stage").write_bytes(b"Beta\n")
        (t/M.QT).write_bytes(b"duolite-private-qt-widget-test-v1\n");(t/M.QT).chmod(0o444)
        self.f.proof["boot_assets"]={"Image":{"bytes":64,"sha256":"a"*64},
                                     "dtbs/qcom/"+p.ota.DTB:{"bytes":40,"sha256":"b"*64}}
        self.a=None

    def finalize_fixture(self):
        self.f.root.unlink();self.f.mkroot()
        self.f.proof["candidate_root"]=M.F.record(self.f.root)
        self.f.stage1.write_bytes(p.canonical(self.f.proof));self.f.write_review()
        self.f.args.review_sha256=p.sha(self.f.review.read_bytes())
        M.F.final(self.f.args)
        f=self.f
        self.a=Namespace(current_root=f.args.out/"rootfs.private-local-ota.squashfs",
                         current_final_receipt=f.args.out/"receipt.json",stage1_receipt=f.stage1,
                         current_source_receipt=f.source,owner_firmware_receipt=f.firmware,
                         unsquashfs=Path("/usr/bin/unsquashfs"),mksquashfs=Path("/usr/bin/mksquashfs"),
                         pseudo_limit=1024**2,review_receipt=f.dir/"maintenance-review.json",
                         out=f.dir/"maintenance",ack_version_only_private_test=True)
        self.a.review_receipt.write_bytes(p.canonical(M.metadata(self.a)[0]))
        self.a.review_sha256=p.sha(self.a.review_receipt.read_bytes())

    def refuse(self):
        with self.assertRaises(ValueError):M.derive(self.a)
        self.assertFalse(self.a.out.exists())

    def test_actual_packed_readback_and_same_owner_key(self):
        self.finalize_fixture()
        a=self.a;before=M.F.record(a.current_root)
        result=M.derive(a)
        self.assertEqual(result["changed"],sorted(set(M.VERSION_FILES)|{M.IDENTITY}))
        self.assertEqual(result["added"],[]);self.assertEqual(result["removed"],[])
        self.assertEqual(result["all_original_xattrs_verified"],1)
        self.assertEqual(M.F.record(a.current_root),before)
        self.assertFalse(result["physical_rollback_verified"]);self.assertFalse(result["public_distribution_approved"])
        root=a.out/"rootfs.squashfs";self.assertEqual(M.F.record(root),result["candidate_root"])
        current=lambda rel:M.F.P.cat(a.unsquashfs,a.current_root,rel)
        newer=lambda rel:M.F.P.cat(a.unsquashfs,root,rel)
        for rel,(old,new) in M.VERSION_FILES.items():
            self.assertEqual(current(rel),old);self.assertEqual(newer(rel),new)
        old=p.immutable_identity(current(M.IDENTITY));new=p.immutable_identity(newer(M.IDENTITY))
        self.assertEqual(new["release"],M.NEW)
        self.assertEqual(set(k for k in old if old[k]!=new[k]),{"release","source_receipt_sha256"})
        self.assertEqual(new["source_receipt_sha256"],M.F.record(a.out/"maintenance-source-receipt.json")["sha256"])
        self.assertEqual(newer(M.PUB),current(M.PUB));self.assertEqual(newer(M.QT),current(M.QT))
        self.assertEqual(set(x.name for x in a.out.iterdir()),{"rootfs.squashfs","receipt.json","maintenance-source-receipt.json"})

    def test_review_hash_and_ack_refused(self):
        self.finalize_fixture();old=self.a.review_sha256
        self.a.review_sha256="0"*64;self.refuse()
        self.a.review_sha256=old;self.a.ack_version_only_private_test=False;self.refuse()

    def test_wrong_review_even_rehashed_refused(self):
        self.finalize_fixture()
        d=p.parse(self.a.review_receipt.read_bytes());d["target_release"]=M.OLD
        self.a.review_receipt.write_bytes(p.canonical(d));self.a.review_sha256=p.sha(self.a.review_receipt.read_bytes())
        self.refuse()

    def test_changed_source_receipt_refused(self):
        self.finalize_fixture();self.a.current_source_receipt.write_bytes(b"wrong")
        self.refuse()

    def test_version_hardlink_refused(self):
        os.link(self.f.tree/"etc/banana/release",self.f.tree/"usr/share/version-alias")
        self.finalize_fixture();self.refuse()

    def test_wrong_version_marker_refused(self):
        f=self.f.tree/"etc/banana/version";f.write_bytes(b"0.8.0.41-beta2\n")
        with self.assertRaises(ValueError):self.finalize_fixture()


if __name__=="__main__":unittest.main()
