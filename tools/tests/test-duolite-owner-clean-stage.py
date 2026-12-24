#!/usr/bin/env python3
"""Synthetic staging and shell guards; no package download or device access."""
import ast
import hashlib
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

REPO=Path(__file__).resolve().parents[2]
BOARD=REPO/"buildroot/board/duolite"
STAGE=BOARD/"owner-clean-stage.py"
GEN=REPO/"tools/duolite/prepare-owner-clean-config.py"
def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
C=module(STAGE,"stage")
G=module(GEN,"gen")
BLOB=b"synthetic owner firmware only"
FILE="lib/firmware/qcom/fixture.bin"
RECORDS={FILE:dict(path=FILE,bytes=len(BLOB),sha256=hashlib.sha256(BLOB).hexdigest(),uid=0,gid=0,mode="644")}

class CleanStage(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix="duolite-clean-")
        self.work=Path(self.tmp.name)
        self.root=self.work/"target";self.root.mkdir()
        for name in ("etc/banana","lib/firmware/qcom","usr/lib","usr/share"):
            (self.root/name).mkdir(parents=True,exist_ok=True)
    def tearDown(self):self.tmp.cleanup()
    def put(self,relative,contents=BLOB,mode=0o644):
        p=self.root/relative;p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(contents);p.chmod(mode);return p
    def reject_with(self,path,pattern):
        known=self.put(FILE)
        with self.assertRaisesRegex(ValueError,pattern):C.prepare(self.root,RECORDS)
        self.assertEqual(known.read_bytes(),BLOB)
        self.assertFalse((self.root/C.MARKER).exists())
        self.assertTrue(path.exists() or path.is_symlink())
    def test_exact_strip_only_from_synthetic_policy(self):
        p=self.put(FILE)
        normal=self.put("usr/share/same-size",b"x"*len(BLOB))
        C.prepare(self.root,RECORDS)
        self.assertFalse(p.exists())
        self.assertEqual(normal.read_bytes(),b"x"*len(BLOB))
        self.assertEqual((self.root/C.MARKER).read_text(),C.MARKER_TEXT)
        C.audit(self.root,RECORDS)
        self.put(FILE)
        with self.assertRaisesRegex(ValueError,"remains"):C.audit(self.root,RECORDS)
    def test_unknown_firmware(self):
        self.reject_with(self.put("lib/firmware/unknown.bin",b"unknown"),"unknown")
    def test_renamed_exact_blob(self):
        self.reject_with(self.put("usr/share/renamed"),"outside approved")
    def test_wrong_hash(self):
        self.put(FILE,b"x"*len(BLOB))
        with self.assertRaisesRegex(ValueError,"metadata/hash"):C.prepare(self.root,RECORDS)
        self.assertEqual((self.root/FILE).read_bytes(),b"x"*len(BLOB))
    def test_symlink_alias(self):
        alias=self.root/"usr/share/alias";alias.symlink_to("../../lib/firmware/qcom/fixture.bin")
        self.reject_with(alias,"symlink or alias")
    def test_firmware_root_symlink(self):
        alias=self.root/"usr/lib/firmware";alias.symlink_to("/etc")
        self.reject_with(alias,"unsafe firmware root/alias")
    def test_hardlinked_payload(self):
        p=self.put(FILE);os.link(p,self.root/"usr/share/hardlink")
        with self.assertRaisesRegex(ValueError,"metadata/hash|outside approved"):C.prepare(self.root,RECORDS)
        self.assertTrue(p.is_file())
    def test_activation_hard_refusal(self):
        p=self.put(FILE);self.put("etc/banana/update-enabled",b"duolite-rgds-v1\n")
        with self.assertRaisesRegex(ValueError,"OTA marker"):C.prepare(self.root,RECORDS)
        self.assertTrue(p.is_file())
    def test_fresh_isolated_config_and_preflight_shell(self):
        out=self.work/"output"
        requested=G.generate(out,G.PRIVATE.read_text())
        self.assertTrue(G.verify(requested.read_text(),G.PRIVATE.read_text()))
        with self.assertRaisesRegex(ValueError,"new"):G.generate(out,G.PRIVATE.read_text())
        (out/".config").write_text(requested.read_text())
        target=out/"target";target.mkdir()
        (target/"etc/banana").mkdir(parents=True)
        (target/"lib").mkdir();(target/"usr/lib").mkdir(parents=True)
        for phase in ("preflight","prepare"):
            result=subprocess.run(["python3",str(STAGE),phase,str(target),str(out),str(out/".config")],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
        marker=target/C.MARKER
        self.assertEqual(marker.read_text(),C.MARKER_TEXT)
        for path in C.load_policy():
            self.assertTrue((target/path).parent.is_dir())
            self.assertFalse((target/path).exists())
        # The final shell must refuse a non-fakeroot copy with real non-root
        # ownership; in a root runner the same synthetic tree should pass.
        final=out/"build/buildroot-fs/squashfs/target";final.parent.mkdir(parents=True)
        shutil.copytree(target,final,symlinks=True)
        env=dict(os.environ,BASE_DIR=str(out),BR2_CONFIG=str(out/".config"))
        result=subprocess.run(["sh",str(BOARD/"owner-clean-pre-compression.sh"),str(final)],env=env,capture_output=True,text=True)
        if os.geteuid()==0:self.assertEqual(result.returncode,0,result.stderr)
        else:
            self.assertNotEqual(result.returncode,0)
            self.assertIn("not root-owned",result.stderr)
        C.audit(final,C.load_policy(),final=False)
        (final/FILE).write_bytes(BLOB)
        result=subprocess.run(["sh",str(BOARD/"owner-clean-pre-compression.sh"),str(final)],env=env,capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)
        self.assertIn("unknown",result.stderr)
        # Wrong profile/sentinel is rejected prior to any clean mutation.
        (out/C.SENTINEL).unlink()
        result=subprocess.run(["python3",str(STAGE),"preflight",str(target),str(out),str(out/".config")],capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)
    def test_postimage_never_builds_factory_sd_in_clean_context(self):
        self.put(C.MARKER,C.MARKER_TEXT.encode())
        env=dict(os.environ,TARGET_DIR=str(self.root),BINARIES_DIR=str(self.work/"images"),BASE_DIR=str(self.work))
        (self.work/"images").mkdir()
        result=subprocess.run(["sh",str(BOARD/"post-image.sh")],env=env,capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0);self.assertIn("factory SD image generation forbidden",result.stderr)
        self.assertEqual(list((self.work/"images").iterdir()),[])
    def test_early_boot_refuses_incomplete_root_before_mounts(self):
        # Execute just the guard, not the remaining real init script.
        script=(BOARD/"rootfs/etc/init.d/rcS").read_text()
        guard=script.split(". /etc/banana/hardware.env",1)[0]
        marker=self.work/"incomplete";console=self.work/"console"
        guard=guard.replace("/etc/banana/owner-root-incomplete",str(marker)).replace("/dev/console",str(console))
        guard=guard.replace("while :; do sleep 60; done","exit 69") # model the deliberate infinite stop
        fake=self.work/"guard";fake.write_text(guard+"\necho reached-runtime\n")
        clean=subprocess.run(["sh",str(fake)],capture_output=True,text=True)
        self.assertEqual(clean.returncode,0);self.assertIn("reached-runtime",clean.stdout)
        marker.write_text(C.MARKER_TEXT)
        blocked=subprocess.run(["sh",str(fake)],capture_output=True,text=True)
        self.assertEqual(blocked.returncode,69)
        self.assertNotIn("reached-runtime",blocked.stdout)
        self.assertIn("qualification required",console.read_text())
    def test_ota_sealer_refuses_clean_incomplete_root(self):
        images=self.work/"images";images.mkdir()
        for name in ("Image","sm6125-retroid-pocket-duo-lite.dtb","rootfs.squashfs"):(images/name).write_bytes(b"fixture")
        fake=self.work/"unsquashfs"
        fake.write_text("""#!/bin/sh
case "$3" in
etc/banana/board) echo duolite ;;
etc/banana/update-family) echo duolite-rgds-v1 ;;
etc/banana/release) echo 0.8.0.41-beta1 ;;
etc/banana/owner-root-incomplete) echo duolite-owner-clean-root-not-bootable-v1 ;;
*) exit 1 ;;
esac
""".replace("0.8.0.41-beta1", (BOARD/"RELEASE").read_text().strip()))
        fake.chmod(0o755)
        result=subprocess.run(["python3",str(REPO/"tools/duolite/package-ota.py"),"--images",str(images),
             "--out",str(self.work/"out"),"--unsquashfs",str(fake),"--qualification-only"],capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0);self.assertIn("incomplete root cannot be sealed",result.stderr)
        self.assertFalse((self.work/"out").exists())
    def test_board_validator_keeps_ordinary_private_and_clean_separate(self):
        script=BOARD/"check-board-root.py"
        node=ast.parse(script.read_text())
        lists={n.targets[0].id:ast.literal_eval(n.value) for n in node.body
               if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ("required_exec","required_paths","firmware_paths")}
        self.put("etc/banana/board",b"duolite\n")
        self.put("etc/banana/update-family",b"duolite-rgds-v1\n")
        for n in lists["required_exec"]:self.put(n,b"fixture",0o755)
        for n in lists["required_paths"]:self.put(n,b"fixture")
        for name,destination in (("var/lib/alsa","/run/banana/alsa"),("var/lib/tqftpserv","/run/banana/tqftpserv"),
            ("var/lib/bluetooth","/run/banana/bluetooth"),("var/lib/bluealsa","/run/banana/bluealsa"),
            ("etc/resolv.conf","../run/resolv.conf")):
            p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.symlink_to(destination)
        def validate(*args):
            return subprocess.run(["python3",str(script),str(self.root),*args],capture_output=True,text=True)
        for n in lists["firmware_paths"]:self.put(n,b"synthetic private fixture")
        self.assertEqual(validate().returncode,0)
        # Ordinary validator continues refusing absent private firmware.
        for n in lists["firmware_paths"]:(self.root/n).unlink()
        self.assertNotEqual(validate().returncode,0)
        C.prepare(self.root,C.load_policy())
        result=validate("--owner-clean");self.assertEqual(result.returncode,0,result.stderr)
        self.assertNotEqual(validate().returncode,0)
        (self.root/"lib/firmware/qcom/unknown").write_bytes(BLOB)
        result=validate("--owner-clean");self.assertNotEqual(result.returncode,0);self.assertIn("unknown",result.stderr)

if __name__=="__main__":unittest.main(verbosity=2)
