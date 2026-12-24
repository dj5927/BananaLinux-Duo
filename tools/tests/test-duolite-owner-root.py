#!/usr/bin/env python3
"""Synthetic-only owner reconstruction: no vendor payload, block or network."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import tarfile
from unittest.mock import patch
import unittest

SCRIPT=Path(__file__).resolve().parents[1]/"duolite/reconstruct-owner-root.py"
SPEC=importlib.util.spec_from_file_location("ownerroot",SCRIPT)
M=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(M)
SENTINEL=b"SYNTHETIC_OWNER_FIRMWARE_NOT_REAL\x00"*5
PATH="lib/firmware/qcom/owner-test.bin"

class Ownership(unittest.TestCase):
    def setUp(self):
        # These tiny synthetic fixtures model an adequate production workspace;
        # CI/shared /tmp free space is not the actual owner's disk budget.
        # The resource-refusal test overrides this mock with zero available.
        disk=patch.object(M.shutil,"disk_usage",return_value=shutil._ntuple_diskusage(
            8*1024**3,0,8*1024**3))
        disk.start();self.addCleanup(disk.stop)
        self.temp=tempfile.TemporaryDirectory(prefix="owner-root-test-")
        self.work=Path(self.temp.name)
        self.clean_root=self.work/"clean-input";self.owner_root=self.work/"owner-input"
        for root,version in ((self.clean_root,M.VERSION),(self.owner_root,"0.8.0.41-duo-alpha.6")):
            etc=root/"etc/banana";etc.mkdir(parents=True);(root/"lib/firmware/qcom").mkdir(parents=True)
            for name,value in (("board","duolite"),("update-family",M.FAMILY),("release",version)):
                (etc/name).write_text(value+"\n")
        (self.clean_root/"etc/ordinary data").write_bytes(b"unrelated clean payload")
        os.link(self.clean_root/"etc/ordinary data",self.clean_root/"etc/hardlink")
        os.setxattr(self.clean_root/"etc/ordinary data","user.owner-test",b"value\x00xattr")
        (self.clean_root/"etc/zero").touch()
        with (self.clean_root/"etc/sparse").open("wb") as f:f.truncate(1024**2)
        (self.clean_root/"etc/relative link").symlink_to("../etc/ordinary data")
        (self.clean_root/"etc/absolute link").symlink_to("/run/banana/fixture")
        (self.owner_root/PATH).write_bytes(SENTINEL)
        (self.owner_root/PATH).chmod(0o644)
        self.clean=self.work/"clean.sq";self.owner=self.work/"owner.sq"
        self.build(self.clean_root,self.clean,extra=["-p","dev D 0 755 0 0","-p","dev/console C 0 600 0 0 5 1",
             "-p","usr D 0 755 0 0","-p","usr/test D 0 750 43 55"])
        self.build(self.owner_root,self.owner)
        self.manifest={"format":M.FORMAT,"family":M.FAMILY,"version":M.VERSION,
            "clean_sha256":M.digest(self.clean),"clean_bytes":self.clean.stat().st_size,
            "owner_sha256":M.digest(self.owner),"owner_bytes":self.owner.stat().st_size,
            "clean_pseudo_limit":8*1024**2,"root_limit":8*1024**2}
        self.policy={"owner_bytes":self.owner.stat().st_size,"owner_sha256":M.digest(self.owner),"owner_version":"0.8.0.41-duo-alpha.6",
           "firmware":[{"path":PATH,"bytes":len(SENTINEL),"sha256":hashlib.sha256(SENTINEL).hexdigest(),
                        "uid":0,"gid":0,"mode":"644"}]}
    def tearDown(self): self.temp.cleanup()
    def build(self,src,out,extra=()):
        out.unlink(missing_ok=True)
        subprocess.run([str(MKSQ),str(src),str(out),"-comp","lz4","-noappend","-exit-on-error",
            "-processors","1","-mem","64M","-no-progress","-mkfs-time","0","-all-time","0","-all-root",
            "-pseudo-override",*extra],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
    def refresh_clean(self):
        self.build(self.clean_root,self.clean)
        self.manifest.update(clean_sha256=M.digest(self.clean),clean_bytes=self.clean.stat().st_size)
    def refresh_owner(self):
        self.build(self.owner_root,self.owner)
        self.manifest.update(owner_sha256=M.digest(self.owner),owner_bytes=self.owner.stat().st_size)
        self.policy.update(owner_sha256=M.digest(self.owner),owner_bytes=self.owner.stat().st_size)
    def go(self,out="result"):
        return M.reconstruct(self.manifest,self.clean,self.owner,self.work/out,UNSQ,MKSQ,self.policy)
    def reject(self,pattern):
        with self.assertRaisesRegex(M.Reject,pattern): self.go()
        self.assertFalse((self.work/"result").exists())
        self.assertFalse(list(self.work.glob(".owner-private-*")))
    def test_exact_owner_metadata_and_no_transferable_payload(self):
        # The transferable object is clean root + manifest; neither contains
        # the synthetic local bytes, even after decompression.
        clean_pf=self.work/"peek.pf";M.export_pseudo(UNSQ,self.clean,clean_pf,8*1024**2)
        self.assertNotIn(SENTINEL,clean_pf.read_bytes())
        self.assertNotIn(SENTINEL,json.dumps(self.manifest).encode())
        receipt=self.go();out=self.work/"result"/"rootfs.owner-local.squashfs"
        self.assertTrue(receipt["private_owner_local_only"])
        self.assertFalse(receipt["physical_boot_verified"]);self.assertFalse(receipt["ota_enabled"])
        self.assertEqual(receipt["firmware_entries"],1)
        result_pf=self.work/"result-peek.pf";M.export_pseudo(UNSQ,out,result_pf,8*1024**2)
        result=M.Pseudo(result_pf);base=M.Pseudo(clean_pf)
        self.assertEqual(result.file_hash(PATH),hashlib.sha256(SENTINEL).hexdigest())
        self.assertEqual(result.entries[PATH][2:5],(0o644,0,0))
        self.assertEqual(result.entries["usr/test"][2:5],(0o750,43,55))
        self.assertEqual(result.entries["dev/console"],base.entries["dev/console"])
        self.assertEqual(result.attrs,base.attrs)
        self.assertEqual(result.entries["etc/relative link"],base.entries["etc/relative link"])
        self.assertIn("etc/hardlink",result.entries)
        self.assertEqual({n:v for n,v in result.semantics().items() if n!=PATH},base.semantics())
        self.assertFalse(list(self.work.glob(".owner-private-*")))
        self.assertEqual(receipt["candidate_sha256"],M.digest(out))
        self.assertEqual(self.manifest["clean_sha256"],M.digest(self.clean))
    def test_transfer_archive_contains_clean_image_only(self):
        manifest=self.work/"manifest.json";manifest.write_text(json.dumps(self.manifest))
        bundle=self.work/"transfer-fixture.tar"
        # Synthetic transferable fixture only; no generated owner output.
        with tarfile.open(bundle,"w",format=tarfile.USTAR_FORMAT) as t:
            t.add(self.clean,arcname="rootfs.clean.squashfs")
            t.add(manifest,arcname="manifest.json")
        with tarfile.open(bundle,"r:") as t:
            self.assertEqual(set(t.getnames()),{"rootfs.clean.squashfs","manifest.json"})
            self.assertTrue(all(m.isreg() for m in t.getmembers()))
            clean_copy=self.work/"received.sq"
            with t.extractfile("rootfs.clean.squashfs") as f: clean_copy.write_bytes(f.read())
            self.assertEqual(M.digest(clean_copy),self.manifest["clean_sha256"])
            self.assertNotIn(SENTINEL,t.extractfile("manifest.json").read())
        check=self.work/"received.pf";M.export_pseudo(UNSQ,clean_copy,check,8*1024**2)
        self.assertNotIn(SENTINEL,check.read_bytes())
        M.verify_clean(M.Pseudo(check),self.policy)
    def test_missing_firmware(self):
        (self.owner_root/PATH).unlink();self.refresh_owner()
        self.reject("local squashfs tool|wrong owner firmware")
    def test_wrong_owner_version_with_valid_hash(self):
        (self.owner_root/"etc/banana/release").write_text("foreign\n");self.refresh_owner()
        self.reject("wrong board/family/version")
    def test_resource_refusal_before_output(self):
        with patch.object(M.shutil,"disk_usage",return_value=shutil._ntuple_diskusage(1,1,0)):
            self.reject("insufficient local workspace")
    def test_owner_input_symlink(self):
        link=self.work/"owner-link";link.symlink_to(self.owner)
        self.owner=link;self.reject("canonical regular file")
    def test_wrong_owner_digest(self):
        self.manifest["owner_sha256"]="0"*64;self.reject("owner root")
    def test_wrong_firmware_bytes_with_valid_owner_digest(self):
        (self.owner_root/PATH).write_bytes(b"x"*len(SENTINEL));self.refresh_owner();self.reject("firmware hash")
    def test_wrong_firmware_mode(self):
        (self.owner_root/PATH).chmod(0o600);self.refresh_owner();self.reject("owner firmware metadata")
    def test_owner_firmware_symlink(self):
        (self.owner_root/PATH).unlink();(self.owner_root/PATH).symlink_to("/etc/passwd");self.refresh_owner()
        self.reject("owner firmware metadata|local squashfs tool")
    def test_wrong_clean_hash(self):
        self.manifest["clean_sha256"]="0"*64;self.reject("wrong clean root")
    def test_clean_existing_firmware(self):
        (self.clean_root/PATH).write_bytes(SENTINEL);self.refresh_clean();self.reject("firmware already present")
    def test_clean_renamed_firmware(self):
        (self.clean_root/"etc/renamed").write_bytes(SENTINEL);self.refresh_clean();self.reject("firmware bytes found")
    def test_clean_firmware_alias(self):
        (self.clean_root/"lib/firmware/qcom/strange").symlink_to("/etc/banana/board")
        self.refresh_clean();self.reject("non-directory firmware payload")
    def test_clean_firmware_parent_symlink(self):
        (self.clean_root/"lib/firmware/qcom").rmdir();(self.clean_root/"lib/firmware/qcom").symlink_to("/etc")
        self.refresh_clean();self.reject("firmware path ancestor")
    def test_activation_marker_refused(self):
        (self.clean_root/"etc/banana/update-enabled").write_text(M.FAMILY+"\n")
        self.refresh_clean();self.reject("OTA enabled")
    def test_fake_pseudo_command_and_traversal(self):
        bad=self.work/"bad.pf"
        for record in (b"etc/x F 0 644 0 0 touch /tmp/no\n",b"../outside D 0 755 0 0\n",
                       b"etc/x R 0 644 0 0 4 2 0\n"):
            bad.write_bytes(b"/ D 0 755 0 0\n"+record+M.MARKER)
            with self.assertRaises(M.Reject):M.Pseudo(bad)
    def test_manifest_hash_and_new_output(self):
        mp=self.work/"manifest.json";mp.write_text(json.dumps(self.manifest))
        self.assertEqual(M.load_manifest(mp,M.digest(mp)),self.manifest)
        with self.assertRaises(M.Reject): M.load_manifest(mp,"0"*64)
        (self.work/"result").mkdir()
        with self.assertRaises(M.Reject): self.go()

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--mksquashfs",type=Path,required=True)
    p.add_argument("--unsquashfs",type=Path,required=True)
    a=p.parse_args();MKSQ=a.mksquashfs;UNSQ=a.unsquashfs
    unittest.main(argv=[__file__],verbosity=2)
