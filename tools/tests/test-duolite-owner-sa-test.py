#!/usr/bin/env python3
"""Synthetic immutable owner-SA overlay QA, no firmware, hardware or game."""
import copy,runpy,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
M=runpy.run_path(str(ROOT/"tools/duolite/owner-local-sa-test.py"))
R,B=M["R"],M["B"]
VERSION="0.8.0.41-beta3"
class Test(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.d=Path(self.tmp.name)
        self.files={
          "etc/banana/board":b"duolite\n","etc/banana/update-family":b"duolite-rgds-v1\n",
          "etc/banana/release":(VERSION+"\n").encode(), B["OLD"]:B["OLD_CONTENT"],
          M["GPU_MARK"]:M["GPU_BYTES"],
          M["REGISTRY"]:b"[gba]\nname = Game Boy Advance\nrun = /usr/libexec/banana/run-retroarch gpsp %ROM%\n\n[psx]\nrun = /usr/libexec/banana/run-ps1 %ROM%\n\n[pc98]\nrun = /usr/libexec/banana/run-retroarch kairo98 %ROM%\n",
          M["WITHHELD"]:b"nds\npsp\neasyrpg\nsaturn\n",
          "usr/share/banana/duolite/bananads-native-pilot":b"bananads-native-dual-lease:pilot-v1\n",
          "usr/share/banana/duolite/easyrpg-pilot":b"duolite-easyrpg-stock-sdl-v1\n",
          "usr/lib/banana/kyuhachix/runtime-0.8.1-duolite/trial-ready":b"kyuhachi-duolite-stock-sdl-package-v2\n",
          "usr/lib/banana/kyuhachix/runtime-0.8.1-duolite/kyuhachi-x":b"fake source-built executable",
          "usr/libexec/banana/run-kyuhachi":b"duolite-kyuhachi-owner-test-v1",
          "usr/libexec/banana/standalone_storage.py":b"kyuhachi-owner-test",
          "usr/libexec/banana/update-duolite-rgds":B["UPDATE_POLICY"],
          "usr/bin/bananafront":b"fake source-built executable",
          "usr/bin/bananads":b"fake source-built executable",
          "usr/lib/banana/duolite-easyrpg/easyrpg/easyrpg-player":b"fake source-built executable",
          "usr/libexec/banana/run-nds":b"duolite-bananads-owner-test-v1",
          "usr/libexec/banana/run-bananads":b"duolite-bananads-owner-test-v1",
          "usr/libexec/banana/run-rpg":b"duolite-easyrpg-owner-test-v1",
          "usr/libexec/banana/run-rpg-duolite":b"duolite-easyrpg-owner-test-v1",
          "unrelated/file with spaces":b"untouched",
        }
    def fixture(self,name="before.pf"):
        # Use PurePosixPath for Windows cross-platform fixture definitions.
        from pathlib import PurePosixPath
        parents={"/"}
        for f in self.files:parents.update(str(x) for x in PurePosixPath(f).parents if str(x)!=".")
        path=self.d/name;off=0
        with path.open("wb") as out:
            for par in sorted(parents):out.write((par+" D 123 755 0 0\n").encode())
            for k,v in self.files.items():
                mode="755" if k.startswith(("usr/bin/","usr/libexec/banana/","usr/lib/banana/")) and not k.endswith(("/trial-ready","/standalone_storage.py")) else "644"
                escaped=k.replace(" ","\\ ")
                out.write(f"{escaped} R 123 {mode} 0 0 {len(v)} {off} 0\n".encode())
                off+=len(v)
            out.write(R.MARKER)
            out.writelines(self.files.values())
        return R.Pseudo(path)
    def test_exact_rewrite(self):
        old=self.fixture();out=self.d/"new.pf";expected=M["transform"](old,out,VERSION);new=R.Pseudo(out)
        self.assertEqual(new.semantics(),expected)
        self.assertNotIn(B["OLD"],new.entries);self.assertEqual(new.read(B["NEW"]),B["NEW_CONTENT"])
        self.assertEqual(new.read(M["MARK"]),M["MARK_BYTES"])
        self.assertEqual(new.read(M["KYU_MARK"]),M["KYU_BYTES"])
        self.assertEqual(new.read(M["GPU_MARK"]),M["GPU_BYTES"])
        self.assertEqual(new.read(M["WITHHELD"]),b"psp\nsaturn\n")
        self.assertTrue(new.read(M["REGISTRY"]).startswith(self.files[M["REGISTRY"]]))
        self.assertIn(b"run = /usr/libexec/banana/run-rpg-duolite easyrpg %ROM%",new.read(M["REGISTRY"]))
        self.assertIn(b"BananaDS TEST",new.read(M["REGISTRY"]))
        self.assertEqual(new.read("unrelated/file with spaces"),b"untouched")
        for k in self.files:
            if k not in (B["OLD"],M["REGISTRY"],M["WITHHELD"]):
                self.assertEqual(old.semantics()[k],new.semantics()[k])
    def test_denied_inputs(self):
        originals=dict(self.files)
        for k,val in (
          ("etc/banana/update-enabled",b"x"),(M["MARK"],M["MARK_BYTES"]),
          ("etc/banana/duolite-easyrpg-owner-qualified",b"x"),
          (M["GPU_MARK"],b"wrong"),("usr/libexec/banana/run-rpg",b"old launcher"),
          ("usr/share/banana/duolite/bananads-native-pilot",b"wrong"),
          (M["REGISTRY"],b"[nds]\nrun = donor\n"),
          (M["WITHHELD"],b"nds\n"),("usr/libexec/banana/update-duolite-rgds",b"old updater"),
        ):
            with self.subTest(path=k):
                self.files={**originals,k:val}
                # Each failed transform must run in a separate new fixture.
                path=self.d/f"bad{len(list(self.d.iterdir()))}.pf";old=self.fixture(path.name)
                with self.assertRaises(ValueError):M["transform"](old,self.d/(path.stem+"-out.pf"),VERSION)
    def test_review_exact_type_and_scope(self):
        w={"source":{"commit":"a"*40},"clean":{"sha256":"b"*64,"bytes":123},
           "integrated_lock_sha256":"c"*64,"sealed_receipt_sha256":"d"*64}
        review=M["expected_review"](w,"e"*64);M["verify_review"](w,"e"*64,review)
        for key,val in (("owner_physical_test_approved",1),("physical_runtime_qualified",True),
                        ("ota_enabled",True),("public_distribution_approved",True),
                        ("engines",["bananads","easyrpg","armsx2"]),("seven_owner_review_sha256","f"*64)):
            altered=copy.deepcopy(review);altered[key]=val
            with self.subTest(key=key),self.assertRaises(ValueError):M["verify_review"](w,"e"*64,altered)
if __name__=="__main__":unittest.main()
