#!/usr/bin/env python3
"""Actual compressed synthetic clean component audit; never an owner image."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import shutil

T=Path(__file__).resolve().parents[1]/"duolite/qualify-owner-clean-component.py"
S=importlib.util.spec_from_file_location("component",T)
Q=importlib.util.module_from_spec(S);S.loader.exec_module(Q)
R=Q.R;C=Q.C

class Component(unittest.TestCase):
    def test_final_compressed_root_and_negative_markers_aliases(self):
        with tempfile.TemporaryDirectory(prefix="clean-component-") as tmp:
            w=Path(tmp);build=w/"build";config=C.generate(build,C.PRIVATE.read_text());(build/".config").write_text(config.read_text())
            kernel=build/"build/linux-custom";kernel.mkdir(parents=True)
            (kernel/".config").write_text('CONFIG_EXTRA_FIRMWARE=""\n')
            images=build/"images";images.mkdir()
            payload=w/"payload";etc=payload/"etc/banana";etc.mkdir(parents=True)
            for n,v in (("board","duolite"),("update-family",R.FAMILY),("release",R.VERSION),
                        ("owner-root-incomplete","duolite-owner-clean-root-not-bootable-v1")):
                (etc/n).write_text(v+"\n")
            policy=json.loads((T.parent/"owner-alpha6-firmware-policy.json").read_text())
            for f in policy["firmware"]:(payload/f["path"]).parent.mkdir(parents=True,exist_ok=True)
            root=images/"rootfs.squashfs"
            def build_root():
                root.unlink(missing_ok=True)
                subprocess.run([str(MKSQ),str(payload),str(root),"-comp","lz4","-all-root",
                   "-mkfs-time","0","-all-time","0","-processors","1","-mem","64M","-no-progress"],check=True,stdout=subprocess.DEVNULL)
            def qualify(name):
                with patch.object(Q.shutil,"disk_usage",return_value=shutil._ntuple_diskusage(8*1024**3,0,8*1024**3)):
                    return Q.qualify(build,w/name,UNSQ,8*1024**2)
            build_root();proof=qualify("good")
            self.assertEqual(proof["excluded_firmware_paths"],17)
            self.assertFalse(proof["public_distribution_approved"]);self.assertFalse(proof["ota_enabled"])
            manifest=w/"good/manifest.json"
            self.assertEqual(R.load_manifest(manifest,proof["manifest_sha256"])["clean_sha256"],R.digest(root))
            self.assertEqual(set(p.name for p in (w/"good").iterdir()),{"manifest.json","receipt.json","QUALIFICATION-ONLY.txt"})
            (etc/"owner-root-incomplete").unlink();build_root()
            with self.assertRaises(ValueError):qualify("missing")
            self.assertFalse((w/"missing").exists())
            (etc/"owner-root-incomplete").write_text("duolite-owner-clean-root-not-bootable-v1\n")
            (etc/"alias").symlink_to("/lib/firmware/qcom/a630_sqe.fw");build_root()
            with self.assertRaisesRegex(ValueError,"firmware symlink alias"):qualify("alias")
            self.assertFalse((w/"alias").exists())
            (etc/"alias").unlink();(etc/"update-enabled").write_text(R.FAMILY+"\n");build_root()
            with self.assertRaisesRegex(ValueError,"OTA enabled"):qualify("enabled")
            self.assertFalse((w/"enabled").exists())
            (etc/"update-enabled").unlink();build_root();(kernel/".config").write_text('CONFIG_EXTRA_FIRMWARE="vendor.bin"\n')
            with self.assertRaisesRegex(ValueError,"built-in extra firmware"):qualify("kernel")
            self.assertFalse((w/"kernel").exists())

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--mksquashfs",type=Path,required=True);p.add_argument("--unsquashfs",type=Path,required=True)
    a=p.parse_args();MKSQ=a.mksquashfs;UNSQ=a.unsquashfs
    unittest.main(argv=[__file__],verbosity=2)
