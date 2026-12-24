#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Regression over prior actual RGDS artifact as fixture only; never emits real receipts."""
import hashlib, importlib.util, json, os, pathlib, tempfile, unittest, sys
HERE=pathlib.Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location("q",HERE/"qualify-systems.py")
q=importlib.util.module_from_spec(sp);sp.loader.exec_module(q)
FIXTURE=pathlib.Path(sys.argv.pop(1)).resolve()
class Admission(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=pathlib.Path(self.temp.name)
        for rel in [q.FBNEO_CORE,*q.FBNEO_NOTICES]:
            dest=self.root/rel;dest.parent.mkdir(parents=True,exist_ok=True)
            # Never modify these hardlinks or the original independently verified fixture.
            os.link(FIXTURE/rel,dest)
        self.owner=self.root/q.FBNEO_OWNER;self.owner.parent.mkdir(parents=True)
        self.receipt=self.root/q.FBNEO_RECEIPT
        with (FIXTURE/q.FBNEO_CORE).open("rb") as f:
            digest=hashlib.file_digest(f,"sha256").hexdigest()
        assert digest=="c6e23d264f601c045d54e9c872b0fdb7a62e7d5f0ada7eb69d59ba236adee8b1"
        self.info={"schema":1,"profile":"duolite","source":q.FBNEO_SOURCE,
                   "archive_sha256":q.FBNEO_ARCHIVE,"core_sha256":digest,
                   "abi":"libretro-api1-init-deinit","purpose":"private-noncommercial",
                   "owner":"duolite-fbneo-dual-owner-v2"}
    def qualify(self):
        self.owner.write_bytes(b"duolite-fbneo-dual-owner-v2\n")
        self.receipt.write_text(json.dumps(self.info))
    def test_actual_elf_without_both_receipts_hidden(self):
        self.assertFalse(q.fbneo_core_ok(self.root))
        self.owner.write_bytes(b"duolite-fbneo-dual-owner-v2\n")
        self.assertFalse(q.fbneo_core_ok(self.root))
        self.qualify();self.owner.unlink();self.assertFalse(q.fbneo_core_ok(self.root))
    def test_fixture_only_with_simulated_receipts(self):
        self.qualify();self.assertTrue(q.fbneo_core_ok(self.root))
    def test_wrong_purpose_source_digest_and_owner(self):
        for k,v in (("purpose","public-commercial"),("source","0"*40),("core_sha256","0"*64),
                    ("profile","retroid-duo"),("abi","guessed")):
            with self.subTest(k=k):
                self.qualify();self.receipt.write_text(json.dumps(dict(self.info,**{k:v})))
                self.assertFalse(q.fbneo_core_ok(self.root))
        self.qualify();self.owner.write_text("duolite-fbneo-dual-owner-v1\n")
        self.assertFalse(q.fbneo_core_ok(self.root))
    def test_symlink_and_missing_notice_refused(self):
        self.qualify();self.owner.unlink()
        target=self.root/"external";target.write_text("duolite-fbneo-dual-owner-v2\n")
        self.owner.symlink_to(target);self.assertFalse(q.fbneo_core_ok(self.root))
        self.owner.unlink();self.qualify()
        # unlink only: never edit a hard-linked original fixture.
        (self.root/"usr/share/licenses/fbneo/license.txt").unlink()
        self.assertFalse(q.fbneo_core_ok(self.root))
    def test_fake_elf_even_with_matching_digest_refused(self):
        self.qualify();path=self.root/q.FBNEO_CORE;path.unlink()
        fake=b"\x7fELF\x02\x01\x01"+b"\0"*9+b"\x03\x00\xb7\x00"+b"\0"*5000
        path.write_bytes(fake)
        self.receipt.write_text(json.dumps(dict(self.info,core_sha256=hashlib.sha256(fake).hexdigest())))
        self.assertFalse(q.fbneo_core_ok(self.root))
if __name__=="__main__": unittest.main()
