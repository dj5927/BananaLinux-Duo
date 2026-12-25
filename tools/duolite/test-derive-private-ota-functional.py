#!/usr/bin/env python3
"""Nondevice synthetic actual packed composition and strict rejections."""
from argparse import Namespace
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import unittest

HERE=Path(__file__).resolve().parent
def load(name,file):
    s=spec_from_file_location(name,HERE/file);m=module_from_spec(s);s.loader.exec_module(m);return m
D=load("functional","derive-private-ota-functional.py")
T=load("maintenance_fixture","test-derive-private-ota-maintenance.py")
p=D.p
F=D.F
def elf(tag):return b"\x7fELF\x02\x01"+b"\0"*12+b"\xb7\0"+tag


class TestFunctional(unittest.TestCase):
    def setUp(self):
        self.t=T.TestMaintenance("test_actual_packed_readback_and_same_owner_key")
        self.t.setUp();self.addCleanup(self.t.doCleanups)
        t=self.t.f.tree
        for rel,val,mode in (("usr/bin/banana-ui",elf(b"old ui"),0o755),
                             ("usr/sbin/bananad",elf(b"old daemon"),0o755),
                             (D.AUDIO_MARKER,D.ACTIVE,0o644)):
            f=t/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(val);f.chmod(mode)
        self.t.finalize_fixture();D.M.derive(self.t.a)
        a=self.t.a
        inp=self.t.f.dir/"functional-input";inp.mkdir()
        (inp/"receipts").mkdir();sr=inp/"receipts/fixture.json";sr.write_bytes(b'{"synthetic":true}\n')
        rows=[]
        for rel,new in (("usr/bin/banana-ui",elf(b"longer new functional ui")),
                        ("usr/sbin/bananad",elf(b"new")), (D.AUDIO_MARKER,D.RETIRED)):
            payload=inp/"payload"/rel;payload.parent.mkdir(parents=True,exist_ok=True);payload.write_bytes(new)
            old=D.packed_cat(a.unsquashfs,a.out/"rootfs.squashfs",rel)
            rows.append({"path":rel,"before":D.M.rec_bytes(old),"after":D.M.rec_bytes(new),
                         "mode":"0644" if rel==D.AUDIO_MARKER else "0755","source_commit":"a"*40,
                         "source_receipt":"receipts/fixture.json","source_receipt_identity":F.record(sr)})
        self.manifest={"schema":D.DELTA,"scope":D.SCOPE,"board":p.BOARD,"family":p.FAMILY,"layout":p.LAYOUT,
                       "target_release":D.NEW,"beta3_root":F.record(a.current_root),
                       "beta4_root":F.record(a.out/"rootfs.squashfs"),"changes":rows}
        self.a=Namespace(beta3_root=a.current_root,beta3_receipt=a.current_final_receipt,
                         beta4_root=a.out/"rootfs.squashfs",beta4_receipt=a.out/"receipt.json",
                         beta4_source_receipt=a.out/"maintenance-source-receipt.json",
                         owner_firmware_receipt=a.owner_firmware_receipt,delta_manifest=inp/"delta.json",input_dir=inp,
                         unsquashfs=a.unsquashfs,mksquashfs=a.mksquashfs,pseudo_limit=1024**2,
                         review_receipt=inp/"review.json",out=self.t.f.dir/"functional-result",ack_private_functional_test=True)
        self.write_manifest();self.write_review()

    def write_manifest(self):
        raw=p.canonical(self.manifest);self.a.delta_manifest.write_bytes(raw);self.a.delta_manifest_sha256=p.sha(raw)

    def write_review(self):
        raw=p.canonical(D.metadata(self.a)[0]);self.a.review_receipt.write_bytes(raw);self.a.review_sha256=p.sha(raw)

    def refuse(self):
        with self.assertRaises(ValueError):D.derive(self.a)
        self.assertFalse(self.a.out.exists())

    def test_actual_variable_size_functional_root_and_two_start_identities(self):
        result=D.derive(self.a);a=self.a
        root=a.out/"rootfs.squashfs"
        self.assertEqual(result["changed"],sorted({r["path"] for r in self.manifest["changes"]}|set(D.VERSIONS)|{D.M.IDENTITY}))
        self.assertEqual(result["added"],[]);self.assertEqual(result["removed"],[])
        self.assertEqual(result["all_original_xattrs_verified"],1)
        self.assertEqual(F.record(root),result["candidate_root"])
        for row in self.manifest["changes"]:
            self.assertEqual(D.M.rec_bytes(D.packed_cat(a.unsquashfs,root,row["path"])),row["after"])
        self.assertEqual(D.packed_cat(a.unsquashfs,root,D.M.QT),b"duolite-private-qt-widget-test-v1\n")
        target=D.packed_cat(a.unsquashfs,root,D.M.IDENTITY)
        self.assertEqual(p.immutable_identity(target)["release"],D.NEW)
        self.assertEqual(p.immutable_identity(target)["source_receipt_sha256"],F.record(a.out/"functional-source-receipt.json")["sha256"])
        # The unchanged parser accepts each exact source identity only with
        # its own from_identity_sha256. No cross-source fallback.
        starts=[D.packed_cat(a.unsquashfs,x,D.M.IDENTITY) for x in (a.beta3_root,a.beta4_root)]
        for i,start in enumerate(starts):
            manifest={"schema":p.UPDATE_SCHEMA,"mode":p.MODE,"from_identity_sha256":p.sha(start),
                      "target_identity":p.immutable_identity(target),
                      "archive":{"name":"banana-duolite-rgds-"+D.NEW+".update.tar","bytes":1024,"sha256":"a"*64},
                      "members":{n:{"bytes":1,"sha256":"b"*64} for n in p.ota.REQUIRED}}
            raw=p.canonical(manifest)
            p.verify_manifest(start,raw)
            with self.assertRaises(ValueError):p.verify_manifest(starts[1-i],raw)
            with self.assertRaises(ValueError):p.verify_manifest(target,raw)

    def test_changed_payload_refused(self):
        rel=self.manifest["changes"][0]["path"];f=self.a.input_dir/"payload"/rel;f.write_bytes(b"wrong");self.refuse()

    def test_changed_source_receipt_refused(self):
        (self.a.input_dir/"receipts/fixture.json").write_bytes(b"changed");self.refuse()

    def test_protected_marker_refused_even_rehashed(self):
        self.manifest["changes"][2]["path"]=D.M.QT;self.write_manifest();self.refuse()

    def test_exact_ui_only_preserves_existing_audio_marker(self):
        self.manifest["changes"]=[self.manifest["changes"][0]];self.write_manifest();self.write_review()
        result=D.derive(self.a)
        self.assertEqual(result["changed"],sorted({"usr/bin/banana-ui",D.M.IDENTITY}|set(D.VERSIONS)))
        self.assertEqual(D.packed_cat(self.a.unsquashfs,self.a.out/"rootfs.squashfs",D.AUDIO_MARKER),D.ACTIVE)

    def test_marker_only_refused_even_rehashed(self):
        self.manifest["changes"]=[self.manifest["changes"][2]];self.write_manifest();self.refuse()

    def test_wrong_retirement_bytes_refused_even_rehashed(self):
        row=self.manifest["changes"][2];f=self.a.input_dir/"payload"/row["path"]
        f.write_bytes(b"arbitrary marker\n");row["after"]=F.record(f);self.write_manifest();self.refuse()

    def test_ppsspp_runner_exact_record_only(self):
        row={"before":{"sha256":D.PSP_BEFORE},"after":{"sha256":D.PSP_AFTER},
             "source_commit":"5528e4982669e207fe2c31459c0b3a910e5048e2","mode":"0755"}
        D.check_ppsspp_runner(row)
        row["source_commit"]="66597320ba1ae63828cc9bba431899cb12553100";D.check_ppsspp_runner(row)
        row["source_commit"]="0"*40
        with self.assertRaises(ValueError):D.check_ppsspp_runner(row)
        row["source_commit"]="5528e4982669e207fe2c31459c0b3a910e5048e2";row["after"]["sha256"]="0"*64
        with self.assertRaises(ValueError):D.check_ppsspp_runner(row)

    def test_review_hash_ack_and_ancestry_refused(self):
        original=self.a.review_sha256;self.a.review_sha256="0"*64;self.refuse()
        self.a.review_sha256=original;self.a.ack_private_functional_test=False;self.refuse()
        self.a.ack_private_functional_test=True;self.a.beta4_receipt=self.a.beta3_receipt;self.refuse()


if __name__=="__main__":unittest.main()
