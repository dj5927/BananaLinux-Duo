"""Pinned archive/URL/scope guards: no actual network or package build."""
import copy
import json
from pathlib import Path
import runpy
import tempfile
import unittest

B=runpy.run_path(str(Path(__file__).with_name("wayland-backport-source.py")))


class Test(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.p=Path(self.tmp.name)/"observation.json"
        self.v={"scope":B["SCOPE"],"required_scanner_version":"1.25.0",
                "compile_approved":False,"distribution_approved":False,
                "archives":{k:{**v,"actual_archive_bytes":150000,"copying_unchanged_actual":True}
                            for k,v in B["RELEASES"].items()}}

    def receipt(self):
        self.p.write_text(json.dumps(self.v))
        return B["reviewed"](self.p)

    def test_exact_only_and_foreign_source(self):
        r=self.receipt()
        for key,row in B["RELEASES"].items():
            uris=["https+"+row["url"].rsplit("/",1)[0]]
            for n in row["packages"]:
                self.assertTrue(B["match"](r,n,row["version"],key,row["sha256"],uris))
            self.assertFalse(B["match"](r,"unrelated",row["version"],key,row["sha256"],uris))
            self.assertFalse(B["match"](r,row["packages"][0],"1.24.0",key,row["sha256"],uris))
            self.assertFalse(B["match"](r,row["packages"][0],row["version"],key,"a"*64,uris))
            self.assertFalse(B["match"](r,row["packages"][0],row["version"],key,row["sha256"],["https+https://example.invalid"]))
            self.assertFalse(B["match"](r,row["packages"][0],row["version"],key,row["sha256"],uris+uris))
            self.assertFalse(B["match"](None,row["packages"][0],row["version"],key,row["sha256"],uris))

    def test_receipt_no_other_archive_or_approval(self):
        self.v["archives"]["other/file.tar.xz"]=copy.deepcopy(next(iter(self.v["archives"].values())))
        with self.assertRaises(ValueError):self.receipt()
        self.v["archives"].pop("other/file.tar.xz")
        self.v["compile_approved"]=True
        with self.assertRaises(ValueError):self.receipt()

    def test_wrong_notice_or_digest(self):
        row=next(iter(self.v["archives"].values()))
        row["copying_unchanged_actual"]=False
        with self.assertRaises(ValueError):self.receipt()
        row["copying_unchanged_actual"]=True
        row["sha256"]="0"*64
        with self.assertRaises(ValueError):self.receipt()


if __name__=="__main__": unittest.main()
