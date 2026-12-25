#!/usr/bin/env python3
"""Synthetic positive/negative expanded composition fixture, not a real image."""
import copy,hashlib,importlib.util,os,tempfile,unittest
from pathlib import Path
from unittest import mock
P=Path(__file__).resolve().parents[2]/"tools/duolite/owner-local-expanded-sa-test.py"
spec=importlib.util.spec_from_file_location("expanded",P)
M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)
R=M.R;B=M.B;SA=M.SA
VER="0.8.0.41-beta3";H="a"*64
def sha(b):return hashlib.sha256(b).hexdigest()
def pseudo(path,files,alias=None):
    dirs={"/"}|{d for p in files for d in R.parent_paths(p)}
    with path.open("xb") as f:
        for d in sorted(dirs):f.write(M.encode_path(d)+b" D 100 755 0 0\n")
        pos=0
        for p,v in sorted(files.items()):
            mode,data=v
            f.write(M.encode_path(p)+f" R 100 {mode:o} 0 0 {len(data)} {pos} 0\n".encode());pos+=len(data)
        if alias:f.write(M.encode_path(alias[0])+b" L "+M.encode_path(alias[1])+b"\n")
        f.write(R.MARKER)
        for p,v in sorted(files.items()):f.write(v[1])
    return R.Pseudo(path)
class ExpandedFixture(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name).resolve()
        self.payload=self.root/"payload";self.payload.mkdir()
        self.basefiles={
            "etc/banana/board":(0o644,b"duolite\n"),"etc/banana/update-family":(0o644,(R.FAMILY+"\n").encode()),
            "etc/banana/release":(0o644,(VER+"\n").encode()),B["NEW"]:(0o644,B["NEW_CONTENT"]),
            SA["GPU_MARK"]:(0o644,SA["GPU_BYTES"]),SA["MARK"]:(0o644,SA["MARK_BYTES"]),SA["KYU_MARK"]:(0o644,SA["KYU_BYTES"]),
            SA["REGISTRY"]:(0o644,b"[nds]\nname = Nintendo DS (BananaDS TEST)\n\n[easyrpg]\nname = EasyRPG (TEST)\n\n[pc98]\nname = PC-98\n"),
            SA["WITHHELD"]:(0o644,b"psp\nsaturn\ndreamcast\nfbneo\nn3ds\n3ds_native\n"),
            "usr/bin/bananafront":(0o755,b"old-static-fixture"),"usr/share/banana/unrelated.txt":(0o644,b"preserve-me")
        }
        self.old=pseudo(self.root/"old.pf",self.basefiles)
        rows={}
        for group,paths in M.REQUIRED.items():
            for path in sorted(paths):
                if path=="usr/lib/libQt6Core.so.6":continue
                data=M.MARKERS[path][1] if path in M.MARKERS else b"#!/bin/sh\n# fixture only\n" if path in M.SCRIPT_REQUIRED else b"synthetic data only"
                mode=0o755 if path in M.SCRIPT_REQUIRED or path=="usr/bin/bananafront" else 0o644
                if path=="usr/libexec/banana/flycast-owner-storage.py":mode=0o644
                self.add(rows,group,path,data,mode)
        self.add(rows,"qt6","usr/lib/libQt6Core.so.6.12.1",b"synthetic Qt target fixture",0o644)
        link="usr/lib/libQt6Core.so.6"
        (self.payload/link).symlink_to("libQt6Core.so.6.12.1")
        rows[link]={"group":"qt6","before":None,"after":{"kind":"symlink","mode":0o777,"target":"libQt6Core.so.6.12.1"}}
        self.add(rows,"saturn","usr/share/banana/pirry/notices/A B.txt",b"notice test",0o644)
        self.manifest={"format":M.FORMAT,"scope":M.SCOPE,"base_source":"b"*40,"base_clean":{"sha256":H,"bytes":100},
                       "base_components_sha256":H,"groups":{g:{"receipt_sha256":H,"source_commits":["c"*40]} for g in M.GROUPS},
                       "components":rows,"directories":sorted({d for p in rows for d in R.parent_paths(p) if d!="/" and d not in self.old.entries})}
        self.w={"source":self.manifest["base_source"],"clean":self.manifest["base_clean"],"integrated_lock_sha256":H,"sealed_receipt_sha256":H}
    def add(self,rows,group,path,data,mode):
        p=self.payload/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data);p.chmod(mode)
        rows[path]={"group":group,"before":M.row_info(self.old,path),"after":M.file_info(p)}
    def tearDown(self):self.tmp.cleanup()
    def load(self,manifest=None):
        # Exact target binaries are separately tested in the real build.
        # Mock *only* ELF parser for synthetic inventory/path/semantic tests.
        with mock.patch.object(M,"verify_elf",return_value=True):
            return M.load(self.w,H,manifest or self.manifest,self.payload)[0]
    def test_positive_transform_exact(self):
        local=self.load();out=self.root/"next.pf"
        expected=M.transform(self.old,out,VER,self.manifest,local);new=R.Pseudo(out)
        self.assertEqual(new.semantics(),expected)
        self.assertEqual(new.attrs,self.old.attrs)
        self.assertEqual(new.read("usr/share/banana/unrelated.txt"),b"preserve-me")
        self.assertEqual(new.read("usr/share/banana/pirry/notices/A B.txt"),b"notice test")
        self.assertEqual(new.entries["usr/lib/libQt6Core.so.6"][-1],"libQt6Core.so.6.12.1")
        self.assertIn(b"run-owner-ppsspp",new.read(SA["REGISTRY"],128*1024))
        self.assertIn(b"[ps2]",new.read(SA["REGISTRY"],128*1024))
        self.assertNotIn(b"TEST",new.read(SA["REGISTRY"],128*1024))
        self.assertEqual(new.read(SA["WITHHELD"]),b"n3ds\n3ds_native\n")
        self.assertNotIn("etc/banana/update-enabled",new.entries)
        self.assertEqual(new.read(B["NEW"]),B["NEW_CONTENT"])
    def test_review_exact_bool(self):
        review=M.expected_review(self.w,H,H,self.manifest)
        M.verify_review(self.w,H,H,self.manifest,review)
        review["ota_enabled"]=0
        with self.assertRaises(ValueError):M.verify_review(self.w,H,H,self.manifest,review)
    def test_tamper(self):
        p=self.payload/"usr/bin/bananafront";p.write_bytes(b"not reviewed")
        with self.assertRaises(ValueError):self.load()
    def test_extra(self):
        p=self.payload/"extra";p.write_bytes(b"extra")
        with self.assertRaises(ValueError):self.load()
    def test_flycast_helper_nonexec(self):
        rel="usr/libexec/banana/flycast-owner-storage.py"
        self.assertTrue(M.authorized("flycast",rel))
        self.assertFalse(M.authorized("flycast","usr/libexec/banana/arbitrary.py"))
        self.assertFalse(M.authorized("flycast","usr/lib/banana/owner-easycast-test/unreviewed.bin"))
        self.assertFalse(M.authorized("flycast","usr/lib/banana/owner-easycast-test/licenses/unreviewed.txt"))
        self.assertTrue(M.FLYCAST_NOTICES<=M.REQUIRED["flycast"])
        p=self.payload/rel;p.chmod(0o755)
        m=copy.deepcopy(self.manifest);m["components"][rel]["after"]["mode"]=0o755
        with self.assertRaises(ValueError):self.load(m)
    def test_missing_group(self):
        m=copy.deepcopy(self.manifest);del m["groups"]["flycast"]
        with self.assertRaises(ValueError):self.load(m)
    def test_unsafe_links(self):
        for target in ("../../../outside","/etc/shadow","./x","../../etc/shadow"):
            if target=="../../etc/shadow":
                self.assertFalse(M.authorized("qt6",M.safe_link("usr/lib/one",target)))
            else:
                with self.assertRaises(ValueError):M.safe_link("usr/lib/one",target)
        self.assertFalse(M.authorized("qt6","usr/lib/firmware/bin"))
        self.assertFalse(M.authorized("qt6","usr/lib/libc.so.6"))
        self.assertFalse(M.authorized("frontend-latency","etc/banana/update-enabled"))
    def test_wrong_before(self):
        local=self.load();local["usr/bin/bananafront"]["row"]["before"]["sha256"]="b"*64
        with self.assertRaises(ValueError):M.transform(self.old,self.root/"bad.pf",VER,self.manifest,local)
    def test_wrong_dirs(self):
        local=self.load();self.manifest["directories"].append("etc/forbidden")
        with self.assertRaises(ValueError):M.transform(self.old,self.root/"bad.pf",VER,self.manifest,local)
    def test_alias_before(self):
        local=self.load()
        old=pseudo(self.root/"alias.pf",self.basefiles,("usr/bin/alias","usr/bin/bananafront"))
        with self.assertRaises(ValueError):M.transform(old,self.root/"bad.pf",VER,self.manifest,local)
    def test_wrong_registry(self):
        with self.assertRaises(ValueError):M.replace_registry(b"[nds]\n[easyrpg]\n[pc98]\n[psp]\n",self.basefiles[SA["WITHHELD"]][1])
    def test_not_elf_rejected(self):
        with self.assertRaises(ValueError):M.load(self.w,H,self.manifest,self.payload)
if __name__=="__main__":unittest.main()
